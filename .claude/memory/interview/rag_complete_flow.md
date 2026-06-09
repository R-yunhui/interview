---
name: rag_complete_flow
description: RAG 完整流程梳理——数据准备/问答管线/评估监控全链路
metadata:
  type: reference
---

# RAG 完整流程

整合日期：2026-06-09
来源：深度调研 + Query改写实践 + 分块策略讨论

## 全景图

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  Stage 1: 数据准备                                                          │
│  原始文档 ─→ 文档解析 ─→ 文档分析 ─→ 分块策略确定 ─→ 分块 ─→ Embedding ─→ 双路索引  │
│  (DOCX/PDF/   │           │           │            │         │           │
│   MD/HTML)    │           │           │            │         │           │
│               ▼           ▼           ▼            ▼         ▼           ▼
│           格式标准化   结构特征统计  实验确定策略  树形     BGE-M3/   ES+Milvus
│                         +语义分析    (6步法)    Parent-   text-3    双路索引
│                                                           Child
├─────────────────────────────────────────────────────────────────────────────┤
│  Stage 2: RAG 问答                                                         │
│  用户 Query ─→ Query理解 ─→ 双路检索 ─→ RRF 融合 ─→ Rerank ─→ Prompt ─→ LLM ─→ 输出│
│               │             │                                                 │
│               ▼             ▼                                                 │
│         改写/扩展/消歧  ES(BM25)+Milvus                                        │
│         1次LLM调用      must+should(keywords)                                  │
│         输出3种结构      +完整句子(semantic)                                   │
│                                                                               │
├─────────────────────────────────────────────────────────────────────────────┤
│  Stage 3: 评估与监控                                                        │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │
│  │离线评估   │→ │CI/CD 回归     │→ │线上采样监控    │→ │反馈闭环      │        │
│  │Golden    │  │(每个PR)       │  │(LLM-as-judge) │  │(CRAG/用户)   │        │
│  │Dataset   │  │自动判断回归   │  │漂移检测+告警   │  │持续优化      │        │
│  └──────────┘  └──────────────┘  └──────────────┘  └──────────────┘        │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Stage 1：数据准备

### 1.1 文档解析

| 源格式 | 解析工具 | 关键处理 |
|:-------|:---------|:---------|
| **DOCX** | python-docx / mammoth | 提取标题样式（Heading 1/2/3）、段落边界、表格、列表 |
| **PDF** | PyMuPDF / pdfplumber / marker | 布局恢复（多列、表格、页眉页脚过滤） |
| **MD/HTML** | markdown-it / beautifulsoup | 保留标题层级、代码块、链接 |
| **扫描件** | OCR（PaddleOCR / Azure OCR） | 先 OCR 再切，layout-aware |

**统一输出**：

```python
@dataclass
class Document:
    content: str            # 文本内容
    metadata: dict          # 源文件路径、页码、标题路径
    structure: list[Block]  # [Block(type="heading", level=1, text="..."),
                            #  Block(type="paragraph", text="..."),
                            #  Block(type="table", headers=[...], rows=[...])]
```

### 1.2 文档分析

分析整个知识库的特征，指导分块策略选择：

```python
def analyze_corpus(docs: list[Document]):
    """输出文档集的统计特征，辅助分块决策"""
    return {
        "doc_type_dist": {"docx": 0.6, "pdf": 0.3, "md": 0.1},
        "has_heading_ratio": 0.85,          # 有标题的文档占比
        "avg_para_token_len": 120,          # 平均段落 token 数
        "para_token_len_std": 85,           # 段落长度标准差 → 决定 fixed vs semantic
        "avg_doc_token_len": 3200,          # 文档长度
        "has_table_ratio": 0.15,            # 含表格占比
        "vocab_type": "chinese_mixed",      # 语言类型
    }
```

关键判断规则：

- `avg_para_token_len` 稳定、`para_token_len_std` 小 → 可以按段落/固定分块
- `has_heading_ratio > 70%` → 按标题层级分块
- `para_token_len_std` 极大（方差大）→ 用 semantic chunking 而非 fixed-size

### 1.3 分块策略确定（六步法）

