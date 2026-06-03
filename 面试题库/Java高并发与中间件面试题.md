# Java 高并发、JVM、线上调优、Kafka、MySQL 面试题

> 整理时间：2026-06-02
> 来源：JavaGuide、小林 Coding、知乎专栏、腾讯云开发者社区、面试鸭等 2025-2026 真实面经

---

## 第一部分：Java 并发编程基础

### 1. synchronized 的原理和优化？JDK 1.6 之后做了哪些改进？

**A：** synchronized 是 Java 内置的互斥锁，底层通过 monitor 对象实现。

**JDK 1.6 之后的锁优化（关键演进）：**

```
无锁 → 偏向锁 → 轻量级锁（自旋锁）→ 重量级锁
```

| 锁状态 | 适用场景 | 机制 |
|:------:|---------|------|
| **偏向锁** | 只有一个线程访问同步块 | 在对象头记录线程 ID，消除 CAS |
| **轻量级锁** | 多线程交替访问，无竞争 | CAS 自旋，避免线程切换 |
| **重量级锁** | 多线程竞争激烈 | 操作系统互斥量，线程阻塞/唤醒 |

**锁升级是单向的：** 偏向锁 → 轻量级锁 → 重量级锁，不可降级。

**面试加分点：**
> JDK 15 以后逐步废除了偏向锁（维护成本高），目前默认偏向锁已禁用。如果面试官问到最新的，可以说"2026 年的 JDK 已经默认偏向锁禁用了，直接走轻量级锁"。

---

### 2. volatile 关键字的作用和原理？

**A：** volatile 保证**可见性**和**有序性**，不保证原子性。

**两个核心能力：**
1. **可见性**：写 volatile 变量时强制刷新到主内存，读时从主内存读取，禁止线程本地缓存
2. **有序性**：插入内存屏障（Memory Barrier），禁止指令重排序

**不能替代 synchronized 的场景：**
- 复合操作不原子（如 `count++` 含读-改-写三步）
- 需要多变量同时一致时

**经典使用场景：**
- 状态标志位
- DCL（Double-Checked Locking）单例模式的 `instance` 声明

---

### 3. ThreadLocal 原理和内存泄漏问题？

**A：** ThreadLocal 为每个线程维护一份变量副本，实现线程隔离。

**原理：** 每个 Thread 对象持有一个 ThreadLocalMap，key 是 ThreadLocal 实例（弱引用），value 是变量值。

**内存泄漏问题：**
```
Thread → ThreadLocalMap → Entry(key=弱引用ThreadLocal, value=强引用)
  ↓ GC 后 key 被回收，value 不为 null
  ↓ Entry 无法被访问，value 造成内存泄漏
```

**解决方案：**
1. ThreadLocal 使用完后调用 `remove()` 清理
2. 线程池场景尤其注意——线程复用导致 value 一直存活

**面试场景题：**
> 用 ThreadLocal 做用户上下文传递，线上发现 OOM。排查后发现是线程池的线程没有 remove()，导致大量请求的用户信息一直滞留在线程的 ThreadLocalMap 中。修复：在请求拦截器的 finally 块中调用 ThreadLocal.remove()。

---

### 4. Java 线程池的核心参数和运行原理？

**A：** ThreadPoolExecutor 的核心参数：

| 参数 | 含义 |
|:----:|------|
| **corePoolSize** | 核心线程数（即使空闲也保留）|
| **maximumPoolSize** | 最大线程数 |
| **keepAliveTime + unit** | 非核心线程空闲存活时间 |
| **workQueue** | 任务队列（阻塞队列）|
| **threadFactory** | 线程工厂 |
| **handler** | 拒绝策略 |

**任务提交流程：**

```
提交任务
  ├─ 工作线程 < corePoolSize → 创建新线程执行
  ├─ 工作线程 >= corePoolSize → 放入阻塞队列
  ├─ 队列已满 → 创建非核心线程（直到 maximumPoolSize）
  └─ 线程数已达 maximumPoolSize → 执行拒绝策略
```

**四种拒绝策略：**
1. **AbortPolicy**（默认）：抛 RejectedExecutionException
2. **CallerRunsPolicy**：调用线程自己执行（降速，反压）
3. **DiscardPolicy**：静默丢弃
4. **DiscardOldestPolicy**：丢弃最旧任务，重提新任务

