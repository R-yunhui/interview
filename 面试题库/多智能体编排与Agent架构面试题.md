# 多智能体编排与 Agent 架构面试题

> 整理时间：2026-06-02
> 相关文档：`技术研究/多智能体编排全攻略.md`、`技术研究/ReAct Agent 工具选择与 Token 优化业界方案调研.md`

---

## 一、多智能体基础概念

### Q1: 多智能体系统的核心设计模式有哪些？分别适用于什么场景？

**A：** 5 种核心模式：

| 模式 | 核心思想 | 类比 | 适用场景 |
|------|---------|------|---------|
| **顺序管道** | 线性接力 | 工厂流水线 | 文档处理管线 |
| **并行处理（Fan-out）** | 分而治之 | 众包投票 | 多源搜索、多数投票 |
| **层级传递（Hierarchical）** | 树状指挥链 | 军事指挥 | 跨团队协作 |
| **Supervisor（监督者协调）** | 中心协调 | 交响乐团指挥 | 动态路由、顺序执行 |
| **黑板模式（Blackboard）** | 共享内存 | 急诊室白板 | 隐式协作、长期记忆 |
| **网状/对等（Peer-to-Peer）** | 去中心化 | 自由市场 | 分布式系统 |
| **辩论共识（Debate）** | 观点碰撞 | 法庭辩论 | 创意、伦理判断 |

选择取决于任务特性——顺序推理任务用 Supervisor，可并行任务用 Fan-out，创意任务用 Debate。

---

### Q2: 多智能体系统在什么情况下反而更差？

**A：** Google 研究数据表明：

1. **顺序推理任务**：性能下降 **39-70%**（通信开销碎片化连续思考）
2. **低于 10-15 个工具的单域任务**：多 Agent 的编排开销超过收益
3. **Agent 协作开销超过专业化收益**：Token 消耗可达单 Agent 的 5x
4. **通信频繁破坏连续思考的场景**：Anthropic 研究验证

**面试拓展：** "80% 的商业场景单 Agent 就够用"——先单 Agent + 好 Prompt + 好工具，遇到明确瓶颈再加 Agent。

---

### Q3: 多智能体之间的上下文如何传递？

**A：** 四种主要方式：

| 方式 | 机制 | 代表框架 |
|------|------|---------|
| **全局状态共享** | 所有 Agent 读写同一个 State | LangGraph StateGraph |
| **层级上下文继承** | 子图独立 Schema，只读写部分 key | LangGraph Subgraph |
| **消息传递** | Agent 间直接通信 | AutoGen Actor 模型 |
| **黑板模式** | 向量数据库隐式共享上下文 | 自定义实现 |

**核心原则：** 给每个 Agent **最小必需上下文**，不是全部。

---

### Q4: Supervisor vs Swarm 架构如何选型？

**A：**

| 对比维度 | Supervisor（中心化） | Swarm（去中心化） |
|---------|:-----------------:|:---------------:|
| 执行模型 | 可并行，Supervisor 协调 | 顺序，同一时刻一个 Agent 活跃 |
| 路由决策 | 集中一个协调者 | 分布在各个 Agent |
| 通信路径 | N 条星状 | N(N-1)/2 全网状 |
| Token 消耗 | 多 20-40%（翻译开销） | 较少（无翻译层）|
| 关键风险 | 单点瓶颈、上下文饱和 | Agent Drift、级联故障 |

**LangChain Benchmark 关键发现：**
- Swarm 微优于 Supervisor，主要因为无需"翻译层"
- Supervisor 的改进技巧：
  1. 移除子 Agent 的 Handoff 消息（减少上下文污染）
  2. Forward Message 工具（直接转发，不 paraphrase）
  3. Tool Naming 优化

---

### Q5: 多智能体系统的安全风险有哪些？

**A：** 攻击面扩大：每个 Agent 交互都是潜在注入点。

关键防护：
1. **最小权限原则**（Bounded Autonomy）—— 高风险操作需人工确认
2. **实时 Guardrails**—— 拦截恶意查询
3. **审计日志**—— 记录每个决策和 Tool Call
4. **分层审批**—— 财务交易超阈值需 HITL

---

## 二、主流框架对比

### Q6: CrewAI vs LangGraph vs AutoGen 如何选型？

**A：**