**第一步**：分析文档特征 → **第二步**：缩小候选策略 → **第三步**：设计实验矩阵 → **第四步**：检索评估 → **第五步**：生成评估 → **第六步**：上线监控

**决策树**：

```
文档有完整标题层级？
  ├── 是 → 按标题结构分割（标题=parent 边界）
  │        ├── 子节点（段落/表格）作为 child
  │        ├── 超长段落 → semantic split
  │        └── 表格 → 保留整表不跨块
  └── 否 → 文档高度结构化（代码/表格/列表）？
             ├── 是 → Document-aware（保留结构完整性）
             └── 否 → RecursiveCharacterTextSplitter
                        separators=["\n\n", "\n", "。", ".", " "]
```

### 1.4 树形 Parent-Child 分块（推荐方案）

```
Parent chunks（给 LLM 生成，保留完整上下文）：
  P1: "## 退款政策\n\n商品签收后7天内可申请退款..."
  P2: "## 退货流程\n\n第一步：登录账号..."

Child chunks（向量检索，细粒度匹配）：
  C1: "退款政策 > 商品签收后7天内可申请退款"
      → metadata: { parent_id: P1, heading: "退款政策", level: 2 }
  C2: "退款政策 > 退款需提供订单号和购买凭证"
      → metadata: { parent_id: P1, heading: "退款政策", level: 2 }

检索策略：命中 child → 取 parent 给 LLM
```

**关键设计**：
- 标题同时在 chunk 正文（给 LLM 上下文）和 metadata（给检索过滤）两处存在，用途不同
- Chunk 正文中标题前置：`「## A > B > C\n\n段落内容」`
- Metadata 中标题用于检索过滤：`{ heading_path: "A > B > C" }`
- 每个 chunk 默认保留 10-20% 重叠窗口

### 1.5 Embedding + 双路索引

```
分块结果
  ├── ES 索引：child_chunks → IK 分词 → BM25 倒排索引
  │              ↑ 关键词检索通道（专有名词/ID/缩写）
  └── Milvus 索引：child_chunks → Embedding(BGE-M3) → IVFFlat/IVF_SQ8 索引
                     ↑ 语义检索通道

注意：
- ES 存原始文本（keyword search）
- Milvus 存向量 + chunk_id（semantic search）
- chunk_id 一一对应，RRF 融合时用
- Parent chunks 不向量化索引，存对象存储，检索命中 child 后加载 parent
```

---

## Stage 2：RAG 问答

### 2.1 Query 理解（一次 LLM 调用输出三种结构）

```
输入: 用户原始 query

单轮对话 → 直接改写
多轮对话 → 先消歧（替换"它/这个/那个"等指代），再改写

改写输出（一次 LLM 调用，XML/JSON 格式）：
  {
    "es_keywords": ["退款", "退货", "流程", "条件"],
    "milvus_query": "买的商品想退货退款具体怎么操作"
  }

三条数据分别流向：
  ┌─ es_keywords  → ES should 子句（加分项）
  ├─ milvus_query → Milvus 语义检索（完整句子）
  └─ original     → ES must 子句（硬条件，保留不改）
```

**关键原则**：
- 永远不替换原始 query
- ES 需要关键词（BM25 词匹配）
- Milvus 需要完整句子（embedding 模型在句子上效果好）
- 一次 LLM 调用同时生成两种格式，保证一致性

### 2.2 双路检索 + RRF 融合

```
ES 检索：
  must: "退款流程"                    ← 原始 query（硬匹配）
  should: "退货 退款 售后 条件"        ← 改写关键词（加分）
  ↓
  ES results: [(C1, 0.85), (C3, 0.72), ...]
  rank_es = [1, 3, 5, ...]

Milvus 检索：
  query: "买的商品想退货退款具体怎么操作"  ← 完整句子
  ↓
  Milvus results: [(C2, 0.92), (C1, 0.88), ...]
  rank_mv = [2, 1, 4, ...]

RRF 融合（k=60）：
  score(C) = Σ 1/(k + rank(C))

  取 TOP 30 进入下一阶段
```

### 2.3 Rerank 精排

