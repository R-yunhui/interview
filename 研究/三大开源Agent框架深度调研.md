# 三大开源 Agent 框架深度调研报告

> 生成日期：2026-05-25 | 调研范围：DeerFlow 2.0、Hermes Agent、OpenClaw
> 调研目的：面试准备 + 技术选型参考

---

## 一、核心定位对比

| 维度 | DeerFlow 2.0 | Hermes Agent | OpenClaw |
|------|-------------|-------------|----------|
| **开发者** | 字节跳动 | Nous Research | 社区（Peter Steinberger） |
| **定位** | 超级 Agent Harness（任务执行引擎） | 自进化 AI Agent（"越用越聪明"） | Agent 网关 / 本地优先的执行框架 |
| **一句话** | "给AI一台电脑，让它自己干活" | "让Agent越用越聪明" | "连接聊天平台与LLM+工具的网关" |
| **设计哲学** | 执行优先 → Sub-Agent 编排 | 学习优先 → 闭环学习循环 | 连接优先 → 中心辐射式网关 |
| **技术栈** | Python + LangGraph 1.0 + LangChain | Python 3.11+，SQLite + FTS5 | Node.js/TypeScript，WebSocket |
| **GitHub Stars** | ~63,400+（2026.04） | ~110,000+（2026.05） | ~315,000+（2026.03，增速最快） |
| **首次发布** | v1: 2025.05 / v2重写: 2026.02 | 2026.02 | 2025.11（原名Clawbot） |
| **协议** | MIT | MIT | MIT |

---

## 二、架构设计深度对比

### 2.1 DeerFlow 2.0：主 Agent + Sub-Agent 编排

```
用户输入 → 主Agent(规划)
              │
    ┌─────────┼─────────┐
    ▼         ▼         ▼
 Sub-Agent  Sub-Agent  Sub-Agent  ← 并行执行子任务
 (搜索)     (分析)     (生成)
              │
              ▼
         结果汇总
```

**核心架构特征：**
- 基于 LangGraph 1.0 完全重写，与 v1 零代码共享
- **11 层中间件链**：认证、限流、日志、记忆注入、上下文压缩、工具路由、安全检查、沙箱隔离、结果验证、状态持久化、回调通知——从数千个 Agent 应用中提炼
- **动态 Sub-Agent 生成**：主 Agent 自动拆解复杂任务，生成多个隔离子 Agent 并行执行，结果自动汇总。每个子任务独立上下文，避免信息膨胀
- **Sandbox 支持**：Docker / Kubernetes / 本地三种沙箱模式，支持代码安全执行
- **Claude Code 集成**：通过 `/claude-to-deerflow` 命令直接对接
- 资源需求：最低 4vCPU / 8GB 内存

**关键能力：**
- 动态 Sub-Agent：复杂任务自动拆解、并行执行、结果自动汇总
- Docker 沙箱隔离：安全执行代码，用完即毁
- Markdown Skills 系统：公共技能（内置研究、报告、PPT、前端设计）+ 自定义技能
- MCP Server 可配置扩展
- 长期记忆（Long-Term Memory）
- 飞书 / Telegram / Slack 等 IM 集成

### 2.2 Hermes Agent：自进化 Agent 引擎

```
               ┌──────────────┐
               │  LLM Provider│ (OpenAI/Claude/Qwen...)
               └──────┬───────┘
                      │
┌─────────────────────▼─────────────────────┐
│              Agent 核心 (AIAgent)           │
│  ┌─────────┐ ┌──────────┐ ┌────────────┐  │
│  │ Prompt  │ │ Context  │ │  Memory    │  │
│  │ Builder │ │ Engine   │ │  Manager   │  │
│  └─────────┘ └──────────┘ └────────────┘  │
│  ┌─────────┐ ┌──────────┐ ┌────────────┐  │
│  │  Tools  │ │  Skills  │ │  MCP       │  │
│  │ (40+)   │ │ (自进化)  │ │  Client    │  │
│  └─────────┘ └──────────┘ └────────────┘  │
└──────────────────┬────────────────────────┘
                   │
         ┌─────────┼─────────┐
         ▼         ▼         ▼
       CLI      Gateway    API Server
     (交互式)  (Telegram   (REST/SDK)
                /Discord等)
```

