---
name: LangChain/LangGraph 开发要主动用 skills
description: 用户安装了 langchain-fundamentals、langchain-rag、langgraph-fundamentals、langgraph-human-in-the-loop、langgraph-persistence、langgraph-docs 等 skills，要求做相关开发时主动调用
type: feedback
originSessionId: eefc6630-bc5f-4408-ad7a-afbd573aee5e
---
做 LangChain/LangGraph 相关开发时，主动调用对应的 skills：
- `langchain-fundamentals` — agent 构建、tools 定义
- `langchain-rag` — RAG 系统搭建
- `langgraph-fundamentals` — StateGraph、节点、边、流式输出
- `langgraph-human-in-the-loop` — 人工审批、中断模式
- `langgraph-persistence` — 状态持久化
- `langgraph-docs` — 查官方文档

**Why:** 用户明确要求了，且这些 skills 提供最新的官方 API 用法，比自己凭记忆写更可靠。
**How to apply:** 每次接到 LangChain/LangGraph 开发任务时，先用 Skill 调用对应 skill 获取最新模式和 API，再写代码。