# RAG 完整检索流程图（含异常处理 + 降级）

```mermaid
flowchart TD
    Start([用户提问]) --> IntentCheck{需要查知识库?}
    
    IntentCheck -- 否/闲聊 --> DirectAnswer[直接回答]
    DirectAnswer --> End([返回用户])
    
    IntentCheck -- 是 --> CacheCheck{缓存命中?}
    
    CacheCheck -- 是 --> ReturnCache[返回缓存结果]
    ReturnCache --> End
    
    CacheCheck -- 否 --> QueryRewrite[Query 改写]
    QueryRewrite --> QueryRewriteOK{改写成功?}
    QueryRewriteOK -- 否 --> UseOriginal[使用原始 query]
    QueryRewriteOK -- 是 --> MixedSearch
    
    UseOriginal --> MixedSearch[混合检索<br/>BM25 + 向量检索 并行]
    
    MixedSearch --> SearchOK{检索成功?}
    
    SearchOK -- 向量库超时 --> Retry1[重试1次<br/>5s退避]
    Retry1 --> RetryOK{成功?}
    RetryOK -- 否 --> BM25Only[仅用 BM25]
    RetryOK -- 是 --> RRF
    
    SearchOK -- 是 --> RRF[RRF 结果融合<br/>合并去重 top-20]
    
    BM25Only --> BM25OK{BM25 可用?}
    BM25OK -- 否 --> ModelFallback[降级: 模型直接回答<br/>标注"基于训练数据"]
    BM25OK -- 是 --> RRF
    
    RRF --> ThresholdFilter{有 score>0.7 的结果?}
    ThresholdFilter -- 否 --> ModelFallback
    ThresholdFilter -- 是 --> ParentLoad[父子块加载<br/>子块→父块 去重]
    
    ParentLoad --> ExpiredFilter{有过期文档?}
    ExpiredFilter -- 是 --> FilterExpired[过滤过期文档]
    ExpiredFilter -- 否 --> Rerank
    FilterExpired --> Rerank[Rerank 重排序<br/>Cross-Encoder]
    
    Rerank --> RerankOK{Rerank 成功?}
    RerankOK -- 否/超时 --> UseOriginalRank[用向量原始排序]
    RerankOK -- 是 --> TakeTop5
    
    UseOriginalRank --> TakeTop5[取 top-5]
    
    TakeTop5 --> ContextAssemble[Context 拼接<br/>system + 检索结果 + query]
    ContextAssemble --> TokenCheck{Token 超限?}
    TokenCheck -- 是 --> Compress[压缩/丢弃低分文档]
    TokenCheck -- 否 --> LLMCall
    
    Compress --> LLMCall[LLM 生成回答<br/>流式输出 SSE]
    
    LLMCall --> LLMAbnormal{LLM 异常?}
    
    LLMAbnormal -- 超时 --> LLMRetry[重试<br/>可换轻量模型]
    LLMRetry --> LLMRetryOK{成功?}
    LLMRetryOK -- 否 --> ErrorMsg[友好错误提示]
    LLMRetryOK -- 是 --> OutputCheck
    
    LLMAbnormal -- 断连 --> CancelLLM[取消 LLM 调用<br/>停止生成 省钱]
    CancelLLM --> End
    
    LLMAbnormal -- 正常 --> OutputCheck[输出校验<br/>敏感信息/格式/幻觉]
    
    OutputCheck --> CheckOK{通过?}
    CheckOK -- 否 --> Regen[重新生成/人工审核]
    Regen --> OutputCheck
    CheckOK -- 是 --> End
    
    ModelFallback --> End
    ErrorMsg --> End
    
    style Start fill:#e1f5fe
    style End fill:#c8e6c9
    style MixedSearch fill:#fff3e0
    style LLMCall fill:#fff3e0
    style Rerank fill:#fff3e0
    style ModelFallback fill:#ffebee
    style ErrorMsg fill:#ffebee
    style CancelLLM fill:#ffebee
```

## 降级链总结

```
正常: 意图识别 → 缓存 → 混合检索 → RRF → 过滤 → 父子块 → Rerank → LLM
  ↓ 向量库超时
  重试1次 → 失败 → 仅 BM25 → LLM
  ↓ BM25 也挂了
  模型直接回答（标注"基于训练数据"）
  ↓ 模型也挂了
  友好提示："服务暂时不可用，请稍后重试"
```
