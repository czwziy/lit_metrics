#!/bin/bash

echo "===================================="
echo "lit_metrics - 文献计量分析工具"
echo "===================================="
echo ""
echo "正在启动 UI..."
echo ""

# 检查 Streamlit 是否安装
if ! python -c "import streamlit" 2>/dev/null; then
    echo "[错误] Streamlit 未安装"
    echo ""
    echo "请先运行: pip install -e ."
    exit 1
fi

streamlit run src/lit_metrics/ui/app.py

if [ $? -ne 0 ]; then
    echo ""
    echo "[错误] 启动失败"
    echo ""
    echo "请查看:"
    echo "  - 故障排除指南: docs/TROUBLESHOOTING.md"
    echo "  - 最近修复: docs/FIXES.md"
fi