| 维度 | LangGraph | CrewAI | AutoGen |
|------|:---------:|:------:|:-------:|
| 编排模型 | 状态图 | 角色团队 | 对话式 |
| 学习曲线 | 陡峭 | 平缓 | 中等 |
| 控制粒度 | 最高 | 最低 | 中等 |
| 生产就绪 | 最成熟 | 较成熟 | 改进中 |
| Token 效率 | 最好 | 中等 | 平均开销大 |
| 代码执行 | 手动实现 | 基础支持 | 内置 Docker 沙箱 |

**一句话选型：**
- **LangGraph** → 生产级复杂工作流，需要最大控制
- **CrewAI** → 快速原型 + 角色化团队，含非工程师
- **AutoGen** → Agent 自己写代码 + Docker 执行

---

### Q7: LangGraph Supervisor 架构的实现要点？

**A：** 核心组件：
- **Supervisor Node**：路由决策（LLM 判断下一步）
- **Worker Nodes**：执行具体任务
- **Conditional Edges**：条件路由

**最佳实践：**
1. 移除子 Agent handoff 消息 → 减少上下文污染
2. Forward Message 工具 → 避免转述失真
3. Subgraph 状态隔离 → 防止上下文膨胀
4. Checkpointer → 支持暂停恢复

**代码骨架：**

```python
graph = StateGraph(AgentState)
graph.add_node("supervisor", supervisor_node)    # 路由决策
graph.add_node("researcher", researcher_node)    # 研究工作
graph.add_node("writer", writer_node)            # 写作工作
graph.set_entry_point("supervisor")
graph.add_conditional_edges("supervisor", should_continue)
graph.add_edge("researcher", "supervisor")       # 回到路由
graph.add_edge("writer", "supervisor")
agent = graph.compile(checkpointer=MemorySaver())
```

---

## 三、LangChain Deep Agents

### Q8: Deep Agents 的多 Agent 编排属于哪种模式？

**A：** 从三个维度分类：

| 维度 | 分类 | 说明 |
|------|------|------|
| **架构拓扑** | **Supervisor** | 主 Agent 作为监督者协调子 Agent |
| **通信方式** | **Agent-as-Tool** | 子 Agent 对主 Agent 来说就是一个"工具" |
| **状态管理** | **无状态 Worker** | 子 Agent 用完即销毁，不保留状态 |

**一句话：** Deep Agents = Supervisor 拓扑 + Agent-as-Tool 通信 + 无状态 Worker 隔离。

对比其他框架：
- **LangGraph Supervisor**：子 Agent 有状态，可多轮交互（Handoffs 模式）
- **CrewAI Hierarchical**：Manager 动态分配任务给角色 Agent
- **AutoGen**：群聊/对话模式，更去中心化

---

### Q9: Deep Agents 的子 Agent 上下文的传递机制是怎样的？

**A：** 主 Agent 不是传递"全部上下文"，而是**有意识地传递指令**。

```
主 Agent 不传递：全部对话历史、其他子 Agent 的执行过程、其他工具返回结果
主 Agent 只传递：任务描述（task 参数）、子 Agent 自己的 system_prompt、子 Agent 自己的 tools
```

**类比：** 项目经理分配任务时，不会把整个公司财报塞给前端工程师，而是说"这个页面需要实现一个数据表格"。

**三阶段流程：**
1. **规划**（Plan）—— `write_todos` 拆解目标
2. **委派**（Delegate）—— `task()` 创建子 Agent，传递必要上下文
3. **合成**（Synthesize）—— 收齐结果，交叉验证，合并输出

---

### Q10: Deep Agents vs LangGraph vs LangChain 三层定位？

**A：** LangChain 产品矩阵三层：

| 层级 | 定位 | 适用场景 |
|------|------|---------|
| **LangChain** | 核心构建模块 | 快速上手，标准化 Agent 模式 |
| **LangGraph** | 底层运行时 | 极细粒度控制，有状态长运行工作流 |
| **Deep Agents** | Agent Harness（电池即用） | 自治 Agent，复杂非确定性长运行任务 |

**不是二选一：** Deep Agents 底层就是 LangGraph。想快速搭建用 Deep Agents，需要极细粒度控制用 LangGraph。

---

## 四、ReAct vs Plan-and-Execute

### Q11: ReAct 的核心循环是什么？主要缺点？

**A：** 核心循环：**Thought → Action → Observation → （重复 N 次）→ Final Answer**

```python
while not finished:
    thought = llm.invoke(prompt + scratchpad)  # LLM 思考
    action = parse_action(thought)             # 解析动作
    observation = execute_tool(action)         # 执行工具
    scratchpad += f"{thought}\nObs: {observation}"
```

