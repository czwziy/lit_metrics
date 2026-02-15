@echo off
echo ====================================
echo lit_metrics - 文献计量分析工具
echo ====================================
echo.
echo 正在启动 UI...
echo.

REM 检查 Streamlit 是否安装
python -c "import streamlit" 2>nul
if errorlevel 1 (
    echo [错误] Streamlit 未安装
    echo.
    echo 请先运行: pip install -e .
    pause
    exit /b 1
)

streamlit run src/lit_metrics/ui/app.py

if errorlevel 1 (
    echo.
    echo [错误] 启动失败
    echo.
    echo 请查看:
    echo   - 故障排除指南: docs/TROUBLESHOOTING.md
    echo   - 最近修复: docs/FIXES.md
)

pause
