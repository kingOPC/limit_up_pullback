#!/usr/bin/env python3
"""
实时信号监控 - 快速版
思路：先找今日涨停股，再筛选回调股，大幅减少API调用
"""
import tushare as ts
from datetime import datetime
import pandas as pd
from config import TUSHARE_TOKEN

ts.set_token(TUSHARE_TOKEN)
pro = ts.pro_api()

# 策略参数
MIN_AMOUNT = 3000  # 万元
DAYS_AFTER_LIMIT = (2, 15)  # 涨停后2-15天
PULLBACK_RANGE = (-0.10, -0.03)  # 回调幅度3%-10%

def get_limit_up_pct(ts_code):
    if ts_code.startswith('688'):
        return 0.20
    elif ts_code.startswith('301'):
        return 0.20
    return 0.10

def scan_realtime_signals():
    """扫描实时信号"""
    today = datetime.now().strftime('%Y%m%d')
    now = datetime.now()

    print(f"\n{'='*60}")
    print(f"实时信号扫描 {now.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")

    # 1. 获取今日全部日线数据
    print("1. 获取今日行情数据...")
    try:
        df = pro.daily(trade_date=today)
        if df is None or df.empty:
            print("今日无数据（可能非交易日）")
            return []
        print(f"   今日共有 {len(df)} 只股票有数据")
    except Exception as e:
        print(f"获取数据失败: {e}")
        return []

    # 2. 找出今日涨停股
    print("2. 筛选涨停股...")
    stocks = []
    for _, row in df.iterrows():
        code = row['ts_code']
        if code.startswith('688') or code.startswith('301'):
            limit_pct = 0.20
        else:
            limit_pct = 0.10

        pre_close = row['pre_close']
        limit_price = round(pre_close * (1 + limit_pct), 2)

        if row['close'] >= limit_price:
            stocks.append({
                'code': code,
                'close': row['close'],
                'high': row['high'],
                'pct_chg': row['pct_chg'],
                'amount': row['amount'],
                'pre_close': pre_close,
                'limit_price': limit_price
            })

    print(f"   今日涨停: {len(stocks)} 只")

    if not stocks:
        print("   无涨停股")
        return []

    # 3. 对涨停股检查是否满足回调入场条件
    print("3. 检查涨停股回调信号...")
    signals = []

    for s in stocks:
        code = s['code']

        # 获取近期历史数据（用于计算均线）
        try:
            end_date = today
            start_date = (pd.to_datetime(today) - pd.Timedelta(days=60)).strftime('%Y%m%d')
            hist = pro.daily(ts_code=code, start_date=start_date, end_date=end_date)

            if hist is None or len(hist) < 25:
                continue

            hist = hist.sort_values('trade_date').reset_index(drop=True)
            closes = hist['close'].values

            ma5 = closes[-5:].mean() if len(closes) >= 5 else None
            ma10 = closes[-10:].mean() if len(closes) >= 10 else None
            ma20 = closes[-20:].mean() if len(closes) >= 20 else None

            if ma5 is None or ma10 is None or ma20 is None:
                continue

            today_price = s['close']

            # 检查MA5附近
            if abs(today_price - ma5) / ma5 > 0.03:
                continue

            # 检查是否在MA5上方且MA5在MA20上方
            if today_price < ma5 or ma5 < ma20 * 0.97:
                continue

            # 检查成交量
            if s['amount'] < MIN_AMOUNT * 10000:
                continue

            # 4. 查找上次涨停日
            limit_pct = get_limit_up_pct(code)
            hist['limit_price'] = round(hist['pre_close'] * (1 + limit_pct), 2)
            hist['is_limit_up'] = hist['close'] >= hist['limit_price']

            # 排除今日涨停，找出上次涨停日
            hist_before_today = hist[hist['trade_date'] < today]
            limit_up_days = hist_before_today[hist_before_today['is_limit_up'] == True]

            if limit_up_days.empty:
                # 今日是第一次涨停，不符合"回调"条件
                continue

            last_limit_up = limit_up_days.iloc[-1]
            last_limit_up_date = last_limit_up['trade_date']
            last_limit_up_close = last_limit_up['close']

            # 计算距涨停天数
            last_date = pd.to_datetime(last_limit_up_date)
            today_dt = pd.to_datetime(today)
            days_since = (today_dt - last_date).days

            if days_since < DAYS_AFTER_LIMIT[0] or days_since > DAYS_AFTER_LIMIT[1]:
                continue

            # 计算回调幅度
            pullback = (today_price - last_limit_up_close) / last_limit_up_close

            if pullback > PULLBACK_RANGE[1] or pullback < PULLBACK_RANGE[0]:
                continue

            signals.append({
                'code': code,
                'name': '',  # 后面再获取
                'price': today_price,
                'limit_price': s['limit_price'],
                'pct_chg': s['pct_chg'],
                'pullback': round(pullback * 100, 2),
                'days_since': days_since,
                'ma5': round(ma5, 2),
                'ma10': round(ma10, 2),
                'ma20': round(ma20, 2),
            })

        except Exception as e:
            continue

    # 5. 获取股票名称
    print("4. 获取股票名称...")
    if signals:
        try:
            codes = [s['code'] for s in signals]
            stocks_info = pro.stock_basic(ts_code=','.join(codes), fields='ts_code,name')
            name_map = dict(zip(stocks_info['ts_code'], stocks_info['name']))
            for s in signals:
                s['name'] = name_map.get(s['code'], s['code'])
        except:
            for s in signals:
                s['name'] = s['code']

    return signals

def print_signals(signals):
    """打印信号"""
    if not signals:
        print("\n暂无信号")
        return

    print(f"\n{'='*85}")
    print(f"{'名称':<8} {'代码':<10} {'现价':>8} {'涨停价':>8} {'涨幅':>7} {'回调%':>8} {'距涨停':>6} {'MA5':>8} {'信号':<15}")
    print(f"{'='*85}")

    for s in sorted(signals, key=lambda x: x['pullback']):
        print(f"{s['name']:<8} {s['code']:<10} {s['price']:>8.2f} {s['limit_price']:>8.2f} {s['pct_chg']:>6.2f}% {s['pullback']:>7.2f}% {s['days_since']:>6}天 {s['ma5']:>8.2f} 涨停回调买入")

    print(f"{'='*85}")
    print(f"\n共 {len(signals)} 个买入信号")
    print(f"\n📋 操作建议:")
    print(f"  • 仓位: 单只不超过30%, 最多持有12只")
    print(f"  • 买点: 开盘价或回调至MA5附近买入")
    print(f"  • 卖点: 盈利7%卖95%持仓, 20%止盈, 15天到期")

if __name__ == '__main__':
    signals = scan_realtime_signals()
    print_signals(signals)