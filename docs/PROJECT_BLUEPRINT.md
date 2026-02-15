# lit_metrics 项目开发白皮书 (The Ultimate Blueprint)

## 1. 项目愿景 (Vision)
打造下一代 **AI-Native 的文献计量分析平台** (AICiteSpace)。
不仅是绘图工具，更是科研人员的**智能科研助理**。通过结合传统计量学算法与大语言模型 (LLM) 的语义理解能力，解决传统工具（如 CiteSpace, VOSviewer）“重图表、轻内容”的痛点，实现从“数据清洗”到“规律发现”的全流程智能化。

## 2. 产品形态 (Product Form)
采用 **"端云协同" (Hybrid Client-Server)** 架构，兼顾数据隐私、本地性能与云端算力。

*   **客户端 (lit-client)**: 
    *   **定位**: 开源、免费、本地运行的桌面应用。
    *   **核心价值**: 零门槛使用，数据不出本都，支持用户自带 API Key。
    *   **技术载体**: Python + Streamlit (打包为 .exe/.app)。
*   **服务端 (lit-server)**: 
    *   **定位**: 闭源、商业化、云端服务。
    *   **核心价值**: 提供高算力服务（海量数据聚类）、企业级 LLM 代理（解决并发限制）、云端存储与协作、高级语义分析功能。
    *   **技术载体**: FastAPI + PostgreSQL + Redis + Celery。

## 3. 功能矩阵 (Feature Matrix)

| 功能模块 | 功能点 | 本地版 (Free, Own Key) | 云端版 (Pro, Subscription) |
| :--- | :--- | :--- | :--- |
| **数据接入** | WoS/Scopus/PubMed 导入 | ✅ 支持 | ✅ 支持 |
| **智能去重** | 规则去重 (DOI/Title) | ✅ 支持 | ✅ 支持 |
| | **语义去重** (LLM 判断) | ⚠️ 慢 (依赖本地 Key 并发) | 🚀 **极速** (服务器高并发池) |
| **文献筛选** | 标题/摘要关键词筛选 | ✅ 支持 | ✅ 支持 |
| | **AI 智能筛选** (基于 Prompt) | ✅ 需消耗用户 Key | 🚀 **无需 Key** (消耗积分) |
| **计量分析** | 发文量/作者/机构统计 | ✅ 支持 | ✅ 支持 |
| | 共被引/合作网络图谱 | ✅ 基础版 (NetworkX) | 🌟 **交互增强版** (WebGL) |
| **深度语义** | **关键词语义合并** (近义词) | ❌ 不支持 (算力需求高) | ✅ **支持** (BERT/LLM Embedding) |
| | **全库聚类分析** (Topic Modeling) | ❌ 不支持 (内存瓶颈) | ✅ **支持** (云端集群计算) |
| **报告生成** | 自动生成综述草稿 | ✅ 基础模板 | 🌟 **深度定制模板** |
| **协作** | 历史记录云同步 | ❌ 本地存储 | ✅ 多端同步 |

## 4. 技术架构 (Technical Architecture)

### 4.1 总体架构图 (System Topology)
```mermaid
graph TD
    User[用户] --> Client[lit-client (Streamlit)]
    
    subgraph "Local Environment"
        Client --> LocalEngine[本地计算引擎 (Pandas/NetworkX)]
        Client --> LocalDB[本地存储 (JSON/Bib)]
    end
    
    subgraph "Cloud Backend (VIP Services)"
        Client -- "HTTPS / JSON Web Token" --> Gateway[API Gateway (FastAPI)]
        Gateway --> Auth[用户鉴权 & 计费]
        Gateway --> TaskQueue[任务队列 (Redis)]
        TaskQueue --> Worker[计算节点 (Celery)]
        Worker --> LLM_Pool[企业级 LLM 接口池]
        Worker --> Embed_Model[向量模型 (Semantic Merging)]
        Gateway --> CloudDB[(PostgreSQL)]
    end
```

### 4.2 关键技术栈
*   **前端交互**: **Streamlit** (快速迭代数据应用的最佳选择)。未来若需更强交互，可部分嵌入 React 组件。
*   **后端服务**: **FastAPI** (高性能 Python 异步框架)。
*   **任务调度**: **Celery + Redis**。用于处理耗时任务（如：对 5000 篇文献进行 Embedding 计算并聚类）。
*   **鉴权安全**: **OAuth2 + JWT**。
*   **支付系统**: Stripe (国际) / Alipay (国内) 集成。

## 5. 商业模式 (Business Model)
1.  **Freemium (免费增值)**:
    *   完全开源客户端，吸引大量基础用户（科研学生）。
    *   通过“算力瓶颈”和“配置门槛”转化付费用户。
2.  **订阅制 (Subscription)**:
    *   **Pro 会员**: 每月 $9.9 / ¥68。权益：云端筛选配额（如 5000 篇/月）、关键词智能合并、云同步。
    *   **Team 版**: 课题组共享额度、协作筛选。
3.  **按量付费 (Pay-as-you-go)**:
    *   针对超大规模分析任务（如 10万+ 文献），单独购买“算力包”。

## 6. 开发路线图 (Development Roadmap)

### 阶段一：筑基 (The Foundation) —— 2个月
*   **目标**: 发布功能完备的 `lit-client` 本地版。
*   **交付物**:
    *   Streamlit 本地应用 (Windows/Mac 一键运行包)。
    *   复刻并优化现有的 deduplicator, screening, analysis 功能。
    *   支持用户输入 OpenAI/DeepSeek Key 进行本地调用。

### 阶段二：云联 (Cloud Connection) —— 2个月
*   **目标**: 搭建后端服务，打通账号体系。
*   **交付物**:
    *   `lit-server` 上线用户注册/登录接口。
    *   客户端增加“登录”功能。
    *   实现“云端配置漫游”：在一台电脑配置好的 Prompt 和设置，登录即同步。

### 阶段三：智能化 (AI Intelligence) —— 3个月
*   **目标**: 上线杀手级 AI 功能。
*   **交付物**:
    *   **关键词语义合并服务**: 解决 VOSviewer 痛点，自动识别 "Artificial Intelligence" 和 "AI" 为同一词。
    *   **云端筛选加速**: 使用服务端高并发 Key 池，速度提升 10 倍。
    *   上线支付系统，开始商业化闭环。

## 7. 下一步行动 (Immediate Next Steps)
优先启动 **阶段一** 的开发。
1.  **重构代码库**: 按照 `src-layout` 重新组织代码。
2.  **搭建 UI 框架**: 创建 Streamlit 主程序和多页面导航。
3.  **移植核心功能**: 将 `bib-deduplicator` 移植到 UI 界面。
