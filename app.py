"""
Flask Application pentru Trading Dashboard
Backtest pentru Stocks & Forex
"""
from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
import sys
import os
import traceback
import pandas as pd

# Adaugă directorul curent la path pentru imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data_provider import DataProvider
from backtest import BacktestEngine
from strategies import SMACrossStrategy, RSIStrategy, MACDStrategy, HeartbeatStrategy

app = Flask(__name__)
CORS(app)

# Mapare strategii disponibile
AVAILABLE_STRATEGIES = {
    'heartbeat': {
        'name': 'Heartbeat (Test)',
        'class': HeartbeatStrategy,
        'default_params': {'buy_every': 20, 'hold_bars': 10}
    },
    'sma_cross': {
        'name': 'SMA Crossover',
        'class': SMACrossStrategy,
        'default_params': {'fast_period': 50, 'slow_period': 200}  # Will be adjusted for intraday
    },
    'rsi': {
        'name': 'RSI Strategy',
        'class': RSIStrategy,
        'default_params': {'period': 14, 'oversold': 30, 'overbought': 70}
    },
    'macd': {
        'name': 'MACD Strategy',
        'class': MACDStrategy,
        'default_params': {'fast_period': 12, 'slow_period': 26, 'signal_period': 9}
    }
}

def get_strategy_defaults(strategy_id: str, interval: str):
    """
    Returnează parametrii default pentru o strategie bazat pe interval
    
    Args:
        strategy_id: ID-ul strategiei
        interval: Intervalul datelor
    
    Returns:
        Dict cu parametrii default
    """
    base_defaults = AVAILABLE_STRATEGIES[strategy_id]['default_params'].copy()
    
    # Ajustări pentru intervale intraday
    if interval in ['1m', '5m', '10m', '15m']:
        if strategy_id == 'sma_cross':
            base_defaults = {'fast_period': 20, 'slow_period': 50}
        elif strategy_id == 'rsi':
            # RSI 14 este OK pentru intraday
            pass
        elif strategy_id == 'macd':
            # MACD 12/26/9 este OK, dar verificăm suficiente bare
            pass
    
    return base_defaults


@app.route('/')
def index():
    """Servește pagina principală"""
    return render_template('dashboard.html')


@app.route('/favicon.ico')
def favicon():
    """Elimină eroarea 404 pentru favicon"""
    return ('', 204)


