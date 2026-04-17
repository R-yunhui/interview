---
name: 知识库瘦身与数据治理
description: RAG 知识库为什么需要瘦身、四个瘦身动作、去重/过期清理/质量评分实现
type: reference
---

# 知识库瘦身与数据治理

## 为什么知识库需要瘦身

知识库不是越大越好。

- 100 个高质量文档 → 检索精准，回答质量高
- 5000 个混杂文档 → 检索噪声大，回答质量反而下降（Lost in the Noise）

原因：过期文档、重复文档、低质量文档、相似但不相关的内容淹没了有效信息。

## 瘦身四步曲

### 1. 去重

新文档入库前，和已有文档做相似度对比，> 0.95 认为是重复，拒绝或合并。

```python
new_doc_embedding = embed(new_doc)
existing = vector_db.search(new_doc_embedding)
if existing[0].score > 0.95:
    return "文档已存在，跳过"
```

### 2. 清理过期

每个文档加 metadata: `{"valid_until": "2026-12-31"}`，定时任务扫描删除。

### 3. 过滤低质量

- 文档 < 50 字 → 无效
- 全是空白/特殊字符 → 无效
- 纯情绪发泄（客服聊天） → 无效

用 LLM 批量判断是否有效。

### 4. 质量评分

入库时打分：
- 产品官方文档：1.0
- FAQ：0.8
- 客服有效解答：0.5
- 聊天记录：0.2

检索时加权排序，低质量的自然排后面。

## 清理脚本

```python
async def clean_knowledge_base():
    # 1. 清理过期文档
    expired = db.query("SELECT id FROM docs WHERE valid_until < NOW()")
    for doc_id in expired:
        vector_db.delete(ids=[doc_id])
    
    # 2. 去重
    all_docs = vector_db.get_all(limit=10000)
    duplicates = []
    for i, doc in enumerate(all_docs):
        for j, other in enumerate(all_docs[i+1:], i+1):
            sim = cosine_similarity(doc.embedding, other.embedding)
            if sim > 0.95:
                duplicates.append(shorter_id(doc, other))
    
    for dup_id in set(duplicates):
        vector_db.delete(ids=[dup_id])
    
    # 3. 重建索引
    collection.compact()
    collection.load()
```
