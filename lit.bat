@echo off
REM lit_metrics 启动脚本 (Windows)
REM 使用方法: 双击此文件或在命令行运行 lit.bat

echo ========================================
echo  lit_metrics - 文献计量分析工具
echo ========================================
echo.

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到 Python，请先安装 Python 3.10+
    pause
    exit /b 1
)

REM 检查是否安装
python -c "import lit_metrics" >nul 2>&1
if errorlevel 1 (
    echo lit_metrics 未安装，正在安装...
    echo.
    pip install -e .
    echo.
    if errorlevel 1 (
        echo 安装失败！
        pause
        exit /b 1
    )
    echo 安装成功！
    echo.
)

REM 启动 Streamlit 应用
echo 正在启动 lit_metrics...
echo.

REM 检查是否有 UI 模块
python -c "from lit_metrics.ui import app" >nul 2>&1
if errorlevel 1 (
    echo UI 模块尚未实现，当前仅支持核心功能
    echo.
    echo 快速测试:
    echo   from lit_metrics.core import Project
    echo   p = Project.create('./test_project')
    echo.
    python
) else (
    streamlit run src/lit_metrics/ui/app.py
)

pause