**主要缺点（两步缺陷）：**
1. **每步都要 LLM 调用** — Token 和延迟都高
2. **缺乏全局视野** — 只看当前一步，容易走次优路径

---

### Q12: ReAct vs Plan-and-Execute 的区别？

**A：**

| 对比维度 | ReAct | Plan-and-Execute |
|---------|:-----:|:----------------:|
| 决策方式 | 走一步看一步 | 先定计划再执行 |
| LLM 调用次数 | 每次工具调用都调用 | 仅规划/重规划时调用 |
| 执行速度 | 慢（串行） | 快（可批量执行） |
| Token 消耗 | 高 | 低 |
| 复杂任务 | 弱（只看眼前一步） | 强（全局视角） |
| 灵活性 | 强（每步可调整） | 弱（需重规划） |

**类比：**
- **ReAct** = 蒙眼走迷宫（每步摸墙想方向）
- **Plan-and-Execute** = 看地图走迷宫（先规划再蒙眼走，走错重看地图）

---

### Q13: LangChain 的三种 Plan-and-Execute 变体？

**A：** LangChain 2024-02 发布了三种实现：

| 变体 | 执行方式 | 执行阶段用 LLM？ | 加速 |
|------|:-------:|:---------------:|:----:|
| **Plan-and-Execute（基础版）** | 串行 | 是（每步） | 1x |
| **ReWOO** | 串行（变量替换 #E1） | **否** | 1.2x |
| **LLMCompiler** | **DAG 并行** | 否 | **3.6x** |

**ReWOO 创新点：** `#E1` 变量引用让执行阶段纯变量替换 + 工具调用，完全不需要 LLM。

**LLMCompiler 创新点：**
- 输出 DAG 而非线性列表，自动识别可并行步骤
- Task Fetching Unit 调度器，依赖满足后自动触发
- 论文声称 **3.6 倍加速**

---

### Q14: Plan-and-Execute 为什么能节省 Token？

**A：** 规划阶段一次 LLM 调用生成完整计划，执行阶段可以直接调用工具无需 LLM 参与（如 ReWOO 的变量替换模式）。只有计划出问题时才需要 LLM 重规划。而 ReAct 每步工具调用都要走一遍"思考 → 决策"的 LLM 调用。

---

### Q15: Deep Agents 用的是哪种模式？

**A：** 本质上是 **Plan-and-Execute 的变体**——内置 `write_todos` 规划工具，然后通过 `task()` 子 Agent 执行。但它也吸收了 ReAct 的灵活性（执行过程中可动态调整计划），属于两种模式的**混合体**。

---

## 五、MCP、Tool Call、Skill

### Q16: Tool Call、MCP、Skill 三者的本质区别？

**A：** 三个不同抽象层级：

| 概念 | 层级 | 本质 | 类比 |
|------|:----:|------|------|
| **Tool Call** | 原语层 | LLM 调用外部函数的机制 | 打电话的动作 |
| **MCP** | 协议层 | 标准化工具接入标准 | 电话线+电话簿 |
| **Skill** | 编排层 | 多步骤工作流剧本 | 客服话术脚本 |

**三者协同关系：**

```
Skill（编排层：多步骤剧本）
   ↓ 编排
Tool Call（原语层：LLM 调用工具）
   ↓ 使用
MCP Server（协议层：标准化工具）
```

---

### Q17: MCP 和 Tool Call 是什么关系？

**A：** MCP 是 Tool Call 的**标准化上层**。Tool Call 是 LLM 的原生能力（JSON 格式的函数调用），MCP 定义了"工具怎么被发现、怎么描述、怎么调用"的标准协议。最终执行时，MCP 的工具还是会以 Tool Call 的形式被 LLM 调用。

**没有 MCP 之前：** 每个工具都要手写适配代码（curl → 解析 → 注册为 Tool）
**有 MCP 之后：** 配置 Server URL，自动发现所有工具

---

### Q18: 一个 Task 用 Skill 和用 MCP 都能做，怎么选？

**A：** 问两个问题：

1. **"Claude 应该在任意上下文中都能调用这个能力吗？"**
   - 是 → 用 MCP（通用能力）
   - 仅特定流程 → 用 Skill（流程内调用）

2. **"这是重复性的多步骤工作流吗？"**
   - 是 → 用 Skill（编排多步骤）
   - 单个操作 → 用 MCP

**总结：** MCP = 工具箱里的工具，Skill = 使用这些工具的菜谱。

---

### Q19: Skill 和 Prompt Engineering 的区别？

