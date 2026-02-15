# lit_metrics - 文献计量学研究工具集

## 简介
`lit_metrics` 是一个专业的文献计量学分析工具，提供从文献检索、去重、筛选到分析可视化的全流程支持。

**核心特性**:
- 📁 **文件夹模式项目管理**: 选择任意文件夹作为项目
- 🎯 **工作流驱动**: import → dedup → screen → analyze
- 🤖 **AI 辅助筛选**: 支持 LLM 智能筛选文献
- 📊 **可视化分析**: 多维度文献计量分析
- 💻 **桌面 UI**: 基于 Streamlit 的图形界面

## 新版本 v0.1.0-alpha (2026-02-15)

### ✅ 已完成功能 (75%)

**M1: 架构重构** (100%)
- ✅ 现代化 Python 包结构
- ✅ 全局配置管理 (`~/.lit_metrics/config.toml`)
- ✅ 项目管理（文件夹模式）
- ✅ LLM 集成（多提供商、缓存）
- ✅ 日志系统

**M2: 客户端 UI** (100%)
- ✅ Streamlit 应用框架
- ✅ Home 页面（打开/创建项目）
- ✅ 侧边栏动态导航
- ✅ 数据导入功能
- ✅ 工作流阶段管理

**M3: 核心功能** (25%)
- ✅ 数据导入页面
- 🚧 去重功能（UI 完成，业务逻辑待实现）
- 🚧 筛选功能（UI 完成，业务逻辑待实现）
- 🚧 分析功能（UI 完成，业务逻辑待实现）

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
├── src/lit_metrics/           # 源代码
│   ├── core/                  # 核心功能
│   │   ├── global_config.py   # 全局配置
│   │   ├── project.py         # 项目管理
│   │   └── llm/              # LLM 集成
│   └── ui/                    # Streamlit UI
│       └── app.py            # 主应用
├── skills/                    # 原有工具（保留）
│   ├── bib-deduplicator/
│   ├── bibliometric-analysis/
│   └── screen-bib/
├── tests/                     # 测试
├── docs/                      # 文档
├── pyproject.toml             # 打包配置
└── lit.bat                    # 启动脚本
```

## 项目结构（文件夹模式）

```
my_research/
├── lit_project.toml           # 项目配置
├── data/
│   ├── raw/                  # 原始数据
│   ├── intermediate/         # 去重后
│   └── processed/            # 筛选后
└── reports/                  # 分析报告
```

## 快速开始

### 安装

```bash
cd d:\Codes\lit_metrics

# 安装核心功能
pip install -e .

# 安装 UI 依赖
pip install streamlit streamlit-aggrid streamlit-agraph
```

### 启动应用

**方式 1: 命令行**
```bash
streamlit run src/lit_metrics/ui/app.py
```

**方式 2: 启动脚本**
- Windows: 双击 `start_ui.bat`
- Linux/Mac: 运行 `bash start_ui.sh`

访问: http://localhost:8501

### 创建项目（UI 方式）

1. 启动应用后，在首页点击 **"✨ 创建项目"** 标签

2. 填写项目信息：
   - **项目文件夹路径** (必填): 例如 `C:/Projects/my_research`
   - **项目描述** (可选): 例如 "护理工程领域的文献计量分析"
   - **研究主题** (可选): 例如 "护理工程"
   - **研究目标** (可选): 例如 "分析护理工程领域的文献发展趋势"

3. 点击 **"✨ 创建项目"** 按钮

4. 系统会自动：
   - 创建项目文件夹
   - 初始化目录结构 (`data/raw`, `data/intermediate`, `data/processed`, `reports`)
   - 创建 `lit_project.toml` 配置文件

5. 创建成功后，会显示庆祝动画并自动进入项目界面

### 打开现有项目

**方式 1: 通过路径**
- 在 **"📂 打开项目"** 标签中输入项目路径
- 点击 **"📂 打开项目"** 按钮

**方式 2: 从最近打开列表**
- 在 **"📋 最近项目"** 标签中选择项目
- 点击对应的 **"打开"** 按钮

**方式 3: 侧边栏切换**
- 如果已有项目打开，点击侧边栏的 **"📁 切换项目"** 按钮

### Python API

```python
from lit_metrics.core import Project

# 创建项目
project = Project.create(
    folder_path="./my_research",
    description="文献计量分析"
)

# 工作流管理
project.set_stage("dedup")

# 数据文件
files = project.list_files("raw")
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

## 文档

### 用户文档
- 🚀 [快速入门](docs/QUICKSTART.md) - 5 分钟上手指南
- 📖 [使用指南](docs/PROJECT_USAGE.md) - 详细使用说明
- 🎨 [UI 指南](docs/UI_GUIDE.md) - 界面功能说明
- 🔧 [故障排除](docs/TROUBLESHOOTING.md) - 常见问题解决

### 开发文档
- 📊 [测试报告](docs/TEST_REPORT.md) - 单元测试和覆盖率报告
- 📝 [完成报告](docs/COMPLETION_REPORT.md) - Phase 1 完成报告
- 📋 [实现总结](docs/IMPLEMENTATION_SUMMARY.md) - 完整实现总结
- 📐 [开发计划](docs/plans/PHASE1_FOUNDATION.md) - 详细的实现计划

## 开发计划

详见: [docs/plans/PHASE1_FOUNDATION.md](docs/plans/PHASE1_FOUNDATION.md)

## 许可证
本项目采用 [MIT License](LICENSE) 开源协议。
