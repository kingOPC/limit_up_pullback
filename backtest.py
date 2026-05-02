#!/usr/bin/env python3
"""
涨停回调低吸策略 - 市场情绪过滤版
只在大盘多数股票站上MA20时入场
"""
import pandas as pd
import numpy as np
from database import SessionLocal
from models import StockDaily

INITIAL_CAPITAL = 1_000_000
MAX_POS = 0.30
MIN_AMOUNT = 3000
MAX_HOLD = 15
TAKE_PROFIT = 0.20

def is_risky(ts):
    return ts.startswith('688') or ts.startswith('301')

def run_backtest(start_date='20230501', end_date='20260501'):
    session = SessionLocal()
    trade_dates = [d[0] for d in session.query(StockDaily.trade_date).distinct().order_by(
        StockDaily.trade_date).filter(
        StockDaily.trade_date >= start_date,
        StockDaily.trade_date <= end_date
    ).all()]
    print(f"回测: {start_date}~{end_date}, {len(trade_dates)}个交易日")

    all_codes = [s[0] for s in session.query(StockDaily.ts_code).distinct().all()]
    codes = [c for c in all_codes if not is_risky(c)]

    daily_data = {}
    print("加载数据...")
    for code in codes:
        rows = session.query(StockDaily).filter(
            StockDaily.ts_code == code,
            StockDaily.trade_date >= start_date,
            StockDaily.trade_date <= end_date
        ).order_by(StockDaily.trade_date).all()
        if len(rows) < 40:
            continue
        df = pd.DataFrame([{
            'trade_date': r.trade_date, 'close': r.close, 'high': r.high,
            'low': r.low, 'limit_up': r.limit_up, 'pct_chg': r.pct_chg, 'amount': r.amount
        } for r in rows])
        df['trade_date'] = pd.to_datetime(df['trade_date'])
        df = df.sort_values('trade_date').reset_index(drop=True)
        df['ma5'] = df['close'].rolling(5).mean()
        df['ma10'] = df['close'].rolling(10).mean()
        df['ma20'] = df['close'].rolling(20).mean()
        df['amount_ma5'] = df['amount'].rolling(5).mean()
        daily_data[code] = df
    session.close()
    print(f"有效: {len(daily_data)}只")

    # 计算每日市场情绪（股票在MA20上方的比例）
    market_ok = {}
    for code, df in daily_data.items():
        for _, row in df.iterrows():
            if pd.isna(row['ma20']):
                continue
            d = row['trade_date']
            if d not in market_ok:
                market_ok[d] = {'above': 0, 'total': 0}
            market_ok[d]['total'] += 1
            if row['close'] > row['ma20']:
                market_ok[d]['above'] += 1

    market_dates = set()
    for d, v in market_ok.items():
        if v['total'] > 100 and v['above'] / v['total'] > 0.48:
            market_dates.add(d)
    print(f"市场情绪过滤后: {len(market_dates)}个可交易日")

    cash = INITIAL_CAPITAL
    holdings = {}
    trades = []
    equity = []
    wins = losses = total = 0

    for i, cur_date in enumerate(trade_dates):
        cur_date = pd.to_datetime(cur_date)
        port_val = cash

        for code in list(holdings.keys()):
            if code not in daily_data:
                continue
            df = daily_data[code]
            row = df[df['trade_date'] == cur_date]
            if row.empty:
                continue
            row = row.iloc[0]
            price = row['close']
            pos = holdings[code]
            pos['days'] += 1
            buy_price = pos['buy_price']
            remaining = pos['remaining']
            ret_full = (price - buy_price) / buy_price

            # 7%卖95%
            if remaining > 0 and ret_full >= 0.07:
                sell_shares = int(remaining * 0.95 / 100) * 100
                if sell_shares > 0:
                    cash += sell_shares * price
                    trades.append({
                        'date': cur_date, 'code': code, 'action': 'sell_partial',
                        'price': price, 'shares': sell_shares,
                        'return': ret_full, 'days': pos['days'], 'reason': '分批卖95%'
                    })
                    pos['remaining'] = remaining - sell_shares
                    remaining = pos['remaining']

            # 止盈或到期
            if remaining > 0:
                if ret_full >= TAKE_PROFIT or pos['days'] >= MAX_HOLD:
                    proceeds = remaining * price
                    cash += proceeds
                    trades.append({
                        'date': cur_date, 'code': code, 'action': 'sell',
                        'price': price, 'shares': remaining,
                        'return': ret_full, 'days': pos['days'],
                        'reason': f'止盈{int(TAKE_PROFIT*100)}%' if ret_full >= TAKE_PROFIT else '到期'
                    })
                    wins += 1 if ret_full > 0 else 0
                    losses += 1 if ret_full <= 0 else 0
                    total += 1
                    del holdings[code]

        # 只在市场情绪好时开仓
        if len(holdings) < 12 and cur_date in market_dates:
            for code in list(daily_data.keys()):
                if len(holdings) >= 12:
                    break
                if code in holdings:
                    continue
                df = daily_data[code]
                if cur_date not in df['trade_date'].values:
                    continue
                idx_l = df[df['trade_date'] == cur_date].index.tolist()
                if not idx_l or idx_l[0] < 30:
                    continue
                idx = idx_l[0]
                cur = df.loc[idx]
                price = cur['close']

                if price < 5 or price > 100:
                    continue
                if cur['amount_ma5'] < MIN_AMOUNT:
                    continue

                ma5, ma10, ma20 = cur['ma5'], cur['ma10'], cur['ma20']
                if pd.isna(ma5) or pd.isna(ma10) or pd.isna(ma20):
                    continue

                if abs(price - ma5) / ma5 > 0.03:
                    continue
                if ma5 < ma20 * 0.97:
                    continue

                lu = df[df['limit_up'] == True]
                lu_dates = [pd.to_datetime(d) for d in lu['trade_date'].values
                            if pd.to_datetime(d) < cur_date]
                if not lu_dates:
                    continue
                last_lu = lu_dates[-1]
                days_lu = (cur_date - last_lu).days
                if days_lu < 2 or days_lu > 15:
                    continue

                lu_rows = df[df['trade_date'] == last_lu]
                if lu_rows.empty:
                    continue
                pullback = (price - lu_rows.iloc[0]['close']) / lu_rows.iloc[0]['close']

                if pullback >= -0.03 or pullback < -0.10:
                    continue

                shares = int(cash * MAX_POS / price / 100) * 100
                if shares < 100:
                    continue

                cash -= shares * price
                holdings[code] = {
                    'shares': shares, 'total_shares': shares,
                    'remaining': shares, 'buy_price': price, 'days': 0
                }
                trades.append({
                    'date': cur_date, 'code': code, 'action': 'buy', 'price': price, 'shares': shares
                })

        for code, pos in holdings.items():
            if code in daily_data:
                df = daily_data[code]
                row = df[df['trade_date'] == cur_date]
                if not row.empty:
                    port_val += pos['remaining'] * row.iloc[0]['close']

        equity.append({'date': cur_date, 'equity': port_val})
        if (i+1) % 50 == 0:
            print(f"  {i+1}/{len(trade_dates)}, 权益:{port_val:,.0f}, 持仓:{len(holdings)}")

    if equity:
        last_d = equity[-1]['date']
        for code, pos in list(holdings.items()):
            if code in daily_data:
                df = daily_data[code]
                row = df[df['trade_date'] == last_d]
                if not row.empty and pos['remaining'] > 0:
                    cash += pos['remaining'] * row.iloc[0]['close']
                    ret = (row.iloc[0]['close'] - pos['buy_price']) / pos['buy_price']
                    wins += 1 if ret > 0 else 0
                    losses += 1 if ret <= 0 else 0
                    total += 1

    final = cash
    ret_total = (final - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100
    years = len(trade_dates) / 252
    annual = ((final / INITIAL_CAPITAL) ** (1/years) - 1) * 100 if years > 0 else 0

    eq = pd.DataFrame(equity)
    if len(eq) > 1:
        eq['peak'] = eq['equity'].cummax()
        eq['dd'] = (eq['equity'] - eq['peak']) / eq['peak'] * 100
        max_dd = eq['dd'].min()
    else:
        max_dd = 0

    wr = wins / total * 100 if total > 0 else 0
    sells = [t for t in trades if t['action'] == 'sell']
    avg_w = np.mean([t['return'] for t in sells if t['return'] > 0]) * 100 if wins > 0 else 0
    avg_l = np.mean([t['return'] for t in sells if t['return'] <= 0]) * 100 if losses > 0 else 0
    partial = [t for t in trades if t['action'] == 'sell_partial']

    print(f"\n{'='*50}")
    print("市场情绪过滤版")
    print(f"{'='*50}")
    print(f"初始: {INITIAL_CAPITAL:,.0f} → 最终: {final:,.0f}")
    print(f"总收益: {ret_total:.2f}%, 年化: {annual:.2f}%")
    print(f"最大回撤: {max_dd:.2f}%")
    print(f"交易: {total}次, 胜率: {wr:.2f}%")
    print(f"均盈: {avg_w:.2f}%, 均亏: {avg_l:.2f}%")
    print(f"分批卖出: {len(partial)}次")

    reasons = {}
    for t in sells:
        r = t['reason']
        reasons.setdefault(r, {'count': 0, 'wins': 0})
        reasons[r]['count'] += 1
        reasons[r]['wins'] += 1 if t['return'] > 0 else 0
    print("\n出场统计:")
    for r, v in sorted(reasons.items(), key=lambda x: -x[1]['count']):
        wr_r = v['wins'] / v['count'] * 100 if v['count'] > 0 else 0
        print(f"  {r}: {v['count']}次, 胜率{wr_r:.0f}%")

    return eq

if __name__ == '__main__':
    run_backtest()