**线程池大小估算公式：**
- **CPU 密集型**：`N + 1`（N 为 CPU 核心数）
- **IO 密集型**：`2N` 或 `N / (1 - 阻塞系数)`

**面试场景题：**
> 查 10 万条数据，分 20 个线程并行执行，怎么用线程池做？
> 答：用 `Executors.newFixedThreadPool(20)` 或自定义 ThreadPoolExecutor。
> 关键点：要注意每个线程查 5000 条数据，防止 OOM。优化思路——用流式分页 + Future 分批提交，不要一次性加载所有数据到内存，每条线程查完就处理完再释放。

---

### 5. AQS 的原理是什么？哪些并发工具基于 AQS？

**A：** AbstractQueuedSynchronizer（AQS）是 Java 并发包的基石，提供了一个基于 **CLH 队列** 的同步框架。

**核心原理：**
```
同步状态（state） + CLH 双向等待队列

获取锁：
  尝试 CAS 设置 state → 成功则获取锁
  失败则封装为 Node 入队 → 阻塞等待 → 前驱节点唤醒

释放锁：
  CAS 释放 state → 唤醒后继节点
```

**基于 AQS 的工具：**
| 工具 | 作用 |
|:----:|------|
| **ReentrantLock** | 可重入锁（公平/非公平）|
| **Semaphore** | 信号量，控制并发数 |
| **CountDownLatch** | 倒计时器，等待 N 个线程完成 |
| **CyclicBarrier** | 循环屏障，N 个线程到达后一起执行 |
| **ReentrantReadWriteLock** | 读写锁 |

---

## 第二部分：高并发场景题

### 6. 秒杀系统如何设计？

**A：** 秒杀的核心挑战：**高并发 + 库存准确 + 防超卖**。

**架构分层：**

```
用户 → CDN（静态资源）
  ↓
Nginx（限流、负载均衡）
  ↓
网关层（限流：令牌桶/滑动窗口）
  ↓
业务层（Redis 预减库存 → MQ 异步下单 → 数据库最终扣减）
  ↓
Redis Cluster / MySQL（数据层）
```

**秒杀系统的四把利器：**

| 策略 | 说明 | 技术实现 |
|:----:|------|---------|
| **限流** | 控制入口流量 | 令牌桶（Guava RateLimiter）、Sentinel |
| **削峰** | 异步化，平缓流量波峰 | MQ 异步下单 |
| **缓存** | 提前扣减库存到 Redis | Redis DECR 原子操作 |
| **防超卖** | 数据库最终一致性 | 乐观锁：`update stock where stock > 0` |

**为什么不直接在数据库扣库存？**
> 单机数据库 QPS 只有几千，秒杀流量可达几十万 QPS。Redis 单机能抗 10 万 QPS，且 `DECR` 是原子操作，天然防超卖。

**乐观锁 SQL：**
```sql
UPDATE seckill_stock SET stock = stock - 1 
WHERE product_id = ? AND stock > 0;
```
这条 SQL 利用数据库的行锁 + 条件判断防超卖，但高并发下会有大量行锁竞争。所以先走 Redis 预减，再到数据库。

**面试核心追问：**
> Q: Redis 减库存成功了，数据库下单失败怎么办？
> A: 不要回滚 Redis！让 Redis 的库存慢慢"恢复"——引入兜底机制：定时脚本扫描订单状态，将超时未支付订单的库存回补 Redis。

---

### 7. 如何设计一个高可用的分布式锁？

**A：** 分布式锁的三要素：**互斥、防死锁、可重入**。

**方案对比：**

| 方案 | 优点 | 缺点 |
|:----:|------|------|
| **Redis SETNX + 过期** | 简单、性能好 | 单点风险、锁过期问题 |
| **Redisson** | 看门狗自动续期，防锁过期 | 依赖 Redis |
| **ZooKeeper** | 强一致性、自动释放 | 性能较 Redis 差 |

**Redis 分布式锁的正确实现（Redisson）：**

```java
// 1. 获取锁（自动续期：看门狗默认 30 秒）
RLock lock = redissonClient.getLock("order:pay:123");
lock.lock();
try {
    // 业务逻辑
} finally {
    lock.unlock();  // 2. 必须 finally 释放
}
```

