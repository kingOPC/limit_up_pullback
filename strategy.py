import pandas as pd
from database import SessionLocal
from models import StockDaily

def find_pullback_signals(codes, date, name_map=None):
    """
    寻找涨停后回调低吸信号：
    1. 涨停日期在2~10天前
    2. 当前股价回调至均线附近（MA5偏差<3%, MA10偏差<3%, MA20偏差<5%）
    3. 回调幅度不超过3%（从涨停价回落有限）
    """
    session = SessionLocal()
    signals = []
    for code in codes:
        rows = session.query(StockDaily).filter(
            StockDaily.ts_code == code,
            StockDaily.trade_date <= date
        ).order_by(StockDaily.trade_date.desc()).limit(50).all()
        if len(rows) < 15:
            continue

        records = [{
            'trade_date': r.trade_date,
            'close': r.close,
            'limit_up': r.limit_up,
        } for r in rows]

        df = pd.DataFrame(records)
        df['trade_date'] = pd.to_datetime(df['trade_date'])
        df = df.sort_values('trade_date').reset_index(drop=True)

        latest = df.iloc[-1]
        latest_date = latest['trade_date']

        limit_up_df = df[df['limit_up'] == True]
        if limit_up_df.empty:
            continue

        last_limit_up_row = limit_up_df.iloc[-1]
        last_limit_up_date = last_limit_up_row['trade_date']
        last_limit_up_close = last_limit_up_row['close']

        days_since = (latest_date - last_limit_up_date).days
        if days_since < 2 or days_since > 10:
            continue

        pullback_pct = (latest['close'] - last_limit_up_close) / last_limit_up_close * 100
        if pullback_pct > 3 or pullback_pct < -10:
            continue

        df['ma5'] = df['close'].rolling(5).mean()
        df['ma10'] = df['close'].rolling(10).mean()
        df['ma20'] = df['close'].rolling(20).mean()

        latest = df.iloc[-1]
        if pd.isna(latest['ma5']) or pd.isna(latest['ma10']):
            continue

        near_ma5 = abs(latest['close'] - latest['ma5']) / latest['ma5'] < 0.03
        near_ma10 = abs(latest['close'] - latest['ma10']) / latest['ma10'] < 0.03
        near_ma20 = abs(latest['close'] - latest['ma20']) / latest['ma20'] < 0.05 if pd.notna(latest['ma20']) else False

        if near_ma5 or near_ma10 or near_ma20:
            ma_type = 'MA5' if near_ma5 else ('MA10' if near_ma10 else 'MA20')
            name = name_map.get(code, code) if name_map else code
            signals.append({
                'ts_code': code,
                'name': name,
                'date': date,
                'price': latest['close'],
                'reason': f'涨停{days_since}天后回调至{ma_type}',
                'limit_up_date': last_limit_up_date.strftime('%Y%m%d'),
                'pullback_pct': round(pullback_pct, 2)
            })

    session.close()
    return signals