```
TOP 30 候选
  │
  ┌─ Cross-Encoder Reranker（如 bge-reranker-v2-m3 / Cohere Rerank）
  │  对每个 (query, chunk) 对联合编码打分
  │  比 Bi-Encoder（纯向量检索）更精确
  │
  ▼
TOP 5 → 送 LLM
```

### 2.4 Prompt 组装 + LLM 生成

```
System：
  你是一个文档问答助手。我会给你一些参考文档片段，
  请严格基于这些内容回答问题。
  如果内容不足以回答，请说"根据提供的文档，无法回答这个问题"。
  每个声明请标注来源的标题路径。

Context：
  [1] 退款政策 > 退款条件：...
  [2] 退款政策 > 退款流程：...
  [3] 退货流程 > 第一步：...

User：
  我买了东西想退款，怎么操作？

LLM 生成：
  根据文档，退款操作如下：
  
  1. **确认条件**：商品签收后7天内可申请退款[1]
  2. **准备材料**：需提供订单号和购买凭证[2]
  3. **提交申请**：登录账号进入"我的订单"...
  
  > 来源：退款政策 > 退款流程
```

### 2.5 完整问答架构图

```
                    ┌─────────────────────┐
用户 Query ────────→│   LLM 改写（1次调用）   │
                    │   claude-haiku       │
                    └─────────┬───────────┘
                              │
           ┌──────────────────┼──────────────────┐
           ▼                  ▼                  ▼
    es_keywords          milvus_query       original query
    ["退款","退货"]      "怎么退换货"     （保留原始）
           │                  │                  │
           ▼                  ▼                  ▼
    ES must+should         Milvus          ES must 保留
    提升关键词匹配         语义匹配          硬匹配条件
           │                  │                  │
           └──────────────────┴──────────────────┘
                              ▼
                        RRF 融合
                              │
                              ▼
                     Reranker 精排
                              │
                              ▼
                   Prompt + LLM → 输出
```

---

## Stage 3：评估与监控

### 3.1 Golden Dataset 构建

```
分层覆盖建议：
  简单事实查询    30% — 直接匹配
  多跳推理问题    20% — 需要多步检索
  模糊/歧义查询   15% — 需要澄清
  负样本/边界     15% — 不应答的 query（应答"不知道"）
  多语言查询      10% — 如果支持多语言
  对抗性/注入     10% — 安全测试

维护：
  - 知识库更新后重新验证
  - 每周从线上日志补充新 query
  - 设基线指标，回归告警
```

### 3.2 评估指标

#### 检索层

| 指标 | 含义 |
|:-----|:------|
| **Recall@k** | 前 k 个命中相关文档的比例 |
| **Precision@k** | 前 k 个中真正有用的比例 |
| **MRR** | 第一个相关结果的排位倒数 |
| **NDCG** | 排序质量（位置衰减权重） |

#### 生成层（RAGAS）

| 指标 | 含义 | 低分排查方向 |
|:-----|:------|:-------------|
| **Faithfulness** | 回答是否基于检索内容 | 约束 prompt / 检索内容不足 |
| **Answer Relevancy** | 回答是否切题 | 检索不匹配 / 模型跑偏 |
| **Context Precision** | 检索结果中真正有用的比例 | chunk 太杂 / 缺 reranker |
| **Context Recall** | 是否遗漏关键信息 | embedding 不够好 / top-k 小 |
| **Answer Correctness** | 答案与标准答案一致度 | 整体管线问题 |

### 3.3 三层评估体系

```
                离线评估                        线上监控
    ┌─────────────────────────────┐    ┌────────────────────────┐
    │  Golden Dataset 评估        │    │  采样评估（10%）        │
    │  ├─ Recall@k / NDCG        │    │  ├─ Faithfulness       │
    │  ├─ RAGAS 五项指标          │    │  ├─ Answer Relevancy   │
    │  └─ 人工抽样校对            │    │  └─ 用户点赞/踩率      │
    └──────────┬──────────────────┘    └───────────┬────────────┘
               │                                   │
               ▼                                   ▼
    ┌────────────────────────────────────────────────────────┐
    │ CI/CD 回归检测（每个 PR）                                │
    │ 执行 Golden Dataset → 对比基线 → 指标下降 >5% → 阻断合并 │
    └────────────────────────────────────────────────────────┘
```

