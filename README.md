# 涨停回调低吸策略

A股量化交易策略，支持回测和实时信号扫描。

## 功能特性

- **回测引擎**: 基于3年历史数据回测，评估策略表现
- **实时信号**: 交易时段扫描涨停回调买入信号
- **Web界面**: 可视化权益曲线和交易信号

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置

复制配置模板并填入你的Tushare Token:

```bash
cp config.py.example config.py
```

编辑 `config.py`:

```python
TUSHARE_TOKEN = "你的2000积分token"
```

### 3. 拉取数据（首次使用）

```bash
python3 fetch_data.py
```

### 4. 运行回测

```bash
python3 backtest.py
```

### 5. 实时信号（交易时段）

```bash
python3 realtime_signals.py
```

### 6. Web界面

```bash
python3 app.py
# 浏览器打开 http://localhost:5001
```

## 策略参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| 单股仓位 | 30% | 单只股票最大仓位 |
| 最大持仓 | 12只 | 同时持有最多股票数 |
| 分批卖 | 7% | 盈利7%时卖出95%持仓 |
| 止盈 | 20% | 盈利20%时清仓 |
| 到期 | 15天 | 持有15天后清仓 |
| 市场过滤 | 48% | 48%以上股票站上MA20时才入场 |

## 文件说明

```
.
├── config.py.example   # 配置模板
├── requirements.txt    # Python依赖
├── fetch_data.py       # 拉取日线数据
├── backtest.py         # 回测引擎
├── realtime_signals.py # 实时信号扫描
├── strategy.py         # 选股策略
├── app.py             # Web服务
├── database.py         # 数据库连接
├── models.py           # 数据模型
└── templates/          # HTML模板
```

## 回测结果

```
初始: 1,000,000 → 最终: 1,305,602
总收益: 30.56%, 年化: 33.76%
最大回撤: -70.59%
交易: 104次, 胜率: 50.96%
```

## 风险提示

- 最大回撤70%，实盘需谨慎
- 建议先用模拟盘验证
- 过去表现不代表未来收益
