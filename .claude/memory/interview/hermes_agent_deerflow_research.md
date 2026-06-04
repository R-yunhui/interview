---
name: hermes_agent_vs_deerflow
description: Hermes Agent vs DeerFlow 深度调研 — 记忆/架构/技术栈/实现原理对比
metadata:
  type: reference
---

# Hermes Agent vs DeerFlow 深度调研报告

调研时间：2026-06-04

## 一句话定位

- **Hermes Agent**（Nous Research, ~140K Stars）：自改进单 Agent 系统，五大支柱（Memory/Skills/Soul/Crons/Self-improving Loop）
- **DeerFlow**（字节跳动, ~70K Stars）：Super Agent Harness，基于 LangGraph，编排子 Agent/沙箱/技能

## 核心差异

| 维度 | Hermes Agent | DeerFlow |
|------|-------------|----------|
| **核心模式** | ReAct（自定义实现） | Workflow（LangGraph StateGraph） |
| **Agent 框架依赖** | **无** — 全自定义 AIAgent 类 | **LangChain + LangGraph** |
| **记忆设计** | 三层架构（内置 MEMORY.md/USER.md + 8 可插拔插件） | 上下文管理 + 文件系统为主 |
| **Harness 结构** | 单 Agent 循环，run_agent.py ~4,400 行 | 14 层中间件链 + LangGraph Server |
| **前端** | Rich TUI（Textual） | Next.js Web UI |
| **技术栈** | Python 100%，不依赖 LangChain | Python + TypeScript（前端） |

## 记忆设计要点

### Hermes Agent
- 内置 `MEMORY.md`（2200 字符）和 `USER.md`（1375 字符）作为始终在 context 中的"固化记忆"
- 冻结快照模式：session 启动时注入 system prompt 并冻结，利用 prompt caching 优化
- 8 个外部 Memory Provider 可选，但仅能激活一个（Honcho/Mem0/Hindsight/OpenViking 等）
- 运行时：prefetch（召回）→ LLM → sync（持久化）→ queue_prefetch（预加载下一轮）
- 持续合并整理 + prompt injection 扫描 + profile 隔离

### DeerFlow
- 无持久化用户画像文件，依赖 ThreadState 扩展和文件系统
- SummarizationMiddleware 压缩历史，防止 context 膨胀
- 子 Agent 隔离的上下文防止跨任务污染

## 关键技术栈

### Hermes Agent
- Python, SQLite + FTS5, Textual TUI
- 3 API Modes: chat_completions / codex_responses / anthropic_messages
- 6 种 terminal 后端（Local/Docker/SSH/Daytona/Modal/Singularity）
- 20 个消息平台适配器
- ACP 协议用于 IDE 集成（VS Code/Zed/JetBrains）

### DeerFlow
- Python (LangChain + LangGraph) + TypeScript (Next.js)
- FastAPI Gateway + LangGraph Server
- Nginx 反向代理（3000 前端 / 2024 LangGraph / 8001 Gateway）
- Docker 沙箱（production）
- MCP 通过 `langchain-mcp-adapters`

## 相关记忆
- [[hermes_agent_analysis]] — Hermes Agent 数字员工场景分析
- [[multi_agent_orchestration_research]] — 多智能体编排模式
- [[langgraph_fundamentals]] — LangGraph 相关知识