**关键陷阱：**
- 用 SETNX + expire 不是原子操作 → 改用 `SET key value NX EX seconds`
- 锁过期而业务未完成 → 用 Redisson 看门狗自动续期
- 锁被其他线程释放 → value 用 UUID + 线程 ID，释放前判断

---

### 8. 什么是 CAS？有什么问题？如何解决 ABA？

**A：** CAS（Compare And Swap）是乐观锁的核心机制，包含三个操作数：**内存地址 V、期望值 A、新值 B**。如果 V 的值等于 A，则设为 B，否则不操作。

**优点：** 无锁，避免线程切换，性能高
**缺点：**

| 问题 | 说明 | 解决方案 |
|:----:|------|---------|
| **ABA 问题** | A→B→A，CAS 认为没变过 | AtomicStampedReference（加版本号）|
| **自旋开销** | 长时间自旋浪费 CPU | 自适应自旋 + Thread.yield() |
| **只能单变量** | 不能同时 CAS 多个变量 | AtomicReference + 封装对象 |

**ABA 问题详解：**
> 线程 1 CAS(A→B) 被阻塞，线程 2 把 A 改成 B 又改回 A，线程 1 醒来 CAS 成功——但实际上数据已经变过。用带版本号的 AtomicStampedReference 解决。

---

## 第三部分：JVM

### 9. JVM 内存区域划分？各区域的作用？

**A：** JVM 内存分为线程私有和线程共享两大类：

**线程私有：**
- **程序计数器**：当前线程执行的字节码行号
- **Java 虚拟机栈**：存储栈帧（局部变量表、操作数栈、方法出口），方法调用→入栈，结束→出栈
- **本地方法栈**：为 Native 方法服务

**线程共享：**
- **堆（Heap）**：存放对象实例，GC 管理的主要区域
- **方法区（Metaspace）**：类信息、常量、静态变量

**JDK 8+ 变化：**
- 永久代（PermGen）→ 元空间（Metaspace），使用本地内存
- 字符串常量池移到堆中

---

### 10. JVM 垃圾回收算法和垃圾回收器？

**A：**

**三大基础算法：**

| 算法 | 原理 | 特点 |
|:----:|------|------|
| **标记-清除** | 标记存活对象→清除未标记对象 | 产生碎片 |
| **标记-复制** | 内存对半分，存活对象复制到另一半 | 无碎片，但浪费一半空间 |
| **标记-整理** | 标记存活→移动到一起→清理边界外 | 无碎片，效率低于复制 |

**常用垃圾回收器对比（JDK 11+ 推荐）：**

| 回收器 | 适用区域 | 算法 | 特点 |
|:------:|:-------:|:----:|------|
| **G1**（默认）| 全堆 | Region 分区 + 复制 | 可预测停顿，默认 |
| **ZGC** | 全堆 | 染色指针 + 并发 | 毫秒级停顿，超大堆（TB 级）|
| **Shenandoah** | 全堆 | 并发压缩 | 低停顿，与 ZGC 类似 |

**G1 核心原理：**
- 堆分为 2048 个 Region
- 优先回收垃圾最多的 Region（Garbage First 名字的由来）
- 通过 `-XX:MaxGCPauseMillis=200` 控制最大停顿时间

**ZGC 核心特点：**
- 停顿时间**不超过 10ms**，与堆大小无关
- 支持 4TB 超大堆
- JDK 21 已生产就绪

---

### 11. 如何做 JVM 调优？常用参数？

**A：** JVM 调优分为**内存调优**和**GC 调优**。

**常用参数：**

```bash
# 堆内存
-Xms4g -Xmx4g              # 初始/最大堆（通常设一样避免扩容）
-Xmn2g                     # 新生代大小

# Metaspace
-XX:MetaspaceSize=256m     # 元空间初始大小
-XX:MaxMetaspaceSize=256m  # 元空间最大值

# GC 选择
-XX:+UseG1GC               # 显式指定 G1（JDK 11+ 默认）
-XX:+UseZGC                # 使用 ZGC（JDK 21+）

# GC 日志
-Xlog:gc*:file=gc.log:time,uptime,level,tags

# OOM 自动 dump
-XX:+HeapDumpOnOutOfMemoryError
-XX:HeapDumpPath=/path/to/dump.hprof
```

