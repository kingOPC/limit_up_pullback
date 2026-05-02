from sqlalchemy import Column, Integer, String, Float, Date, Boolean
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class StockDaily(Base):
    __tablename__ = "stock_daily"
    id = Column(Integer, primary_key=True)
    ts_code = Column(String, index=True)
    trade_date = Column(Date, index=True)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    pre_close = Column(Float)
    change = Column(Float)
    pct_chg = Column(Float)
    vol = Column(Float)
    amount = Column(Float)
    limit_up = Column(Boolean, default=False)

class TradeSignal(Base):
    __tablename__ = "trade_signal"
    id = Column(Integer, primary_key=True)
    ts_code = Column(String)
    trade_date = Column(Date)
    signal_type = Column(String)
    price = Column(Float)
    reason = Column(String)
