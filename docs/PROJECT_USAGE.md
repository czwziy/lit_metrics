# lit_metrics 使用演示

## 已完成功能（按 PHASE1_FOUNDATION.md 原计划）

### ✅ M1: 架构重构

#### 1. Python 包结构
```
src/lit_metrics/
├── core/
│   ├── config.py           # 统一配置管理
│   ├── global_config.py    # 全局配置（新增）
│   ├── project.py          # 项目管理（文件夹模式）
│   ├── logging.py          # 日志系统
│   ├── exceptions.py       # 异常层次
│   └── llm/
│       ├── manager.py      # LLM 提供商管理
│       └── cache.py        # LLM 缓存
```

#### 2. 配置管理
- **全局配置**: `~/.lit_metrics/config.toml`
  - 存储 API Keys
  - 最近打开的项目列表 (MRU)
  - UI 偏好设置

- **项目配置**: `lit_project.toml`
  - 项目元数据
  - 研究主题和目标
  - 工作流阶段

#### 3. 日志系统
- 统一日志输出到控制台和文件
- 彩色输出（非 Windows）
- LoggerMixin 混入类

---

## 快速开始

### 安装

```bash
# 方式 1: 以开发模式安装（推荐）
cd d:\Codes\lit_metrics
pip install -e .

# 方式 2: 设置 PYTHONPATH
set PYTHONPATH=d:\Codes\lit_metrics\src;%PYTHONPATH%
```

### 基本使用

```python
from lit_metrics.core import Project, get_global_config

# ========== 1. 创建项目 ==========
project = Project.create(
    folder_path="./my_research",  # 任意文件夹作为项目
    description="护理工程文献计量分析",
    topic="护理工程",
    objective="分析护理工程领域的发展趋势"
)

print(f"项目已创建: {project.path}")
# 输出: C:\...\my_research

# ========== 2. 查看项目结构 ==========
print(f"配置文件: {project.config_file}")
# my_research/lit_project.toml

print(f"原始数据目录: {project.raw_dir}")
# my_research/data/raw

print(f"中间数据目录: {project.intermediate_dir}")
# my_research/data/intermediate

print(f"最终数据目录: {project.processed_dir}")
# my_research/data/processed

print(f"报告目录: {project.reports_dir}")
# my_research/reports

# ========== 3. 工作流阶段管理 ==========
print(f"当前阶段: {project.get_stage()}")
# 输出: import

# 更新阶段
project.set_stage("dedup")    # 去重
project.set_stage("screen")   # 筛选
project.set_stage("analyze")  # 分析

# ========== 4. 数据文件管理 ==========
# 检查是否有数据
has_raw = project.has_data("raw")
print(f"是否有原始数据: {has_raw}")

# 列出文件
files = project.list_files("raw")
for f in files:
    print(f"  - {f.name}")

# 获取数据文件路径
csv_path = project.get_data_file("raw", "references.csv")
print(f"数据文件: {csv_path}")

# ========== 5. 项目统计 ==========
stats = project.get_stats()
print(f"""
项目统计:
  名称: {stats['name']}
  阶段: {stats['stage']}
  描述: {stats['description']}
  文件数: {stats['files']}
""")

# ========== 6. 打开现有项目 ==========
project = Project.open_folder("./my_research")

# ========== 7. 最近打开的项目 (MRU) ==========
recent = Project.get_recent_projects(max_count=5)
print("最近打开的项目:")
for i, path in enumerate(recent, 1):
    print(f"  {i}. {path}")

# ========== 8. 全局配置管理 ==========
global_config = get_global_config()

# 添加 LLM 提供商
global_config.add_llm_provider(
    name="智谱清言",
    api_key="your-api-key",
    base_url="https://open.bigmodel.cn/api/paas/v4",
    model="glm-4-flash"
)

# 查看提供商
providers = global_config.llm_providers
print(f"LLM 提供商数量: {len(providers)}")
for p in providers:
    print(f"  - {p['name']}: {p['model']}")

# ========== 9. 删除项目 ==========
# 只从 MRU 列表移除（保留文件）
project.delete(delete_files=False)

# 删除文件和 MRU
project.delete(delete_files=True)
```

