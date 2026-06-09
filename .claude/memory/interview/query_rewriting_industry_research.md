---
name: query_rewriting_industry_practices
description: 业内 Query 改写实践调研 — Elastic/ZenML/快手/企业案例/论文综述
metadata:
  type: reference
---

# 业内 Query 改写实践调研

调研时间：2026-06-08

## 核心结论

1. **不要用 LLM 完全替换原始 query** — ES 里用 `must(原始) + should(改写)`，改写词做加分不是替换
2. **小模型就够了** — Haiku（20B）改写的效果不输 Sonnet（175B），成本低 5~20 倍
3. **多 Query Fusion 加了 Reranker 后收益可能被中和** — 有论文实测 Hit@10 反而从 0.51 降到 0.48
4. **评估比实现重要** — LLM 改写常有细微偏差（如"ZenML environment"这种不存在概念），不改评估等于盲飞
5. **模板化 prompt 优于自由改写** — 结构化输出（关键词列表/伪答案）+ ES DSL 模板组合，效果稳定可控

## 五大类技术

| 技术 | 原理 | 适用场景 | 来源 |
|:----|:-----|:---------|:-----|
| **LLM 单改写** | 1 次 LLM 调用，精细化指令改写 | 通用，性价比最高 | Elastic, ZenML, TDS |
| **Multi-Query** | 1 变 N，各自检索合并 | 高召回场景，N<=3 足够 | DMQR-RAG(快手) |
| **Step-Back** | 抽象为高阶问题再回答 | query 太具体搜不到时 | Zheng et al. 2024 |
| **HyDE** | 先生成假设答案再用它检索 | 语义鸿沟大时 | 论文 |
| **上下文改写** | 结合历史消解指代 | 多轮对话 | ZenML |

## Elastic 的关键实验数据

| Prompt 策略 | NDCG@10 | Recall@10 | 说明 |
|:-----------|:--------:|:---------:|:-----|
| 原始 query | 0.346 | 0.454 | baseline |
| 简单关键词提取 | 0.345 | 0.453 | ❌ 无提升 |
| 精细化指令(P2) | **0.356** | **0.466** | ✅ +1pt |
| 伪答案生成(P4) | 更高 | 最高 | ✅ 召回最佳 |
| 模型自选方法(P5) | ≈P4 | ≈P4 | ✅ 灵活 |

## 推荐实施路线

1. **必做**：LLM single-query rewrite（小模型+精细化prompt）+ ES must/should 组合 + 评估管线
2. **推荐**：知识库词频定制 + 多轮上下文增强 + Pseudo-answer 策略
3. **可选**：Multi-query（2~3 条变体）
4. **谨慎**：RAG Fusion / 多路大规模合并（加了 Reranker 后收益被中和需验证）

## 相关记忆
- [[hermes_agent_vs_deerflow]] — Hermes Agent / DeerFlow 架构对比
- [[rag_deep_research]] — RAG 全链路调研
