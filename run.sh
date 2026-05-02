#!/bin/bash
# 快速运行脚本

echo "==================================="
echo "涨停回调低吸策略"
echo "==================================="
echo ""
echo "请选择操作:"
echo "  1) 拉取数据 (fetch_data)"
echo "  2) 运行回测 (backtest)"
echo "  3) 实时信号 (realtime)"
echo "  4) Web界面 (app)"
echo "  5) 退出"
echo ""

read -p "请输入选项 [1-5]: " choice

case $choice in
    1)
        echo "正在拉取数据..."
        python3 fetch_data.py
        ;;
    2)
        echo "正在运行回测..."
        python3 backtest.py
        ;;
    3)
        echo "正在扫描实时信号..."
        python3 realtime_signals.py
        ;;
    4)
        echo "启动Web界面..."
        python3 app.py
        ;;
    5)
        echo "退出"
        exit 0
        ;;
    *)
        echo "无效选项"
        exit 1
        ;;
esac
