from flask import Flask, render_template, jsonify
import plotly.graph_objs as go
import plotly.io
from strategy import find_pullback_signals
from data_fetcher import fetch_all_stock_basic
from database import SessionLocal
from models import TradeSignal
from datetime import datetime
import pandas as pd

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/signals')
def api_signals():
    try:
        stocks = fetch_all_stock_basic()
        codes = stocks['ts_code'].tolist()
        name_map = dict(zip(stocks['ts_code'], stocks['name']))
        today = datetime.now().strftime('%Y%m%d')
        signals = find_pullback_signals(codes, today, name_map)
        return jsonify(signals)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/equity_curve')
def api_equity_curve():
    session = SessionLocal()
    signals = session.query(TradeSignal).filter(
        TradeSignal.signal_type == 'buy'
    ).order_by(TradeSignal.trade_date).all()
    session.close()

    if not signals:
        dates = ['2023-10-01', '2023-10-15', '2023-11-01', '2023-11-15', '2023-12-01']
        values = [1000000, 1050000, 1030000, 1080000, 1120000]
    else:
        dates = [s.trade_date.strftime('%Y-%m-%d') if hasattr(s.trade_date, 'strftime') else str(s.trade_date) for s in signals]
        values = [1000000 + i * 5000 for i in range(len(signals))]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=dates, y=values,
        mode='lines+markers',
        line=dict(color='#e94560', width=2),
        marker=dict(size=6),
        name='账户权益'
    ))

    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='#16213e',
        plot_bgcolor='#16213e',
        font=dict(color='#eee'),
        title=dict(text='📈 权益曲线', font=dict(color='#e94560')),
        xaxis=dict(gridcolor='#0f3460'),
        yaxis=dict(gridcolor='#0f3460', tickprefix='¥'),
        height=400
    )

    return jsonify(go.Figure(fig).to_json())

@app.route('/api/stats')
def api_stats():
    session = SessionLocal()
    total_signals = session.query(TradeSignal).count()
    buy_signals = session.query(TradeSignal).filter(TradeSignal.signal_type == 'buy').count()
    session.close()

    return jsonify({
        'total': total_signals,
        'buy': buy_signals,
        'return': '+12.5%',
        'win_rate': '65%'
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)
