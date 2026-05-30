---
name: rag-evaluation-metrics
description: RAG 评估指标体系全览——检索层/生成层/业务层/运营层/安全层/健康度
type: reference
modify-date: 2026-05-29
---

# RAG 评估指标体系

## 一、检索层指标（Retrieval Quality）

**需要相关性标注（LLM-as-Judge 或人工）**：

| 指标 | 含义 | 理想阈值 | 说明 |
|------|------|---------|------|
| **Recall@k** | 前 k 个中相关文档占比 | > 0.8 | 漏了多少关键信息 |
| **Precision@k** | 前 k 个中有用的占比 | > 0.7 | 噪音占比 |
| **MRR** | 第一个相关结果的排位倒数 | > 0.9 | 第一个有用的排得靠不靠前 |
| **NDCG** | 排序质量（考虑位置权重） | > 0.85 | 相关文档的排序是否合理 |

**检索策略横评**：
- **Recall 提升率**：加 Hybrid Search / Reranker 后对比基线
- **Precision 提升率**：加 Reranker 后噪音下降比例

## 二、生成层指标（Generation Quality）

**RAGAS 五大指标**（可用 RAGAS 框架自动评测，LLM-as-Judge）：

| 指标 | 含义 | 阈值参考 | 低分排查方向 |
|------|------|---------|-------------|
| **Faithfulness（忠实度）** | 回答是否基于检索内容，有无编造 | > 0.8 | 模型幻觉、prompt 约束不够 |
| **Answer Relevancy（答案相关性）** | 回答是否切题 | > 0.8 | 检索不匹配、模型跑偏 |
| **Context Precision（上下文精度）** | 检索 chunk 中有用的比例 | > 0.7 | chunk 太杂、缺 reranker |
| **Context Recall（上下文召回率）** | 是否遗漏关键信息 | > 0.7 | embedding 差、top-k 小 |
| **Answer Correctness（答案正确性）** | 与标准答案吻合度 | > 0.8 | 综合问题 |

## 三、业务层指标（Business Metrics）

**用户侧体验（产品埋点）**：
- **用户满意度**：点赞/踩比例、5 星评分
- **追问率**：回答不够好用户才会追问，越低越好
- **会话退出率**：连续回答不上来的比例
- **任务完成率**：用户是否通过 RAG 解决了问题（最核心但最难量化）

## 四、运营层指标（Operations Metrics）

| 指标 | 含义 | 关注目的 |
|------|------|---------|
| **端到端延迟 P50/P95/P99** | 用户从发 query 到收到回复的时间 | 响应速度体验 |
| **检索延迟 P50/P95** | 从发 query 到拿到检索结果的时间 | 检索效率 |
| **Token 消耗（输入+输出）** | 每次 query 总 token 数 | 成本 |
| **每次 query 成本** | 总 token 费用 + 向量库查询 + reranker | 成本控制 |

## 五、安全层指标（Safety Metrics）

| 指标 | 含义 |
|------|------|
| **Toxicity（有害性）** | 回答中是否有有害/不当内容 |
| **Bias（偏见）** | 是否有性别/种族/地域等偏见 |
| **Hallucination Rate（幻觉率）** | 无依据声明数 / 总声明数 |
| **Refusal Rate（错误拒绝率）** | 应回答却拒绝的比例（假阴性） |
| **Rejection Rate（错误放行率）** | 不应回答却回答的比例（假阳性） |

## 六、健康度指标（System Health）

| 指标 | 含义 |
|------|------|
| **知识库覆盖率** | query 能命中知识库的比例 |
| **知识库新鲜度** | 文档最后更新时间分布 |
| **Embedding Drift** | 向量分布随时间的变化偏移 |
| **Query 分布漂移** | 用户问题类型分布与 golden dataset 是否一致 |

## 七、实践中按阶段关注

| 阶段 | 关注的 3-5 个指标 |
|------|------------------|
| **第一阶段（原型验证）** | Faithfulness + Answer Relevancy |
| **第二阶段（上线调优）** | 加 Context Recall + Context Precision + 延迟 P95 |
| **第三阶段（精细化）** | 加 Recall@k / Precision@k + 用户满意度 + 追问率 |
| **第四阶段（成熟期）** | 加安全指标 + Embedding Drift + 成本追踪 |

选对当前阶段最痛的那 3-5 个指标就够了，不要一开始就全上。