**调优原则：**
1. **不要调优你没度量过的东西**——先监控再调整
2. **关注三个指标**：停顿时间、吞吐量、内存占用
3. **GC 调优的终点是让 GC 不发生**——代码层面的优化（减少对象创建、使用对象池）往往效果更显著

---

### 12. 线上 OOM 如何排查？（必考场景题）

**A：** 系统性排查流程：

```
现象：应用响应变慢或崩溃，日志出现 OutOfMemoryError
  ↓
Step 1: 确认问题类型
  top / free -m  →  看系统内存
  jps -l         →  定位 Java 进程 PID
  jstat -gcutil <PID> 1s  →  看 GC 情况（Full GC 频繁？）
  ↓
Step 2: 生成堆转储
  jmap -dump:live,format=b,file=/tmp/heap.hprof <PID>
  或配置 -XX:+HeapDumpOnOutOfMemoryError（自动 dump）
  ↓
Step 3: 分析堆转储（MAT / JProfiler）
  ① 看大对象（Dominator Tree）：哪个对象占用最多内存
  ② 看 GC Roots 引用链：为什么没被回收
  ③ 查线程栈：哪段代码在创建这些对象
  ↓
Step 4: 定位代码问题
  常见原因：
  ① 静态集合类（HashMap/ArrayList）只增不减 → 引入 LRU 缓存
  ② 资源未关闭（IO 流、数据库连接）→ try-with-resources
  ③ 大对象直接进入老年代 → 分批处理
```

**面试中的 STAR 案例：**
> **S**：电商大促期间订单系统 OOM，频繁 Full GC 后崩溃
> **T**：在 10 分钟内定位并恢复
> **A**：jstat 发现老年代使用率 99%+ → jmap dump → MAT 分析发现 HashMap 对象占用 1.2GB，被静态集合 `OrderCache.cache` 持有 → 原因是缓存没有过期策略，350 万条目只增不减
> **R**：引入 LRU 缓存 + 过期机制，老年代稳定在 45%

---

### 13. 线上 CPU 100% 如何排查？

**A：**

```
top -c           → 找到 CPU 最高的 Java 进程 PID
top -Hp <PID>    → 找到 CPU 最高的线程 TID（十六进制）
printf "%x\n" <TID>  → 转为十六进制
jstack <PID> | grep -A 30 <十六进制TID>  → 看线程堆栈
```

**典型原因：**
1. **死循环**：无限 while 循环或递归
2. **频繁 Full GC**：内存不足导致 GC 线程占用 CPU
3. **锁竞争**：大量线程 BLOCKED/WAITING，上下文切换频繁
4. **正则表达式回溯**：灾难性回溯导致 CPU 飙高

**Arthas 快速定位：**

```bash
# 安装并启动
curl -O https://arthas.aliyun.com/arthas-boot.jar
java -jar arthas-boot.jar

# 查看最耗 CPU 的线程
thread -n 3

# 查看方法调用耗时
trace com.example.OrderProcessor calculateDiscount '#cost > 100'

# 查看方法参数和返回值
watch com.example.OrderProcessor calculateDiscount '{params,returnObj}' -x 2
```

---

## 第四部分：Kafka

### 14. Kafka 如何保证消息不丢失？

**A：** 从**生产者 → Broker → 消费者**三个环节各自保证：

**生产者端（保证消息到达 Broker）：**
```java
// 方案一：ack = all（最安全）
props.put("acks", "all");
// 方案二：同步发送 + 重试
RecordMetadata metadata = producer.send(record).get();
// 方案三：回调处理
producer.send(record, (metadata, exception) -> {
    if (exception != null) { /* 重试或记录 */ }
});
```

**Broker 端（保证消息不丢在服务器）：**
- 副本数 `replication.factor >= 3`
- 最小 ISR 副本数 `min.insync.replicas = 2`
-  unclean.leader.election.enable = false（不允许非 ISR 副本成为 Leader）

**消费者端（保证消息不丢在消费）：**
- **先处理业务逻辑，再提交 offset**（而非先提交再处理）
- 禁用自动提交：`enable.auto.commit=false`
- 手动提交：幂等处理 + 记录 offset