**核心架构特征：**
- **闭环学习循环**（Closed Learning Loop）— 这是最大的差异化：Agent 从每次交互中自动创建 Skills、迭代优化、持久化知识
- **四层记忆架构**：MEMORY.md + USER.md（提示记忆）、SQLite 全文检索（会话存档）、技能记忆、用户建模
- **五层纵深防御**：用户授权、危险命令审批、容器隔离、凭据过滤、上下文注入扫描
- **40+ 内置工具**：终端、浏览器、文件操作、搜索、MCP、视觉、TTS、Cron 等
- **多 Provider 支持**：200+ 模型，`hermes model` 一键切换
- **6 种终端后端**：本地、Docker、SSH、Daytona、Modal、Singularity

**技能系统的三大进化路径：**
1. **技能创建**：检测到重复模式（如"5 次以上工具调用的复杂任务"），自动创建 SKILL.md
2. **技能迭代**：执行中发现更优方法，自动更新技能文档
3. **轨迹数据合成**：自动捕获高质量 Trajectory 数据，转为 ShareGPT 格式用于模型训练

### 2.3 OpenClaw：Gateway 微内核架构

```
┌──────────────┐     ┌──────────────────────┐
│ 消息平台     │     │  Gateway 网关        │
│ ─────────    │     │ ───────────────       │
│ Telegram    ─┼────→│  WebSocket Server    │──→ LLM (25+ Provider)
│ Discord    ─┼────→│  (127.0.0.1:18789)   │
│ WhatsApp   ─┼────→│  路由/状态管理/鉴权    │
│ Slack      ─┼────→│                      │
│ 微信/飞书  ─┼────→│                      │
│ 钉钉/QQ    ─┼────→│                      │
└──────────────┘     └──────────┬───────────┘
                                │
                    ┌───────────▼───────────┐
                    │   Agent 执行层         │
                    │  (ReAct 循环)          │
                    │  工具调用 / 代码执行    │
                    └───────────┬───────────┘
                                │
                    ┌───────────▼───────────┐
                    │  设备节点层            │
                    │  (macOS/iOS/Android)   │
                    └───────────────────────┘
```

**核心架构特征：**
- **中心辐射式架构（Hub-and-Spoke）**：Gateway 为唯一中枢，所有子系统通过标准化 WebSocket 通信
- **四层架构**：交互接入层 → 智能核心层 → 工具执行层 → 安全运维层
- **50+ 消息平台集成**：覆盖最广（微信、飞书、钉钉、Telegram、Discord 等）
- **25+ 模型 Provider**：包含中国厂商（GLM、Qwen、Moonshot、MiniMax）
- **3000+ 官方技能库**（ClawHub），但安全问题严重
- **Markdown 文件记忆系统**：MEMORY.md（长期）+ 每日日志（会话级）

---

## 三、核心能力逐项对比

### 3.1 记忆系统

| 维度 | DeerFlow 2.0 | Hermes Agent | OpenClaw |
|------|-------------|-------------|----------|
| 短期记忆 | 会话上下文 + 日志 | SQLite 全文检索 | 每日日志文件 |
| 长期记忆 | ✅ Long-Term Memory | ✅ 四层记忆架构 | ✅ MEMORY.md |
| 记忆检索 | 内置检索机制 | 多层检索 + nudge 提醒 | 语义搜索（需主动调用） |
| 用户建模 | ❌ | ✅ USER.md 持久化 | ❌ |
| 技能记忆 | ✅ Skills 文件 | ✅ 自动创建 + 迭代 | ❌ 手动下载 |

