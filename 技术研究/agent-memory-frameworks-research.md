# Agent 记忆框架调研报告

> 调研日期：2026/04/17 | 作者：Renyh | 数据截止：2026 年 4 月

---

## 目录

1. [概述与市场格局](#1-概述与市场格局)
2. [框架深度分析](#2-框架深度分析)
   - [2.1 Mem0](#21-mem0)
   - [2.2 memU](#22-memu)
   - [2.3 ReMe](#23-reme)
   - [2.4 Letta（原 MemGPT）](#24-letta原-memgpt)
   - [2.5 Zep / Graphiti](#25-zep--graphiti)
   - [2.6 其他值得关注框架](#26-其他值得关注框架)
3. [横向对比矩阵](#3-横向对比矩阵)
4. [LOCOMO 基准测试](#4-locomo-基准测试)
5. [选型建议](#5-选型建议)
6. [参考资料](#6-参考资料)

---

## 1. 概述与市场格局

### 什么是 Agent 记忆

AI Agent 记忆是指 AI 系统**存储、检索、推理**跨会话、跨任务信息的能力。它使无状态的聊天机器人转变为持久的、个性化的、自我改进的系统。

### 为什么需要独立的记忆层

- **Context Window 不是持久存储**：即使 1M tokens 的上下文窗口，也无法替代真正的持久记忆
- **Token 成本**：每次对话重新加载历史上下文会显著增加 token 消耗（Mem0 案例显示可节省 40%）
- **跨会话连续性**：用户偏好、历史交互、学习到的模式需要在会话之间保持

### 市场格局（2026 年）

记忆框架已形成三大阵营：

| 阵营 | 代表框架 | 核心理念 |
|------|----------|----------|
| **托管服务** | Mem0、Zep | SDK + 云托管，开箱即用 |
| **自托管开源** | memU、ReMe、Letta | 完全控制、本地部署 |
| **知识提取型** | Hindsight、Cognee | 从文档/数据中提取机构知识 |

---

## 2. 框架深度分析

### 2.1 Mem0

**一句话**：最成熟的 Agent 记忆平台，提供托管服务 + 开源 SDK

#### 核心架构

- **记忆提取层**：从对话中自动提取事实、偏好、实体关系
- **多层记忆存储**：
  - 短期记忆（会话级上下文）
  - 长期记忆（用户级持久化存储）
  - 图谱记忆（Graph Memory，实体关系图）
- **检索机制**：向量相似度搜索 + 图谱遍历（GraphRAG）
- **记忆更新**：冲突检测与解决、记忆过期/合并策略

#### API 设计

```python
from mem0 import MemoryClient

# 初始化
client = MemoryClient(api_key="your-api-key")

# 添加记忆（从对话中自动提取）
client.add(
    messages=[
        {"role": "user", "content": "I prefer vegetarian food"},
        {"role": "assistant", "content": "Got it, I'll remember that"}
    ],
    user_id="alice"
)

# 语义检索
results = client.search("dietary preferences", user_id="alice")
for mem in results.get("results", []):
    print(mem["memory"])

# 获取所有记忆
all_memories = client.get_all(user_id="alice")

# 追踪记忆变更历史
client.history(memory_id)
```

#### 生态集成

- **SDK**：Python + TypeScript + CLI
- **LLM 支持**：OpenAI、Anthropic、本地模型（Ollama）
- **框架集成**：CrewAI、LangChain、Mastra、Vercel AI SDK
- **合作伙伴**：PwC、AWS、Microsoft、NVIDIA

#### 部署

- **SaaS**：mem0.ai 托管服务
- **自托管**：开源版本支持 Docker 部署
- **CLI**：2026 年 4 月发布 Mem0 CLI，支持终端记忆管理

#### 社区

- GitHub：`mem0ai/mem0`，版本已迭代至 0.1.123+，v3.0.0-beta 开发中
- 论文：ECAI 2025 发表（arXiv:2504.19413）
- Y Combinator 孵化项目
- 活跃 Discord 社区

#### 成本

- 开源版本免费
- SaaS 提供 Free / Pro / Enterprise 分层定价

---

### 2.2 memU

**一句话**：为 24/7 主动式 Agent 设计的三层认知记忆架构

#### 核心架构

memU 采用**三层记忆架构**（Trinity Cognitive Architecture）：

1. **Fast Context（快速上下文）**：分层文件系统组织记忆，低延迟检索
2. **Deep Reasoning（深度推理）**：按需触发的高成本检索，用于复杂场景
3. **Global Intuition（全局直觉）**：提案中的第三层，全局线索感知

#### 关键特性

- **7x24 学习管道**：Agent 持续从数据流中学习
- **自动分类**：记忆按类别（偏好、事实、指令）自动归档
- **双模式检索**：
  - Fast Context：轻量监控模式，低 token 消耗
  - Deep Reasoning：按需触发深度检索
- **主动式 Agent**：基于记忆触发主动建议

#### API 设计

```python
from memu import MemoryAgent, Category

# 初始化（PostgreSQL 后端）
agent = MemoryAgent(db_url="postgresql://localhost/finance_agent")

# 存储记忆
agent.memory.store(
    category=Category.PREFERENCES,
    item={
        "risk_tolerance": "moderate",
        "interest_sectors": ["tech", "healthcare"],
        "alert_threshold": 5
    }
)

# 监控数据流（Fast Context 模式）
agent.monitor_stream(
    source="stock_prices",
    check_interval=300  # 每 5 分钟
)
```

#### 生态

| 组件 | 说明 |
|------|------|
| **memU** | 核心 Python 引擎 |
| **memU-server** | 后端服务，实时同步 + Webhook 触发 |
| **memU-ui** | 可视化记忆仪表盘 |

- **数据库**：PostgreSQL
- **异步框架**：Temporal（用于异步记忆处理）
- **最近更新**：2026 年 3 月

#### 开源

- GitHub：`NevaMind-AI/memU`
- 开源协议
- 作者有中文社区贡献者（co-authored-by: sairin1202）

---

### 2.3 ReMe

**一句话**：以 Markdown 文件为记忆的轻量级 Agent 记忆管理工具包

#### 核心架构

ReMe 最独特的设计：**Markdown 文件就是记忆本身**。

- **File-Based Memory（ReMeLight）**：不需要外部数据库，长期记忆存储在 Markdown 文件中，可直接打开编辑
- **Vector-Based Memory**：可选的向量存储模式
- **两种模式并存**：根据需求选择轻量或完整模式

#### 关键特性

| 特性 | 实现 |
|------|------|
| **记忆压缩** | `compact_memory` — ReAct Agent 生成结构化上下文摘要 |
| **工具输出压缩** | `compact_tool_result` — 截断长工具输出，存储引用 |
| **上下文检查** | `ContextChecker` — token 计数自动分组压缩 |
| **检索 + 摘要** | 个人记忆系统的两大核心组件 |
| **CLI 工具** | 终端记忆管理命令 |

#### 设计理念

ReMe 不依赖外部数据库，这使其：
- **部署极简**：无需 PostgreSQL、Qdrant 等依赖
- **可审计**：记忆是纯文本文件，git 友好
- **易调试**：直接打开 `.md` 文件即可查看/编辑记忆

#### 生态

- GitHub：`agentscope-ai/ReMe`
- 与 AgentScope 框架深度集成
- Python SDK

---

### 2.4 Letta（原 MemGPT）

**一句话**：操作系统启发的分层记忆架构，Agent 自主管理记忆块

#### 核心架构

Letta 的架构灵感来自操作系统内存管理：

| 记忆层级 | 类比 | 说明 |
|----------|------|------|
| **Core Memory** | RAM | 始终在上下文窗口内，Agent 可直接读写 |
| **Archival Memory** | 硬盘 | 可搜索的长期存储，需要时加载到 Core |
| **Recall Memory** | 日志 | 完整的对话历史记录 |

#### 关键特性

- **Agent 自主管理记忆**：Agent 自己决定哪些记忆保留、哪些归档
- **Memory Blocks**：结构化的、可编辑的上下文块
- **Letta Leaderboard**：综合性记忆基准测试套件
- **Letta Code**：记忆优先的编码 Agent，Terminal-Bench 排名第一

#### API 设计

Letta 不是"被查询的记忆框架"，而是一个**完整的 Agent 运行时**：

```python
# Letta 是 Agent Runtime，记忆由 Agent 自主管理
from letta import Client

client = Client()
# Agent 自行决定如何存储、检索、压缩记忆
agent = client.create_agent(name="my_agent")
```

#### LOCOMO 基准表现

Letta + GPT-4o-mini 仅用**文件系统存储对话历史**就达到 **74.0% LOCOMO 准确率**，证明好的 Agent 设计比复杂的记忆工具更重要。

#### 生态

- 官网：letta.com
- 开源协议：Apache 2.0
- DeepLearning.AI 合作课程
- 支持 MCP 集成自定义记忆工具

---

### 2.5 Zep / Graphiti

**一句话**：时间知识图谱驱动的高性能关系型记忆平台

#### 核心架构

Zep 的核心是**时间知识图谱**（Temporal Knowledge Graph）：

- **Graphiti**：Zep 的开源图引擎，处理时间维度的事实提取
- **实体关系图**：自动从对话中提取实体和关系，构建图谱
- **事实三重奏**：`subject → predicate → object + timestamp`

#### 记忆类型

| 类型 | 说明 |
|------|------|
| **Facts** | 从对话中提取的事实三元组 |
| **Entity Profiles** | 用户/实体的属性画像 |
| **Session History** | 按时间组织的会话记录 |
| **Graph Search** | 图谱遍历搜索（替代了旧的 session_search） |

#### 2025 年重大变更

2025 年 5 月 Zep 迁移到新图谱引擎，废弃了旧的 session-based API：
- 旧：`memory.searchSessions()`, `memory.getFact()`
- 新：`graph.search`, `graph.edge.fact`, `memory.get.relevantFacts`
- 用户级图谱取代会话级事实

#### 部署

- **托管服务**：getzep.com 托管
- **自托管**：Graphiti 开源可自部署
- 需要外部数据库支持

---

### 2.6 其他值得关注框架

| 框架 | 定位 | 特点 |
|------|------|------|
| **Hindsight** | 机构知识记忆 | 事实提取 + 合成 + 多策略检索，最高基准分数 |
| **Cognee** | 文档知识提取 | 从文档/数据中提取知识，不适合聊天上下文 |
| **LangMem** | LangChain 原生记忆 | 程序化学习，与 LangChain 生态深度集成 |
| **Supermemory** | 个人记忆库 | 面向个人用户的"第二大脑" |
| **LlamaIndex Memory** | 知识密集型 Agent | 为 RAG 场景设计的长期记忆 |
| **MemVid** | 多模态记忆 | 支持视频/图像的记忆存储 |

---

## 3. 横向对比矩阵

### 3.1 架构对比

| 维度 | Mem0 | memU | ReMe | Letta | Zep |
|------|------|------|------|-------|-----|
| **记忆存储** | 向量 DB + 图谱 | PostgreSQL | Markdown 文件 | Agent 管理（文件/DB） | 时间知识图谱 |
| **检索方式** | 语义搜索 + GraphRAG | 双模式（Fast/Deep） | 文件搜索 + 向量搜索 | Agent 自主检索 | 图谱遍历搜索 |
| **记忆类型** | 短期/长期/图谱 | 偏好/事实/指令 | 对话摘要/工具输出 | Core/Archival/Recall | 事实/实体/会话 |
| **记忆更新** | 自动提取 + 冲突解决 | 自动分类 + 管道 | 手动 + 压缩 | Agent 自主管理 | 时间戳事实 |

### 3.2 部署与成本

| 维度 | Mem0 | memU | ReMe | Letta | Zep |
|------|------|------|------|-------|-----|
| **部署模式** | SaaS + 自托管 | 自托管 | 自托管（零依赖） | 自托管 | SaaS + 自托管 |
| **数据库依赖** | 向量 DB | PostgreSQL | **无** | 可选 | 图数据库 |
| **Docker 支持** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **开源协议** | Apache 2.0 | 开源 | 开源 | Apache 2.0 | 混合 |
| **SaaS 定价** | Free/Pro/Enterprise | 无 | 无 | Free/Pro | Free/Pro/Enterprise |

### 3.3 生态与社区

| 维度 | Mem0 | memU | ReMe | Letta | Zep |
|------|------|------|------|-------|-----|
| **SDK 语言** | Python + TS | Python | Python | Python | Python + TS |
| **LLM 支持** | 多模型 | 多模型 | 多模型 | 多模型 | 多模型 |
| **框架集成** | CrewAI, LangChain, Mastra | OpenClaw | AgentScope | MCP | LangChain |
| **GitHub Stars** | 高 | 中 | 中 | 高 | 高 |
| **学术论文** | ECAI 2025 | 无 | 无 | 多篇 | 无 |
| **更新频率** | 非常活跃（周更） | 活跃（月更） | 活跃 | 活跃 | 活跃 |

### 3.4 功能矩阵

| 功能 | Mem0 | memU | ReMe | Letta | Zep |
|------|------|------|------|-------|-----|
| 语义检索 | ✅ | ✅ | ✅ | ✅ | ✅ |
| 图谱记忆 | ✅ | ❌ | ❌ | ❌ | ✅ |
| 自动提取 | ✅ | ✅ | 半自动 | Agent 自主 | ✅ |
| 多用户隔离 | ✅ | ✅ | ✅ | ✅ | ✅ |
| 多 Agent 支持 | ✅ | 有限 | 有限 | ✅ | 有限 |
| 24/7 主动学习 | ❌ | ✅ | ❌ | ❌ | ❌ |
| 记忆压缩 | ✅ | ✅ | ✅ | ✅ | ❌ |
| CLI 工具 | ✅ | ❌ | ✅ | ✅ | ❌ |
| 可视化仪表盘 | ❌ | ✅ | ❌ | ❌ | ✅ |
| 零外部依赖 | ❌ | ❌ | ✅ | ❌ | ❌ |

---

## 4. LOCOMO 基准测试

LOCOMO（Long-term Conversational Memory）是目前最全面的 Agent 记忆基准测试，发表于 ECAI 2025。

### Mem0 公布的对比数据

| 框架 | LOCOMO 分数 | 方法 |
|------|------------|------|
| **Mem0** | 最高 | 向量 + 图谱混合 |
| **Letta + GPT-4o-mini** | 74.0% | 纯文件系统 |
| 其他框架 | 较低 | 各自架构 |

### 关键洞察

1. **Agent 设计 > 记忆工具**：Letta 仅用文件系统就达到 74% 准确率，证明好的 Agent 逻辑比复杂的记忆系统更重要
2. **图谱增强有意义**：Mem0 的图谱记忆在关系型查询上显著优于纯向量方法
3. **简单方案往往有效**：不需要复杂的向量数据库，设计良好的文件检索也能达到不错的效果

---

## 5. 选型建议

### 按场景选择

| 场景 | 推荐框架 | 理由 |
|------|----------|------|
| **快速原型 / SaaS 优先** | Mem0 | 托管服务、SDK 简单、生态最大 |
| **24/7 主动式 Agent** | memU | 唯一的 7x24 学习管道 + 双模式检索 |
| **极简部署 / 零依赖** | ReMe | Markdown 文件即记忆，无需数据库 |
| **Agent 自主记忆管理** | Letta | OS 启发的分层记忆，Agent 自主控制 |
| **关系型知识推理** | Zep | 时间知识图谱，实体关系追踪 |
| **机构知识 / 文档提取** | Hindsight | 最高基准分数，适合领域知识管理 |
| **已有 LangChain 栈** | LangMem | 原生集成，无需额外框架 |

### 决策树

```
你需要 Agent 记忆吗？
├── 需要快速验证原型？
│   └── 是 → Mem0（SaaS，5 分钟上手）
│
├── Agent 需要 24/7 运行 + 主动建议？
│   └── 是 → memU（双模式检索 + 持续学习）
│
├── 不想维护数据库？
│   └── 是 → ReMe（文件即记忆）
│
├── 需要 Agent 自主管理记忆？
│   └── 是 → Letta（OS 架构，Agent 自主）
│
├── 需要图谱关系推理？
│   └── 是 → Zep（时间知识图谱）
│
└── 以上都不需要？
    └── 文件系统 + 简单向量检索就够了
```

### 个人建议

对于大多数场景，**Mem0 是最安全的首选**：
- 生态最大、文档最全
- 同时支持 SaaS 和自托管
- 与 CrewAI/LangChain 等主流框架集成
- 有学术论文背书（ECAI 2025）

但对于追求**极简部署**的项目，**ReMe 的零依赖架构**非常有吸引力；对于**主动式 Agent**，**memU 是唯一的选择**。

---

## 6. 参考资料

1. Mem0 官方文档：https://mem0.ai/
2. Mem0 论文（ECAI 2025）：https://arxiv.org/abs/2504.19413
3. Mem0 GitHub：https://github.com/mem0ai/mem0
4. memU GitHub：https://github.com/NevaMind-AI/memU
5. memU 介绍：https://yuv.ai/blog/memu
6. ReMe GitHub：https://github.com/agentscope-ai/ReMe
7. Letta 官方：https://www.letta.com/
8. Zep 官方：https://getzep.com/
9. LOCOMO 基准：https://arxiv.org/abs/2402.09727
10. Vectorize 对比：https://vectorize.io/articles/best-ai-agent-memory-systems
11. Analytics Vidhya 架构分析：https://www.analyticsvidhya.com/blog/2026/04/memory-systems-in-ai-agents/
12. Mem0 vs 其他：https://vectorize.io/articles/mem0-alternatives
13. Medium 对比：https://blog.devgenius.io/ai-agent-memory-systems-in-2026-mem0-zep-hindsight-memvid-and-everything-in-between-compared-96e35b818da8
14. 47Billion 最佳实践：https://47billion.com/blog/ai-agent-memory-types-implementation-best-practices/
15. MemU 1.0.0：https://medium.com/@memU_ai/memu-1-0-0-memory-driven-agent-evolution-3e3696bf5d81
