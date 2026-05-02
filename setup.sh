#!/bin/bash
# 一键安装依赖

set -e

echo "==================================="
echo "涨停回调策略 - 安装脚本"
echo "==================================="

# 检查Python版本
python3 --version || { echo "请先安装Python 3"; exit 1; }

# 安装依赖
echo "安装Python依赖..."
pip install -r requirements.txt

# 创建配置文件
if [ ! -f config.py ]; then
    echo "创建配置文件..."
    cp config.py.example config.py
    echo "请编辑 config.py 填入你的Tushare Token"
fi

# 初始化数据库
echo "初始化数据库..."
python3 init_db.py 2>/dev/null || true

echo ""
echo "==================================="
echo "安装完成！"
echo "==================================="
echo ""
echo "下一步:"
echo "  1. 编辑 config.py 填入Tushare Token"
echo "  2. python3 fetch_data.py 拉取数据"
echo "  3. python3 backtest.py 运行回测"
echo "  4. python3 realtime_signals.py 查看实时信号"
