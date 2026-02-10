# lit_metrics - 文献计量学研究工具集

## 简介
`lit_metrics` 是一个用于文献计量学研究的综合工具集，旨在通过一系列自动化工具（Skills）简化从文献检索、去重、筛选到分析可视化的全流程。本项目基于 Claude Code Skills 标准开发，支持使用 AI Agent 协同完成工作。同时采用“项目为中心 (Project-Centric)”的架构，确保每个研究项目的独立性和可移植性。

## 核心功能 (Available Skills)

本项目目前包含以下核心技能模块：

1.  **bib-deduplicator** (`skills/bib-deduplicator/`)
    -   功能：合并、清洗和去重多个数据库（如 Web of Science, Scopus, PubMed）导出的文献数据。
    -   特点：支持多种去重策略，确保数据的准确性。

2.  **bibliometric-analysis** (`skills/bibliometric-analysis/`)
    -   功能：提供多维度的文献计量分析与可视化。
    -   产出：包括发文量趋势、作者合作网络、关键词共现等图表及分析报告。

3.  **screen-bib** (`skills/screen-bib/`)
    -   功能：基于大语言模型（LLM）的文献智能筛选工具。
    -   应用：辅助用户快速筛选海量文献，提高综述写作效率。

## 目录结构

```text
lit_metrics/
├── projects/                  # [用户产生] 存放具体的研究项目
│   └── [Project_Name]/        # 每个项目独立文件夹
│       ├── research_context.yaml
│       ├── data/              # 项目数据资产 (raw, deduped, screened)
│       └── outputs/           # 项目产出 (reports, figures)
├── skills/                    # [核心逻辑] 工具集代码库
│   ├── bib-deduplicator/
│   ├── bibliometric-analysis/
│   ├── screen-bib/
│   ├── tools/                 # 通用工具库 (LLM Manager, Logger等)
│   ├── config.json            # 全局配置文件
│   ├── generate_skill_index.py # 技能索引生成脚本
│   └── SKILLS.md              # 详细技能说明文档
└── README.md                  # 项目说明文档
```

## 快速开始 (Quick Start)

### 1. 环境配置

本项目依赖 Python 3.x 环境。建议使用虚拟环境：

```powershell
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境 (Windows)
.\venv\Scripts\activate

# 安装依赖
# 如果 skills 目录下有 requirements.txt
pip install -r skills/requirements.txt
# 或者根据具体模块安装依赖
```

### 2. 配置 API Key

在使用 LLM 相关功能（如 `screen-bib`）之前，需要配置 API Key。
请编辑 `skills/config.json` 文件：

```json
{
    "llm_providers": [
        {
            "name": "智谱清言",
            "api_key": "your_api_key",
            "model": "glm-4.7-flash"
        },
        ...
    ]
}
```

### 3. 工作流示例

#### 步骤 1: 项目初始化
按照项目规范创建研究目录：
```powershell
mkdir projects/my_study
```

#### 步骤 2: 数据处理
将原始检索数据存入 `projects/my_study/data/raw/`，然后运行去重工具：
```powershell
# 运行去重工具 (示例)
python skills/bib-deduplicator/main.py --input projects/my_study/data/raw --output projects/my_study/data/deduped
```

#### 步骤 3: 智能筛选
使用 LLM 对去重后的数据进行筛选：
```powershell
# 运行筛选工具 (示例)
python skills/screen-bib/main.py --input projects/my_study/data/deduped/refs.bib
```

#### 步骤 4: 计量分析
生成计量学分析报告：
```powershell
# 运行分析工具 (示例)
python skills/bibliometric-analysis/main.py --data projects/my_study/data/deduped/refs.bib
```

## 更多文档
详细的技能使用说明和科研工作流 SOP 请参考 [skills/SKILLS.md](skills/SKILLS.md)。
所有的使用参考，均可以深入浏览各个工具目录下的 `SKILL.md` 说明文档。

## 许可证
本项目采用 [MIT License](LICENSE) 开源协议。
