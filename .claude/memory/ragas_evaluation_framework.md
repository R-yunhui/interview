---
name: RAGAS 评估框架
description: RAGAS 五大核心指标、使用代码、CI/CD 集成方法
type: reference
---

# RAGAS 评估框架

RAGAS = RAG Assessment，最流行的 RAG 系统自动化评估框架。

## 五大核心指标

| 指标 | 含义 | 测法 | 优化方向 |
|------|------|------|----------|
| **Faithfulness（忠实度）** | 回答是否基于检索内容？有无编造？ | LLM 判断回答声明是否能从 context 推导 | prompt 约束"只基于参考资料回答" |
| **Answer Relevancy（答案相关性）** | 回答是否切题？ | LLM 判断答案和问题的匹配度 | 改进 prompt、改进检索质量 |
| **Context Precision（上下文精度）** | 检索到的 chunk 中有多少相关？ | LLM 判断每个 chunk 是否对回答有用 | 改进分块策略、加 rerank |
| **Context Recall（上下文召回率）** | 检索是否遗漏关键信息？ | 对比检索结果与 ground truth | 增大 top-k、改进 embedding 模型 |
| **Answer Correctness（答案正确性）** | 答案和标准答案是否一致？ | 语义相似度 + 事实对比 | 整体管线优化 |

## 使用示例

```python
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import (
    faithfulness, answer_relevancy,
    context_precision, context_recall, answer_correctness,
)

data_samples = {
    "question": ["你们的退款政策是什么？"],
    "answer": ["我们支持 7 天无理由退款，需保持商品完好。"],
    "contexts": [["本产品支持 7 天无理由退款，需保持商品完好无损。"]],
    "ground_truth": ["7 天无理由退款，需保持商品完好"],
}

dataset = Dataset.from_dict(data_samples)
result = evaluate(dataset, metrics=[faithfulness, answer_relevancy,
    context_precision, context_recall, answer_correctness])

print(result)
# {"faithfulness": 0.95, "answer_relevancy": 0.88,
#  "context_precision": 0.82, "context_recall": 0.75,
#  "answer_correctness": 0.90}
```

## CI/CD 集成

```python
# scripts/rag_eval.py
def run_eval():
    dataset = load_test_set("golden_test.jsonl")
    results = run_rag_on_dataset(dataset)
    scores = evaluate(results, metrics=[faithfulness, answer_relevancy])
    
    baseline = json.load(open("eval_baseline.json"))
    for metric, score in scores.items():
        drop = baseline[metric] - score
        if drop > 0.05:
            print(f"❌ {metric} 回归失败")
            sys.exit(1)
    print("✅ 所有指标通过")
```
