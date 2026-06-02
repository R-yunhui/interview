---
name: multi_agent_orchestration_research
description: 多智能体编排全面研究，覆盖拓扑结构、上下文传递、框架对比、面试要点
metadata:
  type: reference
  project: interview
---

# 多智能体编排研究

七大编排拓扑：顺序管道、并行处理、层级传递、监督者协调、黑板共享、网状、辩论共识。
五种上下文传递：全局状态、层级继承、压缩摘要、选择性传递、Token 预算。
三大框架对比：LangGraph（最强控制，学习曲线陡）、CrewAI（最易上手，Token 最贵）、AutoGen（对话式+代码执行）。
关键发现：多 Agent 可提升并行任务 80.9%，但降低顺序推理 39-70%（Google 研究）。
详见 [[D:\ryh\personal\interview\技术研究\多智能体编排全攻略.md]]。

**考点：** 拓扑选择、上下文隔离、框架选型、Swarm vs Supervisor、Token 成本控制
