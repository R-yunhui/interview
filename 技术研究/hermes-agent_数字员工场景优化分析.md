# Hermes Agent 架构分析与数字员工场景优化方案

*调研日期: 2026-06-01*

---

## 一、Hermes Agent 架构概览

Hermes Agent（Nous Research，MIT 协议，174K+ Stars）是一个自改进的通用 AI Agent 框架。其核心架构如下：

```
用户请求
    │
    ├─ AIAgent.run_agent() —— 主循环（~12k LOC）
    │   ├── 提示词组装（system + 记忆 + 工具定义）
    │   ├── LLM 调用（多 Provider 支持）
    │   ├── 工具调度（model_tools.py）
    │   └── 上下文压缩（每轮/跨会话）
    │
    ├─ 工具系统（model_tools.py + tools/registry.py）
    │   ├── 工具自注册（import 时调用 registry.register()）
    │   ├── Toolset 组合（toolsets.py：包含/解析）
    │   ├── MCP 支持（tools/mcp_tool.py，双向 MCP 客户端+服务端）
    │   └── Tool Search（tools/tool_search.py，BM25 渐进式暴露）
    │
    └─ 基础设施
        ├── Provider 适配器（Anthropic/OpenAI/Ollama 等 200+）
        ├── 插件系统（pre/post_tool_call 钩子）
        ├── 记忆系统（SQLite + MEMORY.md + USER.md）
        └── 多平台网关（Telegram/Discord/Slack/微信等）
```

---

## 二、已具备的优化能力（开箱即用）

### 2.1 Tool Search — 渐进式工具暴露

这是 Hermes 内置的、与"语义工具选择"最接近的功能：

- **位置**：`tools/tool_search.py`
- **机制**：将 MCP 和非核心插件工具替换为三个桥接工具（`tool_search`、`tool_describe`、`tool_call`），核心工具（`_HERMES_CORE_TOOLS`，约 40+ 个）始终直接暴露
- **检索算法**：BM25 关键词匹配（非语义搜索）
- **阈值控制**：Context 的百分比（默认 10%），超过时激活
- **配置方式**：
  ```yaml
  # config.yaml
  tools:
    tool_search:
      enabled: auto    # auto | on | off
      threshold_pct: 10.0
      search_default_limit: 5
      max_search_limit: 20
  ```
- **优点**：零额外依赖，BM25 检索轻量级
- **局限**：BM25 只做关键词匹配，不能理解语义。对数字员工场景中用户口语化的任务描述（如"查一下昨天张三提交的报销单"）召回率有限

### 2.2 工具注册表（tools/registry.py）

- 单例注册表，支持动态注册/注销
- MCP 工具自动注册为 `mcp-{server_name}` 工具集
- 支持 `override=True` 覆盖已有工具
- 内置 `check_fn` 机制：发布时检查环境是否满足工具运行条件（如 Docker 是否运行）

### 2.3 Toolset 系统

- 支持 toolset 组合、包含解析、菱形依赖检测
- 通过 `enabled_toolsets` / `disabled_toolsets` 控制暴露的工具
- 平台工具集（如 `hermes-telegram`）统一引用 `_HERMES_CORE_TOOLS`，一致性高
- 支持自定义工具集创建

### 2.4 插件钩子系统

- `pre_tool_call`：在工具调用前拦截，可阻止调用
- `post_tool_call`：调用后观察
- `transform_tool_result`：转换工具结果
- 这为实现工具级断路器、预算追踪提供了扩展点

### 2.5 提供商 Fallback

- 多 Provider 自动故障转移
- Provider 路由规则（按模型、按成本）

### 2.6 上下文压缩

- 轮次切换时压缩旧消息为摘要
- 支持 session lineage（会话来袭）
- Anthropic Prompt Caching 支持（`system + last 3` 缓存断点）

---

## 三、缺失或需增强的能力

### 3.1 BM25 → 语义检索升级（高优先级）

| 当前状态 | 目标 |
|---|---|
| `tool_search` 使用 BM25 关键词匹配 | 改为 FAISS + embedding 语义检索 |
| 只对 MCP/插件工具做渐进式暴露 | 对所有非核心工具做语义选择 |
| 检索质量依赖工具名和描述中的关键词 | 理解用户口语化意图 |

**实现方案**：