### 3.4 排查方法论

```
回答质量差
  ├── Context Recall 低（漏信息）
  │     → embedding 差 / top-k 小 / 分块切断了关键信息
  │        query 和文档不匹配（加 query expansion）/ 知识库不全
  │
  ├── Context Precision 低（噪音多）
  │     → 加 reranker / 调小 top-k / 增加 metadata filter
  │        缩小 chunk 大小
  │
  ├── Faithfulness 低（编造）
  │     → prompt 约束不够硬 / 检索内容太少模型只能猜
  │        检索内容太多模型被干扰 / 缺 CRAG 自检
  │
  └── Answer Relevancy 低（不切题）
        → 检索内容就不匹配（看 precision）/ 模型跑偏
```

### 3.5 CI/CD 回归检测示例

```yaml
# .github/workflows/rag-eval.yml
name: RAG Evaluation
on:
  pull_request:
    paths:
      - 'rag/**'
      - 'chunking/**'
      - 'embedding/**'
jobs:
  eval:
    runs-on: ubuntu-latest
    steps:
      - run: golden_dataset eval --baseline .rag_baseline.json
      - run: |
          # 指标下降 >5% 阻断合并
          for k, v in scores.items():
              if baseline[k] - v > 0.05:
                  sys.exit(1)
```

---

## 完整数据流

```
用户 Query
  │
  ▼
┌──────────────────────────────────────────────────────────┐
│  1. Query 理解                                            │
│  ┌──────────────────┐                                     │
│  │ LLM 改写（1次）    │──→ es_keywords → ES should          │
│  │                   │──→ milvus_query → Milvus            │
│  │ (保留原始query)    │──→ original → ES must               │
│  └──────────────────┘                                     │
├──────────────────────────────────────────────────────────┤
│  2. 双路检索                                              │
│  ┌─────────┐  ┌──────────┐                                │
│  │ES BM25  │  │Milvus    │                                │
│  │+IK 分词 │  │向量检索   │                                │
│  │must+shd │  │完整句子  │                                │
│  └──┬──────┘  └────┬─────┘                                │
│     └──────┬───────┘                                       │
│            ▼                                               │
│    ┌──────────────┐                                        │
│    │RRF 融合(k=60)│──→ TOP 30 候选                         │
│    └──────────────┘                                        │
├──────────────────────────────────────────────────────────┤
│  3. Rerank                                                │
│  ┌──────────────────┐                                     │
│  │Cross-Encoder     │──→ TOP 5                             │
│  │bge-reranker-v2-m3│                                     │
│  └──────────────────┘                                     │
├──────────────────────────────────────────────────────────┤
│  4. 生成                                                  │
│  ┌─────────────────────────────────────┐                  │
│  │ System: 基于检索内容回答，标注来源    │                  │
│  │ Context: TOP 5 chunks (parent)     │                  │
│  │ User: 原始 query                    │                  │
│  │ LLM → 带引用的结构化回答             │                  │
│  └─────────────────────────────────────┘                  │
└──────────────────────────────────────────────────────────┘
```

## 关键结论

1. **数据准备决定检索上限**：文档分析 → 分块实验 → Parent-Child 树形结构，这部分做好了检索才有基础
2. **Query 改写是杠杆**：一次 LLM 调用同时服务 ES 和 Milvus，改写比不改写 Recall 提升 ~1-3pt
3. **双路 + RRF + Reranker 是标准配置**：ES(关键词) + Milvus(语义) + RRF(融合) + Reranker(精排)，缺一环效果打折
4. **没有三层评估等于盲飞**：离线评估(Golden Dataset) + CI/CD(回归检测) + 线上监控(采样)，缺一不可

## 相关记忆

- [[rag_deep_research]] — RAG 全链路深度调研（更详细的优化/评估/参考信息）
- [[rag_evaluation_metrics]] — 六维评估指标体系
- [[query_rewriting_industry_practices]] — Query 改写业内实践调研
- [[hermes_agent_vs_deerflow]] — Agent 架构对比参考
- [[ragas_evaluation_framework]] — RAGAS 框架详解
