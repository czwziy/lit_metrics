# 科研技能与工作流概览 (Sci-Skills Index)

## 1. 科研工作流 SOP

本文档定义了使用 `sci-skills` 进行科研工作的标准流程。

## 核心理念：项目为中心 (Project-Centric)

我们采用 **“完全自包含 (Self-Contained)”** 的项目架构。
每个研究项目都是一个独立的宇宙，拥有自己的数据、上下文和产出。

**核心原则**：
1.  **数据私有化**: 数据属于项目，不属于全局。
2.  **内部共享**: 项目内的 `data/` 目录是该项目的公共资产，供项目内的不同分支（综述、计量、基金）共享。
3.  **可移植性**: 整个项目文件夹打包即可带走，不依赖外部 `refs` 文件夹。

---

## 📂 标准项目结构

所有项目应遵循以下目录结构：

```text
projects/
└── [Project_Name]/                # 项目根目录
    ├── research_context.yaml      # [大脑] 项目上下文与配置
    ├── search_query.md            # [策略] 检索策略与记录
    │
    ├── data/                      # [资产] 项目内部共享数据
    │   ├── raw/                   # 原始数据 (如 PubMed 检索结果 CSV/JSON)
    │   ├── deduped/               # 清洗/去重后的标准数据集 (所有分支的起点)
    │   ├── screened/              # 筛选纳入的最终文献集
    │   ...
    └── outputs/                   # [产出] 根据目标分流
        ├── bibliometrics/         # 分支: 文献计量分析
        │   ├── figures/           # 图片
        │   └── report.md          # 分析报告
        ├── review/                # 分支: 综述写作
        │   ├── outline.md
        │   └── manuscript.md
        ├── proposal/              # 分支: 基金/开题
        │   └── proposal.md
        ...
```

---

## 🚀 工作流阶段

### 1. 初始化 (Initialization)
创建项目目录并初始化上下文。
```bash
mkdir projects/my_study
python .../manage.py init --name "My Study"
```

### 2. 数据构建 (Data Building)
这是项目的“地基”。
*   **检索**: 使用 `fetch-*` 工具。**关键**: 必须将结果保存或移动到 `data/raw/`。
*   **注册**: 使用 `manage.py commit` 将数据注册为 `data.raw`。
*   **去重**: 产出 `data/deduped/refs.bib`，注册为 `data.deduped`。

### 3. 价值实现 (Value Realization)
基于 `data/deduped` 或 `data/screened` 进行多维产出。

*   **路径 A (计量)**: 读取 `data.deduped` -> `summarize-literature` -> `outputs/bibliometrics/`
*   **路径 B (综述)**: 读取 `data.screened` -> `outline-generator` -> `outputs/review/`

---

## 2. 技能使用协议 (Usage Protocol)

为了确保研究过程的可追溯性和透明度，在使用本目录下任何 Skill 时，**必须** 遵循以下流程：

1. **自动生成报告**：每执行完一个 Skill 任务后，必须在当前项目的 `reports/` 目录下生成一个简明报告文件，命名规则为 `[skill-name]_report.md`（采用覆盖模式，保留最后一次执行记录）。
2. **报告内容要求**：报告应包含：**执行时间**、**输入数据路径/参数**、**核心操作描述**、**产出结果摘要** 以及 **下一步建议**。
3. **自动注册报告**：生成报告后，必须立即调用 `context-manager` 的 `commit` 命令将该报告登记到 `research_context.yaml` 中，键名建议为 `reports.[skill-name]`。
4. **产物注册**：Skill 产生的其他核心资产（如数据文件、图表）也必须通过 `context-manager` 进行 commit 登记。

---

## 3. 可用技能列表 (Available Skills)

### bib-deduplicator

> 合并、清洗和去重多个数据库的文献导出文件
version: 1.0.0
tags: [bibtex, deduplication, cleanup]

[查看技能详情与使用说明](./bib-deduplicator/SKILL.md)

---

### bibliometric-analysis

> 文献计量学多维度分析与可视化工具

[查看技能详情与使用说明](./bibliometric-analysis/SKILL.md)

---

### screen-bib

> 新一代纯LLM文献筛选工具

[查看技能详情与使用说明](./screen-bib/SKILL.md)

---