**端到端可靠性配置总结：**
```
acks=all + min.insync.replicas=2 + replication.factor>=3
+ 生产者重试(retries=3) + 消费者手动提交offset
```

---

### 15. 如何保证消息顺序消费？

**A：** Kafka 只能保证同一分区内的消息有序。

**方案一：单分区（吞吐量受限）：**
> 一个 Topic 只用一个分区，保证全局顺序，但吞吐量大幅下降

**方案二：按业务 Key 路由到同一分区（推荐）：**
```java
// 相同 orderId 的消息进同一分区
producer.send(new ProducerRecord<>("order_topic", 
    orderId,           // Key 相同 → 同一分区
    orderMessage));
```

**方案三：分区数为 1 的 Topic（特殊场景）：**
> 对顺序要求极高的场景（如数据库 binlog 同步）

**注意：** 多分区 + 全局消费端并发 = 无法保证顺序。消费端也要单线程消费同一分区。

---

### 16. 如何保证消息不被重复消费？（幂等性）

**A：** 重复消费是 MQ 系统的天然问题（网络超时后重试导致），必须在消费端做幂等。

**幂等方案对比：**

| 方案 | 适用场景 | 实现 |
|:----:|---------|------|
| **数据库唯一键** | 写数据库场景 | 唯一约束保证不插入重复 |
| **Redis 去重** | 高并发场景 | SETNX 记录消息 ID，几分钟过期 |
| **状态机** | 有状态业务 | 判读当前状态，只处理允许的状态流转 |
| **前置去重表** | 通用方案 | 业务表操作前先查去重表 |

**生产实践：**
```java
// 方案一：利用数据库唯一键（最简单的幂等）
@Transactional
public void processOrder(Message msg) {
    // INSERT 如果 order_id 唯一键冲突，说明已处理
    orderDao.insertWithUniqueKey(msg.getOrderId());
    // 后续业务逻辑
}

// 方案二：Redis 去重（适合高并发）
public boolean isDuplicate(String msgId) {
    return redisTemplate.opsForValue()
        .setIfAbsent("msg:" + msgId, "1", Duration.ofMinutes(5));
}
```

**面试加分：**
> Kafka 的下游消费者宕机后重启，会从上次提交的 offset 开始消费。如果业务处理完了但 offset 没来得及提交，就会重复消费。幂等是**必须**做的，不是可选项。

---

### 17. Kafka 的高可用架构是如何实现的？

**A：** Kafka 高可用依赖**分区副本机制**。

**核心概念：**
```
Topic
  ├─ Partition 0 (Leader + Follower1 + Follower2)
  ├─ Partition 1 (Follower0 + Leader + Follower2)
  └─ Partition 2 (Follower0 + Follower1 + Leader)
```

| 角色 | 说明 |
|:----:|------|
| **Leader** | 每个分区有一个 Leader，处理所有读写请求 |
| **Follower** | 从 Leader 同步数据，Leader 故障时选举新 Leader |
| **ISR（In-Sync Replica）** | 与 Leader 保持同步的副本集合 |

**容错机制：**
- Leader 宕机 → Controller 从 ISR 中选举新 Leader
- 副本数建议 3，min.insync.replicas=2
- 容忍 **N-1** 个 Broker 故障（N 为副本数）

---

## 第五部分：MySQL

### 18. B+ 树索引的原理？为什么 MySQL 用 B+ 树？

**A：** B+ 树是多路平衡搜索树，MySQL InnoDB 默认索引结构。

**B+ 树特点：**
- 非叶子节点只存**索引**，不存数据
- 叶子节点存**完整数据**，且形成**有序链表**
- 高度通常 2-4 层，千万级数据也只需 3-4 次 IO

**B+ 树 vs B 树 vs 红黑树：**

| 对比 | B+ 树 | B 树 | 红黑树 |
|:----:|:-----:|:----:|:------:|
| 叶子节点链表 | ✅ 有 | ❌ 无 | ❌ 无 |
| 非叶子存数据 | ❌ 不存 | ✅ 存 | ✅ 存 |
| 范围查询 | ✅ 快（链表遍历）| ❌ 慢（回溯）| ❌ 慢 |
| IO 次数 | 树的深度*一次 | 树的深度*一次 | logN |