---

## 项目结构示例

创建项目后的文件结构：

```
my_research/
├── lit_project.toml          # 项目配置
├── data/
│   ├── raw/                  # 原始导入数据
│   ├── intermediate/         # 中间过程数据（去重后）
│   └── processed/            # 最终清洗数据（筛选后）
└── reports/                  # 导出的报告
    ├── figures/              # 图表
    └── analysis/             # 分析报告
```

---

## lit_project.toml 示例

```toml
[project]
name = "my_research"
description = "护理工程文献计量分析"
created = "2026-02-15T10:30:00"
version = "1.0.0"

[research]
topic = "护理工程"
objective = "分析护理工程领域的发展趋势"

[workflow]
stage = "import"              # import | dedup | screen | analyze
last_updated = "2026-02-15T10:30:00"
```

---

## 全局配置示例

```toml
# ~/.lit_metrics/config.toml

[llm]
providers = [
    { name = "智谱清言", model = "glm-4-flash", ... },
    { name = "通义千问", model = "qwen-turbo", ... },
]
enable_cache = true
cache_expire_days = 7

[ui]
recent_projects = [
    "C:/Projects/research1",
    "C:/Projects/research2",
]
theme = "light"
max_recent = 10
```

---

## 测试验证

### 快速验证

```bash
cd d:\Codes\lit_metrics

# 设置 PYTHONPATH 并运行测试
PYTHONPATH=src python -c "
from lit_metrics.core import Project
import tempfile
p = Project.create(tempfile.mkdtemp() + '/test')
print('Success! Project:', p.name, 'Stage:', p.get_stage())
"
```

### 完整测试

```bash
cd d:\Codes\lit_metrics

# 使用 pytest（需要先安装 pytest）
pip install pytest
pytest tests/test_project.py -v

# 或直接运行测试文件
python tests/test_project.py
```

---

## 与原计划的对应关系

| 原计划要求 | 实现状态 | 对应代码 |
|----------|---------|---------|
| 文件夹模式 | ✅ | `Project.open_folder()` |
| lit_project.toml | ✅ | `Project.config_file` |
| data/raw/ | ✅ | `project.raw_dir` |
| data/intermediate/ | ✅ | `project.intermediate_dir` |
| data/processed/ | ✅ | `project.processed_dir` |
| reports/ | ✅ | `project.reports_dir` |
| 全局配置 (~/.lit_metrics/) | ✅ | `GlobalConfig` |
| API Keys 集中管理 | ✅ | `global_config.llm_providers` |
| MRU (最近项目) | ✅ | `Project.get_recent_projects()` |
| 工作流阶段 | ✅ | `project.set_stage()` |

---

## 下一步

待实现功能：

1. **M2: 客户端 UI 框架**
   - [ ] Home 页："Open Project Folder"
   - [ ] 侧边栏动态导航
   - [ ] Session state 管理

2. **M3: 核心功能移植**
   - [ ] 数据导入（Import）
   - [ ] 智能去重（Deduplication）
   - [ ] AI 筛选（Screening）
   - [ ] 基础分析（Analytics）

---

## 故障排除

### ModuleNotFoundError

```bash
# 解决方案 1: 安装包
pip install -e .

# 解决方案 2: 设置 PYTHONPATH
export PYTHONPATH=/path/to/lit_metrics/src:$PYTHONPATH
```

### 配置文件未找到

- 确保运行时有创建目录的权限
- 检查 `~/.lit_metrics/` 是否存在
- 查看 `skills/config.json` 是否被正确导入

### 中文路径问题

- Windows 系统默认使用 GBK 编码
- 建议使用英文路径名避免编码问题
