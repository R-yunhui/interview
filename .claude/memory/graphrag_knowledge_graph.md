---
name: GraphRAG 知识图谱增强检索
description: GraphRAG 概念、普通 RAG 缺陷、知识图谱与向量检索结合方式、代码示例
type: reference
---

# GraphRAG 知识图谱增强检索

## 普通 RAG 的根本缺陷

普通 RAG 是"碎片化检索"，丢失了信息之间的关联。

```
Chunk 1: "张总上周和李总开会讨论了项目A的预算问题。"
Chunk 2: "项目A由王工负责开发，预计下月交付。"
Chunk 3: "李总对项目A的进度表示担忧。"

问题："张总负责的项目的预算是多少？"
→ 需要两步推理：张总→项目A→预算
→ 普通 RAG 做不到多跳查询
→ 向量检索可能只命中 Chunk 1，漏掉预算信息
```

## GraphRAG 的解决方案

GraphRAG = 知识图谱 + RAG。

**建索引阶段：**
文档 → LLM 提取实体和关系 → 构建知识图谱

```
实体：张总、李总、项目A、王工
关系：
  (张总) ──[参加]──→ (会议1)
  (李总) ──[参加]──→ (会议1)
  (会议1) ──[讨论]──→ (项目A)
  (项目A) ──[预算]──→ (500万)
  (项目A) ──[开发负责]──→ (王工)
  (李总) ──[担忧]──→ (项目A进度)
```

**检索阶段：**
```
问题："张总负责的项目的预算是多少？"
1. 识别实体 → "张总"
2. 图谱查询 → 张总→会议1→项目A→预算→500万
3. 把关系路径给 LLM → 生成回答
```

## 向量检索 + 知识图谱的分工

| | 向量检索 | 知识图谱 |
|---|---------|----------|
| **擅长** | 自由文本模糊匹配 | 精确实体关系查询 |
| **不擅长** | 跨文档推理、多跳查询 | 自由文本的模糊匹配 |
| **典型场景** | "项目预算相关的问题" | "谁负责项目A" |
| **推理能力** | 无 | 多跳推理 |

**最佳实践：两者结合**
先用向量检索找到入口 → 再用图谱扩展关联信息 → 给 LLM。

## 代码示例

```python
from langchain_community.graphs import Neo4jGraph
from langchain.chains import GraphCypherQAChain

graph = Neo4jGraph(url="bolt://localhost:7687", username="neo4j", password="password")

# 从文档提取实体和关系
def extract_entities_relations(text):
    result = llm.invoke(f"从以下文本中提取实体和关系：{text}")
    return result

for doc in documents:
    relations = extract_entities_relations(doc.text)
    for subject, predicate, obj in relations:
        graph.add_triplet(subject, predicate, obj)

# 查询
chain = GraphCypherQAChain.from_llm(llm=llm, graph=graph)
result = chain.run("张总负责的项目的预算是多少？")
```

## 一句话总结

普通 RAG 找到的是"语义相似的片段"，GraphRAG 找到的是"实体之间的精确关系"。向量负责"找到入口"，图谱负责"顺藤摸瓜"。
