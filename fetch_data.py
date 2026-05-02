#!/usr/bin/env python3
"""
拉取 Tushare 日线数据（批量优化版）
用法: python3 fetch_data.py
"""
import tushare as ts
import pandas as pd
from datetime import datetime, timedelta
from config import TUSHARE_TOKEN
from database import SessionLocal
from models import StockDaily
import time

ts.set_token(TUSHARE_TOKEN)
pro = ts.pro_api()

BATCH_SIZE = 33  # Tushare 单次最多33只

def get_limit_up_pct(ts_code):
    if ts_code.startswith('688'):
        return 0.20
    elif ts_code.startswith('301'):
        return 0.20
    else:
        return 0.10

def fetch_daily_batch(codes, start_date, end_date):
    """批量获取日线数据"""
    try:
        df = pro.daily(ts_code=','.join(codes), start_date=start_date, end_date=end_date)
        if df is None or df.empty:
            return []
        return df.to_dict('records')
    except Exception as e:
        print(f"  批量拉取出错: {e}")
        return []

def save_records(records):
    """批量保存到数据库"""
    if not records:
        return 0
    session = SessionLocal()
    count = 0
    for r in records:
        try:
            ts_code = r['ts_code']
            limit_pct = get_limit_up_pct(ts_code)
            pre_close = r.get('pre_close') or r['close'] / (1 + r['pct_chg']/100)
            limit_price = round(pre_close * (1 + limit_pct), 2)
            is_limit_up = r['close'] >= limit_price

            record = StockDaily(
                ts_code=ts_code,
                trade_date=r['trade_date'],
                open=r['open'],
                high=r['high'],
                low=r['low'],
                close=r['close'],
                pre_close=pre_close,
                change=r['close'] - pre_close,
                pct_chg=r['pct_chg'],
                vol=r['vol'],
                amount=r['amount'],
                limit_up=is_limit_up
            )
            session.merge(record)
            count += 1
        except Exception as e:
            pass
    session.commit()
    session.close()
    return count

def fetch_all_data(days=30):
    print("=" * 50)
    print("获取股票列表...")
    stocks = pro.stock_basic(exchange='', list_status='L', fields='ts_code')
    codes = stocks['ts_code'].tolist()
    print(f"共 {len(codes)} 只股票")

    end_date = datetime.now().strftime('%Y%m%d')
    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y%m%d')

    total_saved = 0
    total_batches = (len(codes) + BATCH_SIZE - 1) // BATCH_SIZE

    for i in range(0, len(codes), BATCH_SIZE):
        batch_codes = codes[i:i+BATCH_SIZE]
        batch_num = i // BATCH_SIZE + 1
        print(f"\n批次 {batch_num}/{total_batches} ({len(batch_codes)} 只)...", end='', flush=True)

        records = fetch_daily_batch(batch_codes, start_date, end_date)
        saved = save_records(records)
        total_saved += saved
        print(f" → 写入 {saved} 条")

        if batch_num % 10 == 0:
            print(f"  累计: {total_saved} 条")

        time.sleep(0.5)

    print(f"\n完成！共写入 {total_saved} 条记录")

if __name__ == '__main__':
    fetch_all_data(days=365*3)  # 近3年
