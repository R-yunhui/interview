# Skills 大量加载与相似度处理

面试题：Agent 内部有几千个 skills，如何加载？描述相似如何处理？

## 一、Skills 加载策略

Skills 默认全量加载，每个 skill 的 name + description 都在 system prompt 里，N 个 skill = N 行描述，直接吃上下文。

### 解法：Skills 走 Tool Search 的 defer_loading 模式

```
Skills 包装为可检索资源
  → 初始上下文只放一个 skill_search tool
  → Claude 需要某个能力时，语义检索 top-k 相关 skill
  → 命中后展开 skill 完整 prompt 注入对话
  → 不碰 system prompt 前缀，prompt cache 不受影响
```

关键设计：
- 高频 skill（3-5 个）常驻，不延迟加载
- 其余全部 `defer_loading: true`，按需检索
- skill_search 搜索 skill 的 name + description + 使用场景

## 二、描述相似度问题

当两个 skill 描述相近时：

**问题 1：检索召回不精准**
```
skill_A: "搜索和查询知识库中的文档"
skill_B: "从知识库中检索相关信息"
→ 语义几乎一样，检索时分数接近，可能只召回一个或排序混乱
```

**问题 2：模型选择困难**
```
两个 skill 都命中了，Claude 不知道该调哪个
→ 可能随机选一个（不稳定）
→ 或者两个都调（浪费 token）
```

### 解法分三层

**第一层：描述差异化**

写 skill 描述时明确边界：
```
skill_A: "搜索本地知识库中的技术文档（PDF、Markdown）"
skill_B: "从线上 Confluence 知识库检索产品需求文档"
```
关键词差异（本地 vs 线上、技术文档 vs 需求文档）提高语义区分度。

**第二层：检索结果返回元信息**

不只是返回 skill 名，附带适用场景、前置条件、差异说明，让 Claude 做二次筛选。

**第三层：Skill 冲突检测**

注册 skills 时做相似度检测：
```python
for skill_a, skill_b in combinations(skills, 2):
    similarity = cosine(embed(skill_a.desc), embed(skill_b.desc))
    if similarity > 0.85:
        warn(f"{skill_a.name} 和 {skill_b.name} 描述过于相似")
```

## 三、完整架构

```
用户请求
    │
    ▼
┌─────────────────┐
│  路由层（常驻）   │  ← 3-5个高频 skill 直接可用
│  意图识别        │
└──────┬──────────┘
       │ 需要的能力不在常驻列表中
       ▼
┌─────────────────┐
│  skill_search    │  ← 向 skill 库做语义检索
│  （按需检索）     │     top-5 返回
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│  展开 skill 定义  │  ← tool_reference 注入对话正文
│  （prompt+cache） │     不影响 system prompt
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│  Claude 执行     │
└─────────────────┘
```

## 面试话术

> 几千个 skills 不能全量加载，消耗 token 且影响缓存。方案是 skill 也走 defer_loading + 语义检索的按需加载模式，3-5 个高频常驻，其余根据用户意图动态检索 top-5。
>
> 描述相似的问题，核心是在注册时做冲突检测（相似度阈值告警），在描述层面做语义差异化（明确适用场景和边界），在检索结果中附带差异说明让模型自主判断。
>
> 本质上就是把 skills 当 tools 管理，走同一套 tool_search 按需加载体系。