### 3.2 安全能力

| 维度 | DeerFlow 2.0 | Hermes Agent | OpenClaw |
|------|-------------|-------------|----------|
| 沙箱隔离 | ✅ Docker/K8s 沙箱 | ✅ 容器隔离 | ⚠️ 路径限制为主 |
| HITL 审批 | ❌ 未内置 | ✅ 五层防线 + 手动审批 | ✅ Ask Mode |
| 提示注入防护 | ✅ 安全检查中间件 | ✅ 上下文注入扫描 | ⚠️ 正则匹配（已曝漏洞） |
| CVE 历史 | 未发现严重CVE | 较少 | **8+ CVE**（含RCE严重漏洞） |
| 供应链安全 | ✅ 可控 | ✅ 自进化（不依赖外部市场） | ❌ ClawHub 大量恶意Skill |
| 企业级审计 | ✅ 中间件链审计 | ✅ 全链路日志 | ⚠️ 有限 |

### 3.3 多 Agent 协作

| 维度 | DeerFlow 2.0 | Hermes Agent | OpenClaw |
|------|-------------|-------------|----------|
| Sub-Agent | ✅ **动态生成** + 并行执行 | ❌ 单 Agent 为主 | ✅ 多 Agent 配置支持 |
| 编排模式 | LangGraph StateGraph | 单体 Agent 循环 | Gateway 路由 |
| 上下文隔离 | ✅ 每个 Sub-Agent 独立 | N/A | ❌ 共享上下文 |
| 协作复杂度 | 高（深度研究级） | 低（个人助手） | 中（团队协作） |

### 3.4 企业级特性

| 维度 | DeerFlow 2.0 | Hermes Agent | OpenClaw |
|------|-------------|-------------|----------|
| API Server | ✅ REST API | ✅ API Server | ✅ Control UI |
| 可观测性 | ✅ 11层中间件链追踪 | ✅ 全链路日志 | ⚠️ 有限 |
| 多租户 | ❌ | ⚠️ 有限 | ✅ RBAC |
| 水平扩展 | ✅ K8s 部署 | ⚠️ 单实例 | ✅ 多节点 |
| 二次开发 | ✅ Python/LangGraph | ✅ Python 易于修改 | ⚠️ TypeScript 中等 |

---

## 四、最新社区数据（2026年5月）

| 指标 | DeerFlow 2.0 | Hermes Agent | OpenClaw |
|------|-------------|-------------|----------|
| GitHub Stars | ~63,400+ | ~110,000+ | ~315,000+ |
| 增长速度 | 连续8周 Trending 榜首 | 2个月内从0到110K | 历史上增长最快的 GitHub 项目 |
| 贡献者 | 5000+ Forks | 240+ 贡献者，4800+ Commits | 大量社区贡献 |
| 主要用户群 | 开发者/研究人员 | 个人极客/安全敏感用户 | 个人/团队/企业 |
| 中国企业适配 | ✅ 字节出品，豆包/火山引擎 | ⚠️ 需额外配置 | ✅ 阿里云/腾讯云一键部署 |

---

## 五、适用场景与选型建议

### 5.1 DeerFlow 2.0 适合

- **复杂任务自动化**：需要 AI 自主完成数十分钟到数小时的研究、报告、开发任务
- **深度研究场景**：替代 OpenAI Deep Research，需要自托管数据主权
- **Sub-Agent 编排**：任务天然可拆解为多个子任务并行执行（如竞品分析、多维度报告）
- **已有 LangGraph 技术栈**的团队
- **对沙箱安全有要求**的代码执行场景

**不适合：** 简单的对话路由、个人日常助手、需要实时聊天的场景

### 5.2 Hermes Agent 适合

