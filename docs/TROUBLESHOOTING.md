# lit_metrics 故障排除指南

## 常见问题

### 1. 无法创建项目

#### 症状
- 点击"创建项目"按钮后没有反应
- 显示错误消息
- 项目文件夹未创建

#### 可能原因和解决方案

**原因 1: 路径不存在**
- **症状**: 错误消息 "父目录不存在"
- **解决**: 确保父目录存在，例如：
  ```bash
  # 如果路径是 C:/Projects/my_research
  # 需要先创建 C:/Projects 目录
  mkdir C:/Projects
  ```

**原因 2: 权限不足**
- **症状**: 错误消息 "没有权限创建文件夹"
- **解决**:
  - 以管理员身份运行应用
  - 或选择其他有写入权限的位置，例如：
    - `C:/Users/你的用户名/Documents/my_research`
    - `D:/my_research`

**原因 3: 路径格式错误**
- **症状**: 文件夹已创建但没有配置文件
- **解决**: 使用正斜杠或双反斜杠：
  - ✅ 正确: `C:/Projects/my_research`
  - ✅ 正确: `C:\\Projects\\my_research`
  - ❌ 错误: `C:\Projects\my_research` (单反斜杠)

**原因 4: 文件夹已存在**
- **症状**: 警告 "项目已存在" 或 "文件夹已存在"
- **解决**:
  - 如果已有项目，切换到 "打开项目" 标签
  - 或使用不同的文件夹名称

#### 测试项目创建

可以使用以下 Python 代码测试：

```python
from lit_metrics.core import Project
from pathlib import Path

# 使用临时目录测试
import tempfile
with tempfile.TemporaryDirectory() as temp_dir:
    project_path = Path(temp_dir) / "test_project"
    project = Project.create(str(project_path))
    print(f"项目创建成功: {project.name}")
    print(f"路径: {project.path}")
    print(f"配置文件: {project.config_file}")
```

### 2. 应用无法启动

#### 症状
- 运行 `streamlit run` 后报错
- 浏览器无法连接到 localhost:8501

#### 解决方案

**检查安装**
```bash
# 检查 Streamlit 是否安装
python -m pip show streamlit

# 如果未安装，重新安装
pip install streamlit
```

**检查端口占用**
```bash
# Windows
netstat -ano | findstr :8501

# 如果端口被占用，可以使用其他端口
streamlit run src/lit_metrics/ui/app.py --server.port 8502
```

**检查防火墙**
- 确保 Python 和 Streamlit 被防火墙允许
- 或临时关闭防火墙测试

### 3. 配置文件错误

#### 症状
- "加载项目失败"
- "配置文件格式错误"

#### 解决方案

**检查全局配置**
```bash
# 查看全局配置位置
C:\Users\你的用户名\.lit_metrics\config.toml
```

**重置全局配置**
```bash
# 删除配置文件
rm C:\Users\你的用户名\.lit_metrics\config.toml

# 应用会自动创建新的配置文件
```

**手动编辑配置文件**
```toml
[llm_providers]
# 添加 LLM 提供商配置

[ui]
recent_projects = []
```

### 4. Unicode 编码错误

#### 症状
- 终端输出乱码
- UnicodeEncodeError

#### 解决方案

**Windows 系统**
```bash
# 设置控制台编码为 UTF-8
chcp 65001

# 或在 PowerShell 中
$env:PYTHONIOENCODING="utf-8"
```

**Python 代码中**
```python
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
```

### 5. 依赖项缺失

#### 症状
- ModuleNotFoundError
- ImportError

#### 解决方案

**重新安装所有依赖**
```bash
pip install -e .
```

**检查特定依赖**
```bash
# 检查关键依赖
python -c "import streamlit; print('streamlit OK')"
python -c "import bibtexparser; print('bibtexparser OK')"
python -c "import pandas; print('pandas OK')"
python -c "import toml; print('toml OK')"
```

### 6. 性能问题

#### 症状
- 应用响应缓慢
- 浏览器卡死

#### 解决方案

**减少数据量**
- 一次导入的文献数量不要超过 1000 条
- 使用分批处理

**清理缓存**
```bash
# 清理 Streamlit 缓存
streamlit cache clear
```

**增加内存**
- 如果处理大量文献，建议至少 8GB RAM

### 7. 测试失败

#### 症状
- pytest 运行失败
- 覆盖率低

#### 解决方案

**重新安装测试依赖**
```bash
pip install pytest pytest-cov pytest-mock
```

**运行单个测试**
```bash
pytest tests/test_project.py -v
```

**查看详细错误**
```bash
pytest tests/ -vv --tb=long
```

## 获取帮助

如果以上方案无法解决问题：

1. **查看日志**
   - 应用日志: 控制台输出
   - 项目日志: `项目文件夹/logs/`

2. **收集信息**
   - 操作系统版本
   - Python 版本 (`python --version`)
   - 错误消息完整内容
   - 重现步骤

3. **提交 Issue**
   - GitHub Issues: [项目地址]

## 预防性维护

### 定期备份

```bash
# 备份项目
xcopy "C:\Projects\my_research" "D:\Backup\my_research" /E /I

# 备份全局配置
copy C:\Users\你的用户名\.lit_metrics\config.toml D:\Backup\
```

### 清理临时文件

```bash
# 清理 Python 缓存
find . -type d -name __pycache__ -exec rm -rf {} +
find . -type f -name "*.pyc" -delete
```

### 更新依赖

```bash
# 定期更新
pip install --upgrade streamlit pandas bibtexparser
```
