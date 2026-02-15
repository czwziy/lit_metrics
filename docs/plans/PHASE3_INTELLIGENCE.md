# 阶段三详细计划书：智能化 (AI Intelligence)

## 1. 目标概述
本阶段将构建项目的核心竞争壁垒：**杀手级 AI 功能**与**商业化闭环**。
通过引入异步任务队列和高性能向量数据库，解决本地电脑无法处理的“海量数据语义分析”问题，并正式上线支付系统。

## 2. 核心里程碑 (Milestones)

### M1: 高级 AI 服务 (Advanced AI Services)
- [ ] **关键词语义合并 (Semantic Merging)**:
    - 原理：使用 BERT/Embedding 模型计算关键词向量相似度，自动合并近义词（如 "COVID-19" & "SARS-CoV-2"）。
    - 架构：Celery 异步任务 + Redis 消息队列。
- [ ] **全库聚类分析 (Corpus Clustering)**:
    - 支持对 1万+ 篇文献的摘要进行各类主题建模 (LDA/BERTopic)。

### M2: 高并发 LLM 代理池 (High-Concurrency LLM Pool)
- [ ] 构建企业级 Key 轮询系统，突破单 Key 的 RPM 限制。
- [ ] 实现流式响应转发 (Server-Sent Events)，提升客户端体验。
- [ ] 计费系统：精确记录每个用户的 Token 消耗量。

### M3: 商业化系统 (Monetization System)
- [ ] **支付集成**: 对接 Stripe (国际) 或 Alipay (国内) 接口。
- [ ] **订阅管理**: 自动处理 VIP 开通、续费、过期逻辑。
- [ ] **配额控制**: 针对 Free/Pro/Team 不同等级用户实施 API 调用限流。

## 3. 技术实施细节
- **异步计算**: Celery + Redis (Broker & Backend).
- **向量检索**: FAISS 或 ChromaDB (用于语义去重/合并)。
- **模型服务**: 使用 HuggingFace Transformers 部署轻量级 Embedding 模型，或调用 OpenAI Embedding API。
- **支付**: Webhook 回调处理。

## 4. 交付物清单
1.  支持语义合并与全库聚类的 `lit-server` 高级版。
2.  完整的会员订阅与支付流程。
3.  高性能、低延迟的云端筛选体验。

## 5. 预计周期
- **总时长**: 6-8 周
- **第 1-3 周**: 异步任务系统与 AI 算法服务开发。
- **第 4-5 周**: 支付系统接入与联调。
- **第 6-8 周**: 系统压力测试、性能优化与正式上线。