**A：** Skill 是**可复用、可共享、遵循开放标准（agentskills.io）的结构化指令包**，支持渐进式加载和脚本嵌入。Prompt Engineering 是一次性的提示词编写。当你发现反复告诉 LLM 同一套流程时，就应该做成 Skill。

---

## 六、Tool/Skill 过多与上下文管理

### Q20: Tool 或 Skill 太多导致选择注意力下降怎么解决？

**A：** 按工具数量分级处理：

| 工具数量 | 推荐方案 |
|:-------:|---------|
| < 10 个 | 全部加载，什么都不用做 |
| 10-30 个 | **Tool Search**（Anthropic 原生支持）+ 分组描述 |
| 30-100 个 | Tool Search + 分层路由 + 上下文压缩 |
| 100-1000 个 | Tool Search 或 Tool RAG + 分层路由 + Subagent 隔离 |
| 1000+ 个 | Tool Search（支持到 10,000）+ 多层路由 + 联邦架构 |

**首要方案：Anthropic Tool Search（动态按需加载）**
- 只给 LLM 一个"搜索工具"，需要时再按需加载
- 每次只返回 3-5 个最相关的工具
- 减少 85%+ 上下文消耗
- 有两种变体：Regex（关键词匹配）和 BM25（自然语言搜索）

**数据：** 50 个工具时准确率 84-95%，740 个时趋近 0%。Tool Search 能有效缓解。

---

### Q21: 上下文过度膨胀怎么解决？

**A：** 三步走：

1. **Tool Search / Tool RAG** — 减少工具定义的膨胀（效果最大，-85%）
2. **上下文压缩** — 定期清除历史 tool result、摘要压缩（50K → 5K，-90%）
3. **Subagent 隔离** — 把"脏活"隔离到独立上下文窗口，主 Agent 只收摘要

**Anthropic 建议：** "最安全的轻量压缩就是直接清除工具调用结果。一旦工具在历史深处被调用过，模型为什么还需要再看一遍原始结果？"

**预算控制：**
```python
AGENT_CONFIG = {
    "max_tool_calls": 25,
    "max_token_budget": 50000,
    "max_consecutive_errors": 3,
}
```

---

### Q22: Deep Agents 在工具选择问题上有什么帮助？

**A：** Deep Agents 的两个核心原语都在解决这个问题：

- **Subagent** → 上下文隔离，子 Agent 用独立上下文执行"脏活"，主 Agent 只收摘要，避免 Context Rot
- **Skill** → 渐进式暴露，只有技能名和描述预加载，完整指令按需加载

加上内置的上下文压缩、历史摘要、Prompt Caching 中间件，构成完整的防御体系。

---

## 七、关键数据速记

| 数据 | 来源 |
|------|------|
| 单 Agent 工具上限 10-15 个 | Anthropic |
| 多 Agent 提升并行任务 80.9% | Google |
| 多 Agent 降低顺序推理 39-70% | Google |
| Supervisor 改进后性能提升 50% | LangChain Benchmark |
| Swarm 比 Supervisor Token 更省 | LangChain |
| N 个 Agent → N(N-1)/2 通信路径 | Openlayer |
| 50 个工具选择准确率 84-95% | 业界调研 |
| 740 个工具选择准确率趋近 0% | 业界调研 |
| Tool Search 减少 85%+ 上下文消耗 | Anthropic |
| 摘要压缩 50K → 5K（-90%） | 业界实践 |
| LLMCompiler 加速 3.6x | 论文 |

---

## 八、面试回答框架建议

### 回答多智能体问题的万能结构

```
1. 分类：先列出有哪些模式/方案
2. 对比：用表格对比各方案的优缺点
3. 选型：根据场景给出决策建议
4. 陷阱：指出常见的坑
5. 数据：用数字支撑论点（Google 80.9%、39-70% 等）
```

### 框架选型回答模板

> "这个要看具体场景。对于需要最大控制的生产级工作流，我会选 LangGraph，它的 StateGraph 模型最灵活；如果是快速原型、团队含非工程师，选 CrewAI，它的角色化 API 最直观；如果需要 Agent 自己写代码并执行，选 AutoGen。但说实话，80% 的场景单 Agent 就够了。"

### Context 问题回答模板

> "核心原则是给每个 Agent 最小必需上下文。技术上有多层手段：第一层用 Tool Search 动态加载工具定义；第二层用 Subagent 隔离脏活；第三层做上下文压缩。Anthropic 的研究表明 Tool Search 可以减少 85%+ 的上下文消耗。"