```python
# 新增 tools/tool_index.py —— 语义工具索引
from sentence_transformers import SentenceTransformer
import faiss

class SemanticToolIndex:
    def __init__(self):
        self.model = SentenceTransformer('all-MiniLM-L6-v2')  # 22M 参数
        self.index = None
        self.tools_map = []
    
    def build_index(self, tool_defs):
        texts = [self._build_search_text(td) for td in tool_defs]
        embeddings = self.model.encode(texts, normalize_embeddings=True)
        self.index = faiss.IndexFlatIP(embeddings.shape[1])
        self.index.add(embeddings.astype('float32'))
        self.tools_map = list(tool_defs)
    
    def search(self, query, top_k=5):
        emb = self.model.encode([query], normalize_embeddings=True)
        scores, indices = self.index.search(emb.astype('float32'), top_k)
        return [self.tools_map[i] for i in indices[0] if i < len(self.tools_map)]
```

**为什么不直接用 BM25？**：数字员工场景中用户指令是自然语言（如"帮我把这个月的考勤汇总发给HR"），而非精确的工具名。BM25 依赖关键词匹配，语义嵌入能捕捉"考勤汇总→ `query_attendance_report`"这类隐式关联。

### 3.2 MCP 工具级断路器（高优先级）

| 当前状态 | 目标 |
|---|---|
| 工具调用失败时返回 `{"error": ...}` | 每个 MCP Server 有独立断路器 |
| 全局 try/except 兜底 | 连续 N 次失败 → 断开 T 秒 → 半开恢复 |

**实现方式**：利用已有的 `pre_tool_call` 钩子 + `registry.check_fn` 机制。

```python
# tools/circuit_breaker.py
class ToolCircuitBreaker:
    """工具级断路器"""
    def __init__(self, failure_threshold=3, recovery_timeout=60):
        self._failures = {}  # {tool_name: [timestamp, ...]}
        self._open_until = {}  # {tool_name: timestamp}
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
    
    def is_open(self, tool_name):
        if tool_name in self._open_until:
            if time.time() > self._open_until[tool_name]:
                del self._open_until[tool_name]  # 半开
                return False  # 允许一次试探
            return True
        return False
    
    def record_failure(self, tool_name):
        now = time.time()
        failures = self._failures.setdefault(tool_name, [])
        failures.append(now)
        failures[:] = [f for f in failures if now - f < 60]  # 60s 窗口
        if len(failures) >= self.failure_threshold:
            self._open_until[tool_name] = now + self.recovery_timeout
```

MCP 工具的可用性不可控（网络延迟、服务端挂掉），工具级断路器防止单个慢 MCP 拖垮整个 Agent。

### 3.3 步骤/Token/成本三层预算（高优先级）

| 当前状态 | 目标 |
|---|---|
| 仅 `recursion_limit`（默认 25）间接控制 | 显式的步骤数/Token/成本三层硬限制 |
| 无成本追踪 | 每次 LLM 调用 + 工具调用记录成本 |

**实现方式**：在 `AIAgent.run_agent()` 主循环中注入预算检查。

```yaml
# config.yaml
budget:
  max_steps: 25            # 最大工具调用步数
  max_tokens: 50000         # 最大 Token 消耗
  max_cost_usd: 0.50        # 最大成本（美元）
  on_exceed: "stop"         # stop | summarize | escalate
```

数字员工可能在后台无监督运行，没有预算限制可能导致 Token 费用失控。

### 3.4 多组件语义嵌入 → 动态工具集选择（中优先级）

当前 Hermes 的 toolset 选择是静态的（`hermes-cli`、`hermes-telegram` 等预定义组合），数字员工应**根据当前任务自动选择工具集**。

**不需要修改框架核心**，通过插件系统的 `pre_tool_call` 钩子可以实现：

```python
# 插件：动态工具集选择
def pre_tool_call(ctx):
    # 首次调用前，根据用户意图选择 toolset
    if ctx.is_first_call:
        intent = classify_intent(ctx.user_message)
        if intent == "data_analysis":
            ctx.enable_toolsets(["database", "code_execution", "web"])
        elif intent == "communication":
            ctx.enable_toolsets(["messaging", "email"])
```

### 3.5 MCP 工具结果缓存（中优先级）