**为什么选 B+ 树：**
1. **范围查询高效**：叶子节点形成链表，不需要像 B 树那样回溯
2. **IO 次数稳定**：所有数据都在叶子节点，查询次数 = 树高
3. **磁盘友好**：每个节点对应一个页（16KB），充分利用磁盘预读

**计算题：** 高度为 3 的 B+ 树可以存多少数据？
> 假设一行数据 1KB，每个节点 16KB → 每页存 16 条。
> 非叶子节点每个 key 占 8B + 指针 6B = 14B → 一页存 `16*1024/14 ≈ 1170` 个。
> Level 1: 1 页, Level 2: 1170 页, Level 3: 1170×1170×16 ≈ **2190 万条**。

---

### 19. 聚簇索引和非聚簇索引的区别？

**A：**

| 对比 | 聚簇索引 | 非聚簇索引（二级索引）|
|:----:|:-------:|:-----------------:|
| **叶子节点** | 完整行数据 | 主键值 |
| **数据存储** | 索引和数据一体 | 索引和数据分离 |
| **数量** | 只有一个 | 可以有多个 |
| **回表** | 不需要 | 查到主键后需要回表查询 |
| **InnoDB 主键** | 默认是聚簇索引 | —— |

**回表（Extra: Using index condition）：**
```sql
-- select * 需要回表：idx_name 叶子是 id，查到 id 后回表查完整行
SELECT * FROM user WHERE name = '张三';  -- 回表

-- select id 不需要回表（覆盖索引）
SELECT id FROM user WHERE name = '张三';  -- 不回表
```

**覆盖索引优化（Extra: Using index）：**
> 索引已经包含了查询所需的所有字段，直接返回，不需要回表。

---

### 20. 最左匹配原则是什么？哪些情况会导致索引失效？

**A：** 最左匹配：联合索引（a, b, c）相当于创建了（a）、（a,b）、（a,b,c）三个索引。查询条件必须从最左列开始。

**索引失效的常见场景：**

| 场景 | 示例 | 失效原因 |
|:----:|------|:--------:|
| **违反最左匹配** | where b=1 | 没用到 a |
| **范围查询右边失效** | where a>1 and b=1 | 范围查询（>,<,>=,<=）后的列索引失效 |
| **LIKE 以 % 开头** | where name like '%张' | 无法利用前缀匹配 |
| **对索引列做函数操作** | where LENGTH(name)=5 | 索引存的是原始值 |
| **隐式类型转换** | where phone=123（phone 是 varchar）| 字符串 vs 数字 |
| **OR 条件** | where a=1 or b=1 | OR 两边不一定都有索引 |
| **!= 和 NOT IN** | where status != 1 | 不等于不命中索引 |

**面试场景题：**
> 联合索引（a, b, c），以下哪些会走索引？
> - `where a=1` ✅ 走 a
> - `where a=1 and b=2` ✅ 走 a,b
> - `where a=1 and b=2 and c=3` ✅ 走 a,b,c
> - `where a=1 and c=3` ✅ 走 a（但 c 不走，因为跳过了 b）
> - `where b=2 and c=3` ❌ 不走索引（没用到 a）

---

### 21. MySQL 事务隔离级别？MVCC 原理？

**A：** 四种隔离级别：

| 级别 | 脏读 | 不可重复读 | 幻读 |
|:----:|:----:|:---------:|:----:|
| **READ UNCOMMITTED** | ✅ | ✅ | ✅ |
| **READ COMMITTED** | ❌ | ✅ | ✅ |
| **REPEATABLE READ（默认）** | ❌ | ❌ | ✅ |
| **SERIALIZABLE** | ❌ | ❌ | ❌ |

**MVCC（多版本并发控制）原理：**

```
每行记录有两个隐藏列：DB_TRX_ID（事务ID）、DB_ROLL_PTR（回滚指针）
  ↓
ReadView 结构：
  m_ids: 活跃的事务 ID 列表
  min_trx_id: 最小活跃事务 ID
  max_trx_id: 下一个事务 ID
  creator_trx_id: 创建该 ReadView 的事务 ID
  ↓
可见性判断：
  DB_TRX_ID < min_trx_id → 已提交，可见
  DB_TRX_ID in m_ids → 未提交，不可见（去 Undo Log 找上一版本）
  DB_TRX_ID >= max_trx_id → 未来事务，不可见
```

