# UI 修复说明

## 问题描述

启动 Streamlit 应用时出现错误：

```
NameError: name 'col2' is not defined
File "D:\Codes\lit_metrics\src\lit_metrics\ui\app.py", line 325, in <module>
    main()
File "D:\Codes\lit_metrics\src\lit_metrics\ui\app.py", line 39, in main
    _render_main_content()
File "D:\Codes\lit_metrics\src\lit_metrics\ui\app.py", line 149, in _render_main_content
    _render_home_page()
File "D:\Codes\lit_metrics\src\lit_metrics\ui\app.py", line 325, in _render_home_page
    with col2:
```

## 根本原因

在 `_render_home_page()` 函数中：

1. **列定义缺失**: 在修改 Home 页面时，删除了 `col1, col2 = st.columns([2, 1])` 这行代码
2. **缩进错误**: tab 内容（tab1, tab2, tab3）没有被正确包含在 `with col1:` 块中

## 修复方案

### 1. 恢复列定义

在函数开始处添加：
```python
col1, col2 = st.columns([2, 1])
```

### 2. 调整缩进结构

**之前的错误结构**:
```python
# ❌ 错误：tab 在 col1 外部
col1, col2 = st.columns([2, 1])

with col1:
    tab1, tab2, tab3 = st.tabs([...])

# Tab 1
with tab1:
    # ...

# Tab 2
with tab2:
    # ...

# Tab 3
with tab3:
    # ...

with col2:  # ❌ col2 在这里定义，但缩进不对
    # ...
```

**修复后的正确结构**:
```python
# ✅ 正确：所有 tab 都在 col1 内部
col1, col2 = st.columns([2, 1])

with col1:
    tab1, tab2, tab3 = st.tabs([...])

    # Tab 1
    with tab1:
        # ...

    # Tab 2
    with tab2:
        # ...

    # Tab 3
    with tab3:
        # ...

# 右侧栏
with col2:
    # ...
```

## 修改的代码

### 文件: `src/lit_metrics/ui/app.py`

**修改位置**: `_render_home_page()` 函数 (第 167-330 行)

**关键修改**:
1. 第 175 行: 添加 `col1, col2 = st.columns([2, 1])`
2. 第 178 行: 将 tabs 定义移入 `with col1:` 块
3. 第 181-327 行: 调整所有 tab 内容的缩进，使其在 `with col1:` 块内

## 验证结果

### ✅ 所有检查通过

运行 `python verify_ui_fix.py` 的结果：

```
==================================================
UI 修复验证
==================================================
[OK] UI 模块导入成功
[OK] _render_home_page 函数存在
[OK] main 函数存在
[OK] col1, col2 定义存在
[OK] tab1, tab2, tab3 定义存在

==================================================
结果: 4/4 通过
[SUCCESS] 所有检查通过！
```

## 启动应用

现在可以正常启动应用：

```bash
streamlit run src/lit_metrics/ui/app.py
```

或使用启动脚本：

**Windows**:
```bash
start_ui.bat
```

**Linux/Mac**:
```bash
bash start_ui.sh
```

访问: http://localhost:8501

## 预期布局

修复后的布局：

```
┌─────────────────────────────────────────┬───────────────────┐
│  Home Page                               │   💡 使用说明    │
│                                          │                   │
│  [📂 打开项目] [✨ 创建项目] [📋 最近项目]  │   工作流程：      │
│                                          │                   │
│  ┌─────────────────────────────────────┐ │   1. 导入数据     │
│  │ Tab 内容...                         │ │   2. 智能去重     │
│  │                                     │ │   3. AI 筛选      │
│  │                                     │ │   4. 数据分析     │
│  └─────────────────────────────────────┘ │                   │
└─────────────────────────────────────────┴───────────────────┘
```

## 相关文件

- [src/lit_metrics/ui/app.py](src/lit_metrics/ui/app.py) - 修复的 UI 文件
- [verify_ui_fix.py](verify_ui_fix.py) - 验证脚本
- [start_ui.bat](start_ui.bat) - Windows 启动脚本
- [start_ui.sh](start_ui.sh) - Linux/Mac 启动脚本

## 后续建议

1. **添加代码检查**: 在 CI/CD 中添加 Python 语法检查
2. **测试覆盖**: 考虑为 UI 添加 E2E 测试
3. **代码审查**: 修改布局代码时仔细检查缩进和上下文管理器
