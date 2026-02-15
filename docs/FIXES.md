# UI Bug 修复说明

## 修复日期
2026-02-15

## 问题描述

启动 Streamlit 应用时出现以下错误：

### 错误 1: 不支持的参数
```
TypeError: TextWidgetsMixin.text_input() got an unexpected keyword argument 'required'
```

**原因**: Streamlit 的 `st.text_input()` 不支持 `required` 参数。

**位置**: `src/lit_metrics/ui/app.py:220`

**修复**:
```python
# 之前
new_project_path = st.text_input(
    "项目文件夹路径 *",
    required=True  # ❌ 不支持
)

# 之后
new_project_path = st.text_input(
    "项目文件夹路径 *",
    # ✅ 使用表单提交后的验证代替
)
```

### 错误 2: Session State 修改冲突
```
StreamlitAPIException: st.session_state.open_project_path cannot be modified
after the widget with key open_project_path is instantiated.
```

**原因**: 在 widget 实例化后尝试修改同名 session_state 变量。

**位置**: `src/lit_metrics/ui/app.py:210`

**修复**:
```python
# 之前
project_path = st.text_input(
    "...",
    key="open_project_path"  # ❌ 冲突
)

# 按钮中
st.session_state.open_project_path = example_path  # ❌ 不能修改

# 之后
# 初始化
if "open_path_input" not in st.session_state:
    st.session_state.open_path_input = ""

# Widget 使用不同的 key
project_path = st.text_input(
    "...",
    value=st.session_state.open_path_input,
    key="open_path_input_widget"  # ✅ 不同的 key
)

# 按钮中修改自定义变量
st.session_state.open_path_input = example_path  # ✅ 可以修改
```

### 错误 3: 表单提交逻辑

**问题**: 表单提交逻辑在表单外部，导致每次渲染都会执行。

**修复**:
```python
# 之前
st.form_submit_button("✨ 创建项目", type="primary")

if new_project_path and new_project_path.strip():
    # 这段代码在表单外部，每次渲染都执行

# 之后
submitted = st.form_submit_button("✨ 创建项目", type="primary")

if submitted:  # ✅ 只在提交时执行
    if new_project_path and new_project_path.strip():
        # 创建项目逻辑
```

## 测试

### 验证步骤

1. **启动应用**
```bash
streamlit run src/lit_metrics/ui/app.py
```

2. **测试创建项目**
- 点击 "✨ 创建项目" 标签
- 填写项目路径（例如：`C:/Users/你的用户名/Documents/test_project`）
- 点击 "✨ 创建项目" 按钮
- 验证项目创建成功

3. **测试打开项目**
- 点击 "📂 打开项目" 标签
- 输入项目路径
- 点击 "📂 打开项目" 按钮
- 验证项目打开成功

4. **测试示例路径按钮**
- 点击 "使用示例路径" 按钮
- 验证路径自动填充

### 预期结果

- ✅ 应用正常启动，无错误
- ✅ 可以创建新项目
- ✅ 可以打开现有项目
- ✅ 路径自动填充功能正常
- ✅ 表单验证正常工作

## 相关文件

- `src/lit_metrics/ui/app.py` - 主要修复文件
- `docs/TROUBLESHOOTING.md` - 故障排除指南

## 注意事项

1. **Streamlit API 版本**
   - 确保使用 Streamlit 1.28.0 或更高版本
   - 不同版本的 API 可能有差异

2. **Session State 使用**
   - 不要在 widget 实例化后修改同名 session_state
   - 使用不同的 key 前缀避免冲突

3. **表单验证**
   - Streamlit 不支持 HTML5 风格的 `required` 属性
   - 需要在表单提交后手动验证

## 后续改进建议

1. **添加输入验证**
   - 路径格式验证
   - 字符长度限制
   - 特殊字符检查

2. **改进用户体验**
   - 添加文件夹选择器（如果 Streamlit 支持）
   - 显示路径实时验证结果
   - 添加更多示例路径

3. **错误处理**
   - 更详细的错误消息
   - 一键解决方案
   - 错误日志记录