@app.route('/api/symbols/<market_type>')
def get_symbols(market_type):
    """
    Returnează lista de simboluri disponibile pentru un tip de piață
    
    Args:
        market_type: 'stock' sau 'forex'
    """
    try:
        symbols = DataProvider.get_available_symbols(market_type)
        return jsonify({
            'status': 'success',
            'symbols': symbols
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route('/api/strategies')
def get_strategies():
    """Returnează lista de strategii disponibile"""
    try:
        strategies = [
            {
                'id': key,
                'name': value['name'],
                'default_params': value['default_params']
            }
            for key, value in AVAILABLE_STRATEGIES.items()
        ]
        return jsonify({
            'status': 'success',
            'strategies': strategies
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route('/api/data/<symbol>')
def get_data_preview(symbol):
    """
    Returnează preview cu ultimele 100 de bare pentru un simbol
    
    Args:
        symbol: Simbolul instrumentului
    """
    try:
        # Obține parametrii din query string
        market_type = request.args.get('market_type', 'stock')
        days = int(request.args.get('days', 30))
        
        # Calculează datele
        from datetime import datetime, timedelta
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
        
        # Încarcă datele (unpack tuple)
        if market_type == 'stock':
            df, meta = DataProvider.get_stock_data(symbol, start_date, end_date, '1d')
        elif market_type == 'forex':
            df, meta = DataProvider.get_forex_data(symbol, start_date, end_date, '1d')
        else:
            return jsonify({
                'status': 'error',
                'message': 'Invalid market type'
            }), 400
        
        if df is None or df.empty:
            error_msg = meta.get('warning', 'No data available for this symbol') if meta else 'No data available for this symbol'
            return jsonify({
                'status': 'error',
                'message': error_msg
            }), 404
        
        # Limitează la ultimele 100 de înregistrări
        df = df.tail(100)
        
        # Convertește în format JSON
        data = []
        for _, row in df.iterrows():
            data.append({
                'timestamp': pd.to_datetime(row['timestamp']).strftime('%Y-%m-%d'),
                'open': float(row['open']),
                'high': float(row['high']),
                'low': float(row['low']),
                'close': float(row['close']),
                'volume': float(row['volume']) if 'volume' in row else 0
            })
        
        return jsonify({
            'status': 'success',
            'data': data,
            'count': len(data)
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route('/api/backtest', methods=['POST'])
def run_backtest():
    """
    Rulează backtest-ul și returnează rezultatele
    
    Body JSON:
    {
        "market_type": "stock",
        "symbol": "AAPL",
        "strategy": "sma_cross",
        "start_date": "2023-01-01",
        "end_date": "2024-01-01",
        "initial_capital": 10000,
        "interval": "1d"
    }
    """
    try:
        # Obține datele din request
        data = request.get_json()
        
        if not data:
            return jsonify({
                'status': 'error',
                'message': 'No data provided'
            }), 400
        
        # Validează parametrii
        required_fields = ['market_type', 'symbol', 'strategy', 'start_date', 'end_date', 'initial_capital']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    'status': 'error',
                    'message': f'Missing required field: {field}'
                }), 400
        
        market_type = data['market_type']
        symbol = data['symbol']
        strategy_id = data['strategy']
        start_date = data['start_date']
        end_date = data['end_date']
        initial_capital = float(data['initial_capital'])
        interval = data.get('interval', '1d')
        
        # Validări
        if market_type not in ['stock', 'forex']:
            return jsonify({
                'status': 'error',
                'message': 'Invalid market_type. Must be "stock" or "forex"'
            }), 400
        
        if strategy_id not in AVAILABLE_STRATEGIES:
            return jsonify({
                'status': 'error',
                'message': f'Strategy "{strategy_id}" not found'
            }), 400
        
        if initial_capital <= 0:
            return jsonify({
                'status': 'error',
                'message': 'Initial capital must be greater than 0'
            }), 400
        
        if start_date >= end_date:
            return jsonify({
                'status': 'error',
                'message': 'Start date must be before end date'
            }), 400
        
        # Validează simbolul
        if not DataProvider.validate_symbol(symbol, market_type):
            return jsonify({
                'status': 'error',
                'message': f'Invalid symbol "{symbol}" for market type "{market_type}"'
            }), 400
        
        # Creează strategia cu parametrii ajustați pentru interval
        strategy_info = AVAILABLE_STRATEGIES[strategy_id]
        
        # Obține parametrii default ajustați pentru interval
        interval_defaults = get_strategy_defaults(strategy_id, interval)
        
        # Merge cu parametrii din request (dacă există), altfel folosește defaults
        strategy_params = data.get('strategy_params', interval_defaults)
        
        # Asegură că toți parametrii default sunt prezentați (merge cu strategy_params)
        final_params = {**interval_defaults, **strategy_params}
        
        strategy = strategy_info['class'](**final_params)
        
        # Creează și rulează backtest-ul
        engine = BacktestEngine(
            symbol=symbol,
            strategy=strategy,
            start_date=start_date,
            end_date=end_date,
            initial_capital=initial_capital,
            market_type=market_type,
            interval=interval
        )
        
        results = engine.run()
        
        if results.get('status') == 'error':
            print("\n" + "="*60)
            print("BACKTEST ERROR")
            print("="*60)
            print(f"Error message: {results.get('message', 'Unknown error')}")
            print("="*60 + "\n")
            # Return 400 for user errors (data loading issues, missing columns, etc.), 500 for internal errors
            error_msg = results.get('message', '').lower()
            is_user_error = any(keyword in error_msg for keyword in [
                'data', 'range', 'column', 'missing', 'available', 'normalize', 'symbol', 'pair'
            ])
            status_code = 400 if is_user_error else 500
            return jsonify(results), status_code
        
        # DEBUG - Printează rezultatele (safe access)
        print("\n" + "="*60)
        print("BACKTEST RESULTS DEBUG")
        print("="*60)
        print(f"Status: {results.get('status')}")
        
        if results.get('status') == 'success' and 'results' in results:
            trades = results['results'].get('trades', [])
            print(f"Number of trades: {len(trades)}")
            
            if len(trades) > 0:
                print("\nFirst trade structure:")
                first_trade = trades[0]
                for key, value in first_trade.items():
                    print(f"  {key}: {value} (type: {type(value).__name__})")
            else:
                print("\nNo trades executed.")
            
            if 'statistics' in results['results']:
                print("\nStatistics keys:")
                for key in results['results']['statistics'].keys():
                    print(f"  - {key}")
            
            if 'metadata' in results['results']:
                print("\nMetadata keys:")
                for key in results['results']['metadata'].keys():
                    print(f"  - {key}")
        else:
            print("Backtest error or missing results key")
        
        print("="*60 + "\n")
        
        return jsonify(results)
        
    except Exception as e:
        # Traceback logging pentru debugging
        print("\n" + "="*60)
        print("EXCEPTION IN /api/backtest")
        print("="*60)
        print(traceback.format_exc())
        print("="*60 + "\n")
        
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


if __name__ == '__main__':
    print("=" * 60)
    print("Trading Dashboard - Backtest pentru Stocks & Forex")
    print("=" * 60)
    print("\nServerul rulează la: http://localhost:5000")
    print("Deschide browser-ul și accesează adresa de mai sus.\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)