**Repeatable Read 如何实现：**
> 事务开始时创建 ReadView，整个事务期间**复用同一个 ReadView**。
> Read Committed 则是每次查询都重新创建 ReadView。
> 这就是 RR 能解决不可重复读的原理。

**MVCC + Next-Key Lock 解决幻读：**
> RR 级别下，MVCC 解决快照读的幻读，Next-Key Lock（行锁 + 间隙锁）解决当前读的幻读。

---

### 22. MySQL 慢查询如何优化？

**A：** 系统性排查流程：

```
1. 开启慢查询日志
SET GLOBAL slow_query_log = ON;
SET GLOBAL long_query_time = 1;  -- 超过 1 秒

2. EXPLAIN 分析执行计划
关键指标：
  type: system > const > eq_ref > ref > range > index > ALL（越左越好）
  Extra: Using filesort（文件排序）、Using temporary（临时表）→ 需要优化
  rows: 扫描行数（越少越好）

3. 常见优化手段
```

**优化手段汇总：**

| 问题 | 优化方案 |
|:----:|---------|
| **全表扫描** | 加索引（检查 WHERE 条件列）|
| **排序慢** | 索引覆盖 ORDER BY 字段 |
| **临时表** | 优化 GROUP BY / DISTINCT / 子查询 |
| **深度分页** | `limit 100000,10` → 改为子查询或游标分页 |
| **回表多** | 覆盖索引（减少回表次数）|
| **大表 JOIN** | 拆分查询或重构冗余字段 |

**深度分页优化：**
```sql
-- 低效：LIMIT + OFFSET（MySQL 需要扫描前面所有行）
SELECT * FROM user ORDER BY id LIMIT 100000, 10;

-- 高效：游标分页（记住上一页最后一个 ID）
SELECT * FROM user WHERE id > 100000 ORDER BY id LIMIT 10;
```

---

### 23. MySQL 分库分表怎么做？

**A：** 分库分表的核心目标：**突破单库单表瓶颈**。

**什么时候需要分库分表？**
- 单表数据量超过 **500 万-1000 万**行（其实这不是黄金法则，取决于索引质量和查询模式）
- 单库 QPS 达到瓶颈（2000-5000）
- 磁盘空间/IO 不足

**分库分表策略：**

| 策略 | 方法 | 适合场景 |
|:----:|------|---------|
| **垂直分库** | 按业务拆分到不同库 | 不同业务线 |
| **垂直分表** | 大表拆为常用字段 + 扩展字段 | 字段多、访问模式不同 |
| **水平分库** | 按 ID hash 分散到多个库 | 高并发写入 |
| **水平分表** | 按时间/ID 范围分表 | 数据量大、按时间查询 |

**常见分片键选择：**
- **用户 ID**（Hash 取模）→ 适合用户维度的查询
- **时间**（按月/日分表）→ 适合日志、订单历史
- **业务 ID**（订单号 Hash）→ 适合订单维度的查询

**分库分表带来的问题：**
1. **跨分片查询**：需要聚合结果，分页/排序变复杂
2. **全局 ID**：不能再依赖自增主键，可用 Snowflake / Leaf
3. **分布式事务**：跨库操作需要 TCC / Seata
4. **扩容困难**：取模分片后加机器需要数据迁移（一致性 Hash 可缓解）

**面试加分：**
> "分库分表是**最后的手段**。先尝试其他优化：索引优化、缓存、读写分离、归档历史数据。被迫分库分表时，要提前规划好分片键和扩容策略。"

---

## 第六部分：线上调优与问题处理

### 24. 生产环境常用的排查工具有哪些？

**A：**

| 工具 | 用途 | 关键命令 |
|:----:|------|---------|
| **jps** | 查看 Java 进程 | `jps -l -v` |
| **jstat** | JVM 统计监控 | `jstat -gcutil <PID> 1s` |
| **jmap** | 内存快照 | `jmap -dump:live,format=b,file=/tmp/heap.hprof <PID>` |
| **jstack** | 线程快照 | `jstack -l <PID>` |
| **jcmd** | 综合诊断 | `jcmd <PID> help` |
| **Arthas** | 在线诊断 | `trace/watch/thread/monitor` |
| **MAT** | 堆分析 | 大对象/GC Roots/引用链 |
| **JProfiler** | 性能分析 | CPU/内存/线程可视化 |