- **需要持续学习的 Agent**：Agent 需要从每次交互中沉淀经验、自我进化
- **数据安全敏感**：私有化部署，不做外部技能市场，自进化 Skill 不依赖第三方
- **稳定性优先**：5 美元/月的 VPS 就能流畅运行，崩溃率低
- **Python 开发者为主**的团队，需要易于二次开发的代码库
- **个人长期助手**：越用越懂你，跨会话记忆用户偏好和历史

**不适合：** 需要复杂多 Agent 协作的任务编排、需要大量第三方技能市场的场景

### 5.3 OpenClaw 适合

- **多消息平台统一接入**：需要同时对接微信/飞书/钉钉/Telegram/Discord 等 50+ 渠道
- **个人效率工具**：自动化日常任务、开发者工作流优化
- **IoT / 设备控制**：需要控制本地设备的场景（Node 节点架构）
- **团队协作 Agent**：Gateway 的多 Agent 配置适合团队场景

**不适合：** **对安全性有硬性要求的企业级场景**（已曝 8+ CVE、RCE 漏洞、恶意 Skill 供应链）；Windows 环境（Hermes 也不支持原生 Windows，需 WSL2）

---

## 六、安全风险深度对比（重点）

### OpenClaw 的安全危机

OpenClaw 在安全方面存在 **结构性风险**，这是选型时最重要的考量因素：

1. **CVE 漏洞**：
   - CVE-2026-25253（Critical）：一键 RCE，无需认证，浏览器即可劫持 localhost 实例
   - CVE-2026-25157（High）：沙箱隔离被绕过，可读取敏感配置
   - CVE-2026-24763（Medium）：会话 ID 泄露，总计 8+ 个 CVE

2. **恶意 Skill 供应链**：
   - "ClawHavoc"攻击：12% 的 ClawHub Skills 存在安全缺陷（341/2890）
   - 后续扫描：~20%（800+）Skills 为恶意，主要投放 Atomic macOS Stealer
   - 被删除的恶意 Skill 中 **34% 换了名字重新上架**

3. **公网暴露**：
   - Censys 追踪到 46.9 万个暴露实例（活跃 20.3 万）
   - 27.2% 存在高危漏洞
   - 默认绑定 0.0.0.0（旧版）→ 新版改 localhost 但仍有 ClawJacked 攻击

4. **Gartner 评价**："风险不可接受"

### Hermes Agent 的安全设计

Hermes 在设计之初就考虑了安全，**五层纵深防御**：
- 用户授权 + 危险命令审批 + 容器隔离 + 凭据过滤 + 上下文注入扫描
- 高风险操作（终端命令、写文件）默认需人工审批
- 纯 Python 代码库更易于审计

### DeerFlow 2.0 的安全

- Docker/K8s 沙箱隔离，不存在 ClawHub 式供应链问题
- Skills 官方内置 + 自定义，不依赖第三方市场
- 安全检查作为 11 层中间件的一环

---

## 七、对鱼泡科技面试的针对性建议

### 如果面试官问"你怎么看 DeerFlow / OpenClaw / Hermes"

参考回答框架：

