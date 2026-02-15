# 阶段一详细计划书：筑基 (The Foundation)

## 1. 目标概述
本阶段核心任务是构建 **lit_metrics 本地桌面应用**。
采用 **基于文件夹 (Folder-based)** 的项目管理模式，利用 Streamlit 构建图形界面，让用户在本地电脑上管理和分析文献数据。

## 2. 核心里程碑 (Milestones)

### M1: 架构重构 (Architecture Refactoring)
- [ ] **Python 包结构**: 建立 `src/lit_metrics`，包含 `core`, `ui`, `skills` 子模块。
- [ ] **配置管理**: 实现 `ConfigManager`。
    - 全局配置: `~/.lit_metrics/config.toml` (存 API Keys)。
    - 项目配置: 项目文件夹下的 `lit_project.toml` (存项目元数据)。
- [ ] **日志系统**: 统一日志输出到 UI 控制台和日志文件。

### M2: 客户端 UI 框架 (Client UI Framework)
- [ ] **Home 页**: 
    - 实现 "Open Project Folder" 功能。
    - 展示最近打开的项目列表 (MRU)。
- [ ] **侧边栏导航**: 根据当前打开的项目状态，动态展示可用功能 (Import -> Dedup -> Screen -> Analyze)。
- [ ] **状态管理**: 使用 `st.session_state` 跟踪当前加载的 `ProjectContext`。

### M3: 核心功能移植 (Feature Porting)

#### 3.1 数据导入 (Import)
- [ ] 支持拖拽上传 BibTeX/CSV 文件。
- [ ] 自动将文件归档至项目目录 `data/raw/`。

#### 3.2 智能去重 (Deduplication)
- [ ] **UI**: 显示待处理文件列表。
- [ ] **Logic**: 封装 `bib-deduplicator` 为 `DeduplicationService`。
- [ ] **Output**: 生成 `data/processed/deduped.bib`，并渲染 Venn 图展示合并情况。

#### 3.3 智能筛选 (Screening)
- [ ] **UI**: 使用 `AgGrid` 展示文献表格，支持勾选 Include/Exclude。
- [ ] **AI 批处理**: 
    - 用户输入 Prompt。
    - 点击 "Run AI Screening"。
    - 调用本地 LLM Key 进行流式处理，实时更新表格状态。

#### 3.4 基础分析 (Analytics)
- [ ] **UI**: 仪表盘展示。
- [ ] **Charts**: 
    - 发文量趋势 (Line Chart)。
    - 来源期刊 Top 10 (Bar Chart)。
    - 关键词云 (WordCloud)。

## 3. 技术实施细节

### 3.1 项目文件夹结构 (Standard Layout)
当用户选择一个文件夹作为项目时，应用将自动创建/维护以下结构：
```text
my_research_project/
├── lit_project.toml     # 项目配置文件
├── data/
│   ├── raw/             # 原始导入数据
│   ├── intermediate/    # 中间过程数据
│   └── processed/       # 最终清洗数据
└── reports/             # 导出的报告
```

### 3.2 关键类设计
- `ProjectManager`: 负责加载/验证项目文件夹。
- `WorkflowContext`: 单例模式，贯穿 UI 生命周期，持有当前数据状态。

## 4. 交付物清单
1.  包含完整 UI 的 Python 包源码。
2.  `lit.bat` / `lit.sh` 启动脚本。
3.  内置示例项目 (Demo Project)。

## 5. 预计周期
- **Week 1**: 脚手架搭建 (M1) 与 首页 UI (M2)。
- **Week 2**: 数据导入与去重功能移植 (M3.1, M3.2)。
- **Week 3**: 筛选功能移植 (M3.3)。
- **Week 4**: 分析功能移植与整体测试 (M3.4)。