| 当前状态 | 目标 |
|---|---|
| 无 MCP 结果缓存 | 对幂等 MCP 调用做 TTL 缓存 |
| 每次调用都走网络 | 缓存命中直接返回 |

MCP 工具（如查询数据库、查天气）通常是幂等的，设置 5-60s 的 TTL 缓存可以显著降低延迟和成本。

### 3.6 工具级可观测性（低优先级）

| 当前状态 | 目标 |
|---|---|
| `agent.log` 基本日志 | 每次工具调用的来源/MCP Server/延迟/Token 消耗/TTL 缓存状态 |

Hermes 已有的 `post_tool_call` 钩子是注入可观测性的理想位置。

---

## 四、实施路线图

### 阶段一：即时可用的内置能力（0 代码修改）

| 功能 | 配置方式 | 预期收益 |
|---|---|---|
| 启用 Tool Search | `config.yaml: tools.tool_search: auto` | MCP/插件工具不占用上下文 |
| Toolset 裁剪 | `enabled_toolsets: [core_tools]` 排除不需要的 | 减少不相关工具暴露 |
| Provider Fallback | `fallback_providers: [...]` | 提高可用性 |

### 阶段二：低侵入增强（2-3 天，不修改框架核心）

| 功能 | 实现方式 | 预期收益 |
|---|---|---|
| 工具级断路器 | Plugin `pre_tool_call` 钩子 + `tools/circuit_breaker.py` | 防止慢 MCP 拖垮 Agent |
| Token 预算追踪 | Plugin `post_tool_call` 钩子 + `BudgetTracker` | 防止费用失控 |
| MCP 结果缓存 | 装饰器模式包装 `dispatch()` | 降低延迟和外部调用量 |

### 阶段三：深度集成（1-2 周，修改 `model_tools.py`）

| 功能 | 修改范围 | 预期收益 |
|---|---|---|
| 语义工具选择 | 替换 `tool_search.py` BM25 → FAISS | 提高工具召回率 20-30% |
| 自适应 Top-K | 修改 `get_tool_definitions()` | 动态控制暴露的工具数量 |
| 步骤/Token/成本三层预算 | 修改 `AIAgent.run_agent()` 主循环 | 防跑飞安全网 |

### 阶段四：进阶优化（持续）

| 功能 | 描述 |
|---|---|
| 语义等价缓存 | 对功能等价但表达不同的 MCP 调用缓存 |
| 工具调用预测 | 用历史模式预测下一工具，减少选择开销 |
| Agent 成本仪表盘 | 实时展示每工具/每 MCP 的 Token 和成本 |

---

## 五、与数字员工场景的关键匹配分析

| 数字员工需求 | Hermes 现有能力 | 是否满足 | 增强建议 |
|---|---|---|---|
| 接入外部 MCP | `tools/mcp_tool.py` 完整支持 | ✅ | 断路器增强 |
| Skills 动态加载 | skills 系统 + Skill Hub | ✅ | 语义检索增强 |
| 多工具来源管理 | registry + toolset 系统 | ✅ | 动态 toolset 选择 |
| Token 成本控制 | 无显式预算控制 | ❌ | 阶段二/三 |
| 长时间无监督运行 | 有递归限制 | ⚠️ 部分 | 三层预算落地 |
| MCP 可用性保障 | 有错误处理 | ⚠️ 部分 | 断路器落地 |
| 自然语言→工具意图 | BM25 (弱语义) | ⚠️ 部分 | FAISS 语义升级 |

---

## 六、核心结论

**对数字员工场景的适配度：高（80% 开箱即用）**

Hermes Agent 的架构设计中已经考虑了大部分生产场景需求：

1. **Tool Search** 是一个优秀的渐进式工具暴露机制，先用默认配置跑起来即可获得收益
2. **注册表 + 工具集 + MCP 支持** 与数字员工的"内置工具 + MCP + Skills"场景高度匹配
3. **插件钩子系统** 提供了低侵入的扩展点，断路器、预算追踪等增强不修改核心代码

**需要自主开发的部分（约 20%）：**

1. 语义工具索引（替换 BM25 → FAISS）
2. 工具级断路器（利用钩子系统）
3. 三层预算控制（修改主循环）
4. MCP 结果缓存（装饰器模式）

**建议的实施策略**：阶段一（配置调优）立即执行，阶段二（插件扩展）并行开发，阶段三（核心修改）分批上线。