> 这三个框架代表了三种不同的设计哲学，分别适合不同的场景。
>
> **OpenClaw** 定位是 Agent 网关，最强的是消息平台接入能力（50+ 渠道），加上 3000+ 的技能市场，个人开发者拿来用很香。但它有几个硬伤：安全漏洞太多（8 个 CVE，还有 RCE），ClawHub 恶意 Skill 泛滥，Gartner 都评价"风险不可接受"。作为企业级应用，安全这道坎很难迈过去。鱼泡有 1.1 亿用户、800 万企业客户数据，用 OpenClaw 作为底座风险太高。
>
> **Hermes Agent** 的设计理念是"自进化"——Agent 从每次交互中生成技能、积累经验、越用越强。它的安全设计也更好（五层防线）。我们团队在政企项目中深度用过 Hermes 做数字员工底座，HITL、API Server、MCP 集成这些特性在政企场景验证过。但对鱼泡的招聘 Agent 来说，Hermes 单 Agent 能力强，但多 Agent 协作编排不是它的强项。
>
> **DeerFlow 2.0** 字节出品，基于 LangGraph 构建，核心优势是 Sub-Agent 动态编排和沙箱安全执行。最像产品级的 Agent 框架，天然适合"拆解复杂任务 → 多 Agent 并行执行 → 统一汇总"的模式。招聘 Agent 的"需求挖掘 → 简历搜索 → 匹配打分 → 面试安排"多步骤流程，用 DeerFlow 的 Sub-Agent 模型来编排非常自然。字节也是国内大厂，中文生态和模型适配好。
>
> 但我觉得**不应该只选一个**。实际企业架构往往是分层的：
> - **接入层**：类似 OpenClaw 的消息网关思路，统一管理多渠道（APP/企微/Web）
> - **编排层**：DeerFlow 或 LangGraph 自建，做 Sub-Agent 的任务拆解和调度
> - **执行层**：Hermes 级别的 Agent 底座，处理具体的对话理解、信息抽取、工具调用
>
> 选型应该从这个角度思考，而不是问"哪个框架更好"。

### 对鱼泡项目的匹配度评估

| 维度 | 匹配度 | 说明 |
|------|--------|------|
| 消息平台集成（企微/APP） | OpenClaw 最强 | 但安全风险大，建议借鉴思路不自上框架 |
| Agent 编排（需求挖掘→匹配→邀约） | DeerFlow 最匹配 | Sub-Agent 动态编排模式天然适合 |
| Agent 自进化（越用越聪明） | Hermes 最匹配 | 面试官可能追问"Agent 怎么持续改进" |
| 安全合规 | Hermes > DeerFlow > OpenClaw | 鱼泡数据量大，安全优先 |

---

## 八、关键信息来源

1. DeerFlow 2.0 官方 README — https://github.com/bytedance/deer-flow/blob/main/README_zh.md
2. Hermes Agent 官方 — https://github.com/nousresearch/hermes-agent
3. OpenClaw vs Hermes Agent 深度对比 — CSDN/AtomGit https://gitcode.csdn.net/69e76d8c0a2f6a37c5a15923.html
4. OpenClaw 深度使用报告 — 腾讯云 https://cloud.tencent.com/developer/article/2639789
5. Hermes Agent 技术架构深度解析 — 腾讯云 https://cloud.tencent.com/developer/article/2665527
6. DeerFlow 2.0 深度解析 — CSDN https://gitcode.csdn.net/69c9d9ab0a2f6a37c59b79b5.html
7. OpenClaw 风险全链路分析 — 深信服 https://www.sangfor.com.cn/blog/215c5ff0de074c28a6a75b4dbe919b88
8. OpenClaw RCE 漏洞分析 — 看雪 https://bbs.kanxue.com/thread-290139.htm
9. OpenClaw 安全危机 — AWS https://aws.amazon.com/cn/blogs/china/enterprise-openclaw-security-deploy-architecture-guide
10. DeerFlow 2.0 字节开源 — InfoQ https://www.infoq.cn/article/u2p2ov5adpedh4cl26qo
11. Hermes Agent vs OpenClaw 对比 — 腾讯新闻 https://news.qq.com/rain/a/20260411A03F6A00
12. OpenClaw 生态安全事件 — 绿盟科技 https://blog.nsfocus.net/openclaw近期生态安全事件解读：从rce漏洞到skill供应链投毒分析
13. Hermes Agent 菜鸟教程 — https://www.runoob.com/ai-agent/hermes-agent.html

---

## 方法论说明

- 搜索了 15+ 个查询词覆盖三个框架的架构、安全、对比、社区数据
- 来源优先顺序：官方文档 > 权威安全机构报告 > 技术社区深度分析 > 新闻
- 安全性数据主要来源于深信服/绿盟/看雪/AWS 等安全机构，非自媒体
- 社区数据（Stars 数）随时间变化，截取至 2026 年 5 月
