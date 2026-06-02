---
name: ReAct Agent 工具选择与 Token 优化业界方案调研
description: 语义工具选择、预算控制、上下文压缩、缓存等六层防御体系，Token 可降低 82-91%
metadata:
  type: reference
---

# ReAct Agent 工具选择与 Token 优化：业界方案调研

调研时间：2026-06-01

## 核心发现

业界对 ReAct Agent 的工具选错、绕路、Token 浪费问题形成了六层防御体系：

- **语义工具选择**（ROI 最高）：FAISS/Redis 做 embedding 检索，只暴露 Top-K 工具给 Agent，Token 减少 82-91%
- **规划前置**：AutoTool 图路由、LLM Compiler DAG、Supervisor 路由等，减少走一步看一步的绕路
- **预算控制 + 断路器**：步骤数 / Token 预算 / 连续错误 三层限制，工具级断路器
- **上下文压缩**：滑动窗口、摘要压缩、MCE 多级压缩
- **工具结果缓存**：确定性缓存 + 语义等价缓存，减少 30-50% 冗余调用
- **可观测性**：OTel 追踪每次工具调用，定位绕路根因

## 关键数据

- 70+ 工具全量发送 → 语义筛选后：7,244 → 198 tokens/查询（-97%）
- 50 个工具时准确率 84-95%，740 个时趋近 0%
- Per-tool circuit breaker 防止级联失败
- 摘要压缩可将 50K tokens 压缩至 5K（-90%）

## 相关文件

- [[react_agent_iteration_limit]] — ReAct Agent 迭代次数配置
- 完整报告：`技术研究/ReAct Agent 工具选择与 Token 优化业界方案调研.md`
