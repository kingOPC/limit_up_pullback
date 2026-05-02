import tushare as ts
import pandas as pd
from config import TUSHARE_TOKEN
from database import SessionLocal
from models import StockDaily

ts.set_token(TUSHARE_TOKEN)
pro = ts.pro_api()

def fetch_daily_data(ts_code, start_date, end_date):
    """获取单只股票日线，并标记涨停"""
    df = pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
    if df.empty:
        return
    df['pre_close'] = df['close'].shift(1)
    df['limit_up'] = df['close'] >= (df['pre_close'] * 1.1).round(2)
    session = SessionLocal()
    for _, row in df.iterrows():
        record = StockDaily(
            ts_code=row['ts_code'],
            trade_date=row['trade_date'],
            open=row['open'],
            high=row['high'],
            low=row['low'],
            close=row['close'],
            pre_close=row['pre_close'],
            pct_chg=row['pct_chg'],
            limit_up=bool(row['limit_up'])
        )
        session.merge(record)
    session.commit()
    session.close()

def fetch_all_stock_basic():
    """获取股票列表"""
    df = pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name,area,industry')
    return df
