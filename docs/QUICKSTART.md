# lit_metrics 快速入门指南

## 5 分钟快速上手

### 步骤 1: 安装 (2 分钟)

```bash
# 进入项目目录
cd d:\Codes\lit_metrics

# 安装所有依赖
pip install -e .
```

### 步骤 2: 启动应用 (1 分钟)

**Windows 用户:**
- 双击 `start_ui.bat`

**或者命令行:**
```bash
streamlit run src/lit_metrics/ui/app.py
```

浏览器会自动打开 http://localhost:8501

### 步骤 3: 创建第一个项目 (2 分钟)

1. **选择标签页**: 点击 **"✨ 创建项目"** 标签

2. **填写基本信息**:
   ```
   项目文件夹路径: C:/Users/你的用户名/Documents/test_project
   项目描述: 测试项目
   研究主题: 机器学习
   ```

3. **点击** "✨ 创建项目" **按钮**

4. 等待创建完成（会看到庆祝动画 🎉）

### 步骤 4: 导入数据

1. 在侧边栏点击 **"📥 导入数据"**

2. 上传 BibTeX 或 CSV 文件

3. 文件会自动保存到 `项目文件夹/data/raw/`

## 常用操作

### 打开现有项目

1. **方式 1**: 在 **"📂 打开项目"** 标签输入路径
2. **方式 2**: 在 **"📋 最近项目"** 标签选择
3. **方式 3**: 侧边栏显示最近使用的项目

### 切换项目

- 侧边栏 → 点击 **"📁 切换项目"**

### 查看项目信息

- 侧边栏顶部显示项目名称和工作流阶段

## 工作流程

```
📥 导入 (import)
    ↓
🔍 去重 (dedup)
    ↓
🤖 筛选 (screen)
    ↓
📊 分析 (analyze)
```

当前阶段会在侧边栏以绿色高亮显示。

## 示例项目结构

创建项目后，会自动生成以下结构：

```
test_project/
├── lit_project.toml          # 项目配置文件
├── data/
│   ├── raw/                  # 原始数据（导入后存放）
│   ├── intermediate/         # 中间数据（去重后）
│   └── processed/            # 最终数据（筛选后）
└── reports/                  # 分析报告
```

## Python API 使用

如果你更喜欢编程方式：

```python
from lit_metrics.core import Project

# 创建项目
project = Project.create(
    folder_path="./my_research",
    description="我的研究项目",
    topic="机器学习",
    objective="分析 ML 文献趋势"
)

# 查看信息
print(f"项目名称: {project.name}")
print(f"当前阶段: {project.get_stage()}")

# 工作流操作
project.set_stage("dedup")

# 数据文件操作
files = project.list_files("raw")
for file in files:
    print(f"  - {file.name}")
```

## 配置 LLM API (可选)

如果需要使用 AI 筛选功能：

1. 编辑全局配置: `C:\Users\你的用户名\.lit_metrics\config.toml`

2. 添加 LLM 提供商:

```toml
[[llm_providers]]
name = "智谱清言"
api_key = "你的API密钥"
base_url = "https://open.bigmodel.cn/api/paas/v4/"
model = "glm-4-flash"
```

## 常见问题

### Q: 创建项目时提示"父目录不存在"？
A: 需要先创建父目录。例如路径是 `C:/Projects/my_research`，需要先创建 `C:/Projects`。

### Q: 如何删除项目？
A: 直接删除项目文件夹即可。应用会自动从最近列表中移除。

### Q: 数据存储在哪里？
A: 所有数据都存储在项目文件夹中，不会上传到任何服务器。

### Q: 可以同时打开多个项目吗？
A: 不可以，但可以快速切换项目。侧边栏会显示最近使用的项目。

### Q: 如何备份数据？
A: 直接复制项目文件夹到其他位置即可。

## 下一步

- 📖 阅读 [使用指南](PROJECT_USAGE.md) 了解详细功能
- 🎨 查看 [UI 指南](UI_GUIDE.md) 学习界面操作
- 📊 查看 [测试报告](TEST_REPORT.md) 了解功能覆盖情况
- 🔧 遇到问题？查看 [故障排除](TROUBLESHOOTING.md)

## 技巧

### 快捷键
- `Ctrl + Enter`: 执行当前单元格（如果有代码编辑）
- `Ctrl + /`: 搜索

### 推荐的项目命名
- 使用英文名称避免路径问题
- 使用下划线或连字符：`my_project`, `my-project`
- 避免特殊字符和空格

### 路径格式
- ✅ 推荐: `C:/Projects/my_research` (正斜杠)
- ✅ 可用: `C:\\Projects\\my_research` (双反斜杠)
- ❌ 避免: `C:\Projects\my_research` (单反斜杠)
