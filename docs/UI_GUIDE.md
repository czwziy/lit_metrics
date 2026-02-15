# lit_metrics Streamlit UI 使用指南

## 🚀 快速启动

### 1. 安装依赖

```bash
cd d:\Codes\lit_metrics

# 安装 streamlit 和其他依赖
pip install streamlit streamlit-aggrid streamlit-agraph

# 或安装完整依赖
pip install -e .
```

### 2. 启动应用

**方式 1: 使用 streamlit 命令**
```bash
streamlit run src/lit_metrics/ui/app.py
```

**方式 2: 使用 python 模块**
```bash
python -m streamlit run src/lit_metrics/ui/app.py
```

**方式 3: 使用启动脚本**
```bash
# Windows
lit.bat
```

应用将在浏览器中打开: http://localhost:8501

---

## 📱 界面功能

### Home 页面（首页）

**功能**:
1. 📁 打开项目文件夹
2. ✨ 新建项目
3. 📋 最近打开的项目 (MRU)

**使用流程**:
1. 输入项目文件夹路径（例如: `C:/Projects/my_research`）
2. 点击"打开项目"或"新建项目"
3. 或从"最近打开的项目"列表中选择

**项目结构自动创建**:
```
my_research/
├── lit_project.toml
├── data/
│   ├── raw/
│   ├── intermediate/
│   └── processed/
└── reports/
```

---

### 侧边栏导航

**动态显示**（根据项目当前阶段）:

```
📁 [项目名]
  ● 📥 导入      ← 当前阶段
  ○ 🔍 去重
  ○ 🤖 筛选
  ○ 📊 分析

📁 切换项目
🔄 重新加载
```

**工作流进度**:
- `●` 实心圆 = 当前阶段
- `○` 空心圆 = 未完成/后续阶段

---

### 📥 导入页面

**功能**:
1. 📂 上传文件（支持多文件）
2. 💾 保存到 `data/raw/`
3. 📋 查看已导入文件

**支持格式**:
- BibTeX (`.bib`)
- CSV (`.csv`)
- RIS (`.ris`)
- NBIB (`.nbib`)
- 纯文本 (`.txt`)

**操作流程**:
1. 点击"选择文献文件"
2. 选择一个或多个文件
3. 点击"保存文件"
4. 文件自动保存到 `data/raw/`
5. 点击"前往去重"进入下一阶段

---

### 🔍 去重页面（开发中）

**计划功能**:
- 显示待处理文件列表
- 配置去重参数
- 运行去重算法
- Venn 图展示合并情况
- 保存到 `data/intermediate/`

**当前状态**: ⚠️ 功能开发中，仅显示文件列表

---

### 🤖 筛选页面（开发中）

**计划功能**:
- AgGrid 交互式表格
- 输入筛选标准（Prompt）
- AI 批量筛选
- 手动调整筛选结果
- 保存到 `data/processed/`

**当前状态**: ⚠️ 功能开发中，仅显示中间数据

---

### 📊 分析页面（开发中）

**计划功能**:
- 📈 发文量趋势图
- 📰 来源期刊 Top 10
- ☁️ 关键词云
- 👥 作者合作网络
- 📑 共现网络图

**当前状态**: ⚠️ 功能开发中，仅显示最终数据

---

## 🎯 完整工作流示例

### 1. 创建项目并导入数据

```
Home 页面:
1. 输入: "./my_research"
2. 点击: "✨ 新建项目"
3. 系统自动创建目录结构

导入页面:
4. 上传: references.bib
5. 点击: "💾 保存文件"
6. 点击: "🔍 前往去重"
```

### 2. 去重处理

```
去重页面:
1. 选择去重策略
2. 配置参数（模糊阈值等）
3. 点击: "运行去重"
4. 查看 Venn 图
5. 点击: "🤖 前往筛选"
```

### 3. AI 筛选

```
筛选页面:
1. 输入研究主题
2. 配置筛选标准
3. 点击: "🤖 AI 筛选"
4. 查看筛选结果
5. 手动调整
6. 点击: "📊 前往分析"
```

### 4. 数据分析

```
分析页面:
1. 选择分析类型
2. 生成图表
3. 导出报告
```

---

## 🔧 配置说明

### LLM 配置

LLM API Keys 存储在 `~/.lit_metrics/config.toml`:

```toml
[llm.providers]
name = "智谱清言"
api_key = "your-key"
base_url = "https://open.bigmodel.cn/api/paas/v4"
model = "glm-4-flash"
```

在 UI 中可以通过"系统信息"查看配置状态。

---

## 📸 界面预览

### Home 页面
```
╔══════════════════════════════════════╗
║  🏠 欢迎使用 lit_metrics              ║
║                                       ║
║  📁 打开项目文件夹                    ║
║  [输入框: ./my_research]             ║
║  [📂 打开] [✨ 新建]                 ║
║                                       ║
║  📋 最近打开的项目                   ║
║  C:/Projects/research1    [打开]     ║
║  C:/Projects/research2    [打开]     ║
╚══════════════════════════════════════╝
```

### 项目主页
```
╔══════════════════════════════════════╗
║  📁 my_research                       ║
║                                       ║
║  当前阶段: import                      ║
║  原始文件: 3                          ║
║  总文件数: 3                          ║
║                                       ║
║  [🔍 前往去重]                        ║
╚══════════════════════════════════════╝
```

### 导入页面
```
╔══════════════════════════════════════╗
║  📥 导入文献数据                      ║
║                                       ║
║  📂 上传文件                          ║
║  [选择文件]                           ║
║                                       ║
║  已选择 2 个文件:                     ║
║    📄 references.bib                  ║
║    📄 papers.csv                      ║
║                                       ║
║  [💾 保存文件] [🔄 清空选择]          ║
╚══════════════════════════════════════╝
```

---

## 🐛 常见问题

### Q: 启动报错 "ModuleNotFoundError: streamlit"
**A**: 需要先安装 streamlit
```bash
pip install streamlit
```

### Q: 打开项目后没有显示功能
**A**: 检查项目文件夹是否包含 `lit_project.toml`

### Q: 上传文件后找不到
**A**: 文件保存在 `项目文件夹/data/raw/` 中

### Q: 如何切换项目？
**A**: 侧边栏点击"📁 切换项目"或返回 Home 页面

---

## 🎨 自定义主题

可以在 `app.py` 中修改主题:

```python
st.set_page_config(
    page_title="lit_metrics",
    layout="wide",  # 或 "centered"
    initial_sidebar_state="expanded"  # 或 "collapsed"
)
```

---

## 📊 性能优化建议

1. **大文件上传**: 使用 `streamlit.upload_file` 限制单个文件大小
2. **缓存**: 使用 `@st.cache_data` 缓存数据处理结果
3. **进度条**: 长时间操作使用 `st.progress()`

---

## 🔜 下一步功能

- [ ] 完整去重功能实现
- [ ] AI 筛选功能实现
- [ ] 可视化图表
- [ ] 导出报告
- [ ] 暗黑模式
- [ ] 多语言支持

---

**当前版本**: v0.1.0-alpha
**最后更新**: 2026-02-15