**Arthas 常用命令速查：**

```bash
# 启动
java -jar arthas-boot.jar

# 查看最耗 CPU 的 3 个线程
thread -n 3

# 监控方法执行耗时
trace com.example.MyService myMethod '#cost > 100'

# 查看被哪个类加载器加载的
sc -d com.example.MyService

# 查看方法出入参
watch com.example.MyService myMethod '{params, returnObj, throwExp}' -x 2

# 热更新代码（线上救急）
redefine /tmp/MyService.class
```

---

### 25. 线上 Full GC 频繁怎么排查？

**A：**

**现象：** 响应变慢、CPU 飙升（GC 线程占用）、STW 时间变长。

**排查步骤：**

```bash
# 1. 确认 GC 情况
jstat -gcutil <PID> 1s 5
# FGCT（Full GC 时间）持续增长 → Full GC 频繁

# 2. 查看堆内存分布
jmap -heap <PID>

# 3. 看老年代对象分布
jmap -histo <PID> | head -20

# 4. 生成堆 dump
jmap -dump:live,format=b,file=/tmp/heap.hprof <PID>

# 5. MAT 分析——看 GC Roots 到大对象的引用链
```

**常见原因：**
1. **内存泄漏**：对象无法被回收 → 找到泄漏的引用链
2. **大对象直接进入老年代**：`-XX:PretenureSizeThreshold` 或新生代不足
3. **晋升到老年代的对象太多**：`-Xmn` 过小或 Survivor 区不足
4. **System.gc() 被调用**：检查代码中是否有手动的 GC 调用
5. **元空间/直接内存不足**：触发 Full GC

---

### 26. 线上死锁如何定位和解决？

**A：** 死锁条件：**互斥、持有并等待、不可剥夺、循环等待**。

**定位方法：**

```bash
# jstack 直接检测
jstack -l <PID>
# 输出会直接显示：Found one Java-level deadlock
```

**jstack 输出示例：**
```
Found one Java-level deadlock:
=============================
"Thread-1":
  waiting to lock monitor 0x00007f <...> (a java.lang.Object),
  which is held by "Thread-0"
"Thread-0":
  waiting to lock monitor 0x00007f <...> (a java.lang.Object),
  which is held by "Thread-1"
```

**解决方案：**
1. **固定加锁顺序**：所有线程按照相同的顺序获取锁
2. **超时机制**：使用 `tryLock(timeout)` 代替 `synchronized`
3. **减少锁粒度**：拆大锁为小锁
4. **检测+恢复**：死锁检测工具自动中断一个线程

---

## 附录：高频数据速记

| 数据点 | 值 |
|-------|:--:|
| MySQL B+ 树高度 3 可存数据量 | ~2190 万条 |
| 单表建议不要超过 | 500-1000 万行 |
| MySQL 单库 QPS 上限 | ~2000-5000 |
| InnoDB 默认隔离级别 | REPEATABLE READ |
| InnoDB 页大小 | 16KB |
| HashMap 扩容因子 | 0.75 |
| ConcurrentHashMap 分段数（Java 7）| 16 |
| 线程池 CPU 密集型 | N+1 |
| 线程池 IO 密集型 | 2N |
| G1 MaxGCPauseMillis 默认 | 200ms |
| ZGC 停顿时间 | <10ms |
| Kafka 副本数建议 | ≥3 |
| Kafka ISR 最小副本数 | 2 |
| REDIS 单机 QPS | ~10 万 |
| 取模分片数据迁移困难 | 一致性 Hash 缓解 |

---

**面试回答框架建议：**

1. **讲直击本质**：不说"数据库慢查加索引"说"加索引的本质是减少扫描行数，把全表扫描变成树的几次 IO"。
2. **讲数据定量**：不说"性能提升很多"说"加了覆盖索引后查询从 2 秒降到 5 毫秒"。
3. **讲场景案例**：每个知识点都准备一个真实的线上案例，面试官最吃的就是这个。
4. **讲权衡取舍**：体现你对技术选型代价的理解，知道每个方案的 trade-off。
