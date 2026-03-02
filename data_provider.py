"""
Data Provider pentru Stocks și Forex
Suportă încărcare date istorice din surse gratuite
"""
import yfinance as yf
import pandas as pd
from datetime import datetime
from typing import Optional, List


class DataProvider:
    """Clasă pentru încărcarea datelor de piață"""
    
    # Lista de stocks populare
    STOCK_SYMBOLS = [
        'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META', 'NVDA', 'JPM',
        'V', 'JNJ', 'WMT', 'PG', 'MA', 'UNH', 'DIS', 'HD', 'PYPL', 'BAC',
        'ADBE', 'CMCSA', 'XOM', 'VZ', 'COST', 'AVGO', 'NFLX', 'CRM', 'PFE',
        'CSCO', 'TMO', 'ABT', 'NKE', 'MRK', 'ACN', 'LIN', 'DHR', 'TXN',
        'NEE', 'PM', 'RTX', 'HON', 'SPY', 'QQQ', 'DIA', 'IWM'
    ]
    
    # Lista de forex pairs populare
    FOREX_PAIRS = [
        'EUR/USD', 'GBP/USD', 'USD/JPY', 'USD/CHF', 'AUD/USD', 'USD/CAD',
        'NZD/USD', 'EUR/GBP', 'EUR/JPY', 'GBP/JPY', 'AUD/JPY', 'EUR/CHF',
        'GBP/CHF', 'AUD/NZD', 'EUR/AUD', 'GBP/AUD', 'USD/MXN', 'USD/ZAR'
    ]
    
    @staticmethod
    def _convert_forex_pair(pair: str) -> str:
        """
        Convertește pair-ul forex din format UI (EUR/USD) în format yfinance (EURUSD=X)
        """
        if '/' in pair:
            return pair.replace('/', '') + '=X'
        return pair
    
    @staticmethod
    def _convert_interval(interval: str) -> str:
        """
        Convertește intervalul din format UI în format yfinance
        """
        interval_map = {
            '1m': '1m',
            '5m': '5m',
            '10m': '10m',
            '15m': '15m',
            '30m': '30m',
            '1h': '1h',
            '1d': '1d',
            '1wk': '1wk',
            '1mo': '1mo'
        }
        return interval_map.get(interval, '1d')
    
    @staticmethod
    def _normalize_yf_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalizează coloanele din yfinance la format canonic: timestamp, open, high, low, close, volume
        
        Args:
            df: DataFrame din yfinance (poate avea MultiIndex sau nume variate)
        
        Returns:
            DataFrame normalizat cu coloane: timestamp, open, high, low, close, volume
        """
        if df.empty:
            return df
        
        # Debug: salvează coloanele originale
        original_columns = list(df.columns)
        
        # Handle MultiIndex columns
        if isinstance(df.columns, pd.MultiIndex):
            # Flatten MultiIndex: join all non-empty levels
            new_columns = []
            for col in df.columns:
                parts = [str(x) for x in col if x and str(x).lower() != 'nan' and str(x).strip() != '']
                new_columns.append("_".join(parts).lower())
            df.columns = new_columns
        else:
            # Convert to lowercase and replace spaces
            df.columns = [str(c).lower().replace(" ", "_") for c in df.columns]
        
        # Debug: coloanele după flattening
        flattened_columns = list(df.columns)
        
        # Find timestamp column
        time_col_candidates = ["datetime", "date", "index", "time"]
        time_col = None
        for candidate in time_col_candidates:
            if candidate in df.columns:
                time_col = candidate
                break
        if time_col is None and len(df.columns) > 0:
            time_col = df.columns[0]
        
        # Define priority lists for each canonical column
        column_mapping = {}
        
        # Open column variants
        open_variants = ["open"]
        for col in df.columns:
            col_lower = str(col).lower()
            if col_lower == "open" or col_lower.endswith("_open") or col_lower.startswith("open_"):
                if col_lower not in open_variants:
                    open_variants.append(col_lower)
        
        # High column variants
        high_variants = ["high"]
        for col in df.columns:
            col_lower = str(col).lower()
            if col_lower == "high" or col_lower.endswith("_high") or col_lower.startswith("high_"):
                if col_lower not in high_variants:
                    high_variants.append(col_lower)
        
        # Low column variants
        low_variants = ["low"]
        for col in df.columns:
            col_lower = str(col).lower()
            if col_lower == "low" or col_lower.endswith("_low") or col_lower.startswith("low_"):
                if col_lower not in low_variants:
                    low_variants.append(col_lower)
        
        # Close column variants (prefer "close" over "adj_close")
        close_variants = ["close"]  # Prefer non-adjusted
        for col in df.columns:
            col_lower = str(col).lower()
            if col_lower == "close" or col_lower.endswith("_close") or col_lower.startswith("close_"):
                if col_lower not in close_variants:
                    if "adj" not in col_lower:
                        close_variants.insert(1, col_lower)  # Insert after "close"
                    else:
                        close_variants.append(col_lower)  # Add adjusted at end
        
        # Volume column variants
        volume_variants = ["volume"]
        for col in df.columns:
            col_lower = str(col).lower()
            if col_lower == "volume" or col_lower.endswith("_volume") or col_lower.startswith("volume_"):
                if col_lower not in volume_variants:
                    volume_variants.append(col_lower)
        
        # Find first matching column for each canonical name
        canonical_cols = {
            'open': None,
            'high': None,
            'low': None,
            'close': None,
            'volume': None
        }
        
        for variant_list, canonical_name in [
            (open_variants, 'open'),
            (high_variants, 'high'),
            (low_variants, 'low'),
            (close_variants, 'close'),
            (volume_variants, 'volume')
        ]:
            for variant in variant_list:
                if variant in df.columns:
                    canonical_cols[canonical_name] = variant
                    break
        
        # Build new DataFrame with canonical columns
        result_cols = {}
        
        # Add timestamp
        if time_col:
            result_cols['timestamp'] = df[time_col]
        else:
            print(f"DEBUG: No timestamp column found. Original columns: {original_columns}")
            print(f"DEBUG: Flattened columns: {flattened_columns}")
            return None
        
        # Add OHLC columns (required)
        required_ohlc = ['open', 'high', 'low', 'close']
        for canonical in required_ohlc:
            source_col = canonical_cols[canonical]
            if source_col:
                result_cols[canonical] = df[source_col]
            else:
                # Required column missing
                print(f"DEBUG: Original columns: {original_columns}")
                print(f"DEBUG: Flattened columns: {flattened_columns}")
                print(f"DEBUG: Missing required column: {canonical}")
                print(f"DEBUG: Available columns: {list(df.columns)}")
                return None  # Signal error
        
        # Add volume (optional - set to 0 if missing)
        source_col = canonical_cols['volume']
        if source_col:
            result_cols['volume'] = df[source_col]
        else:
            # Volume is optional, set to 0 if missing
            result_cols['volume'] = 0
        
        # Create normalized DataFrame
        df_normalized = pd.DataFrame(result_cols)
        
        return df_normalized
    
    @staticmethod
    def _clamp_dates(start_date: str, end_date: str, interval: str):
        """
        Auto-clamp date ranges pentru intervale intraday
        
        Returns:
            (used_start_date, used_end_date, warning_message_or_none)
        """
        from datetime import datetime, timedelta
        
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        days_diff = (end - start).days
        
        # Limite yfinance pentru intervale intraday
        limits = {
            '1m': 7,      # Maximum 7 days
            '5m': 60,     # Maximum 60 days
            '10m': 60,    # Maximum 60 days
            '15m': 60,    # Maximum 60 days
            '30m': 60,    # Maximum 60 days
            '1h': 730     # Maximum 730 days (2 years)
        }
        
        if interval in limits:
            max_days = limits[interval]
            if days_diff > max_days:
                # Auto-clamp: set used_start_date = end_date - max_days
                used_start = (end - timedelta(days=max_days)).strftime('%Y-%m-%d')
                warning = f"Interval '{interval}' supports maximum {max_days} days on free yfinance. Auto-clamped start_date from {start_date} to {used_start}."
                return used_start, end_date, warning
        
        # No clamping needed
        return start_date, end_date, None
    
    @staticmethod
    def get_stock_data(symbol: str, start_date: str, end_date: str, interval: str = '1d'):
        """
        Încarcă date istorice pentru stocks
        
        Args:
            symbol: Simbolul stock-ului (ex: AAPL)
            start_date: Data de început (YYYY-MM-DD)
            end_date: Data de sfârșit (YYYY-MM-DD)
            interval: Intervalul (1m, 5m, 10m, 15m, 30m, 1h, 1d, 1wk, 1mo)
        
        Returns:
            (DataFrame, meta_dict) where meta_dict contains:
            {
                'warning': str or None,
                'used_start_date': str,
                'used_end_date': str,
                'interval': str
            }
        """
        try:
            yf_interval = DataProvider._convert_interval(interval)
            
            # Auto-clamp dates if needed
            used_start, used_end, warning = DataProvider._clamp_dates(start_date, end_date, yf_interval)
            
            # Folosește yf.download pentru mai multă stabilitate
            # Use group_by="column" to reduce MultiIndex cases
            df = yf.download(
                symbol,
                start=used_start,
                end=used_end,
                interval=yf_interval,
                progress=False,
                auto_adjust=False,
                group_by='column'
            )
            
            if df.empty:
                return None, {
                    'warning': f"No data available for {symbol} in the selected date range",
                    'used_start_date': used_start,
                    'used_end_date': used_end,
                    'interval': interval
                }
            
            # Reset index pentru a avea timestamp ca coloană
            df.reset_index(inplace=True)
            
            # Normalizează coloanele la format canonic
            df = DataProvider._normalize_yf_ohlcv(df)
            
            if df is None or df.empty:
                # Debug logging already done in _normalize_yf_ohlcv
                return None, {
                    'warning': f"Failed to normalize columns. Available columns may not match expected format.",
                    'used_start_date': used_start,
                    'used_end_date': used_end,
                    'interval': interval
                }
            
            # Verifică că avem coloanele necesare
            required_cols = ['open', 'high', 'low', 'close', 'timestamp']
            if not all(col in df.columns for col in required_cols):
                print(f"DEBUG: After normalization, missing columns. Required: {required_cols}")
                print(f"DEBUG: Available: {list(df.columns)}")
                return None, {
                    'warning': f"Missing required price columns after normalization. Available: {list(df.columns)}",
                    'used_start_date': used_start,
                    'used_end_date': used_end,
                    'interval': interval
                }
            
            # Elimină rândurile cu close NaN
            df = df.dropna(subset=['close'])
            
            # Elimină duplicatele și sortă
            df.drop_duplicates(subset=['timestamp'], inplace=True)
            df.sort_values('timestamp', inplace=True)
            df.reset_index(drop=True, inplace=True)
            
            if df.empty:
                return None, {
                    'warning': "No valid data after cleaning",
                    'used_start_date': used_start,
                    'used_end_date': used_end,
                    'interval': interval
                }
            
            # Return DataFrame and meta
            meta = {
                'warning': warning,
                'used_start_date': used_start,
                'used_end_date': used_end,
                'interval': interval
            }
            
            return df, meta
            
        except Exception as e:
            error_msg = f"Error loading data for {symbol}: {str(e)}"
            print(error_msg)
            return None, {
                'warning': error_msg,
                'used_start_date': start_date,
                'used_end_date': end_date,
                'interval': interval
            }
    
    @staticmethod
    def get_forex_data(pair: str, start_date: str, end_date: str, interval: str = '1d'):
        """
        Încarcă date istorice pentru forex pairs
        
        Args:
            pair: Pair-ul forex (ex: EUR/USD sau EURUSD=X)
            start_date: Data de început (YYYY-MM-DD)
            end_date: Data de sfârșit (YYYY-MM-DD)
            interval: Intervalul (1m, 5m, 10m, 15m, 30m, 1h, 1d, 1wk, 1mo)
        
        Returns:
            (DataFrame, meta_dict) where meta_dict contains:
            {
                'warning': str or None,
                'used_start_date': str,
                'used_end_date': str,
                'interval': str
            }
        """
        try:
            yf_interval = DataProvider._convert_interval(interval)
            
            # Auto-clamp dates if needed
            used_start, used_end, warning = DataProvider._clamp_dates(start_date, end_date, yf_interval)
            
            # Convertește pair-ul în format yfinance
            yf_symbol = DataProvider._convert_forex_pair(pair)
            
            # Folosește yf.download pentru mai multă stabilitate
            # Use group_by="column" to reduce MultiIndex cases
            df = yf.download(
                yf_symbol,
                start=used_start,
                end=used_end,
                interval=yf_interval,
                progress=False,
                auto_adjust=False,
                group_by='column'
            )
            
            if df.empty:
                return None, {
                    'warning': f"No data available for {pair} in the selected date range",
                    'used_start_date': used_start,
                    'used_end_date': used_end,
                    'interval': interval
                }
            
            # Reset index
            df.reset_index(inplace=True)
            
            # Normalizează coloanele la format canonic
            df = DataProvider._normalize_yf_ohlcv(df)
            
            if df is None or df.empty:
                # Debug logging already done in _normalize_yf_ohlcv
                return None, {
                    'warning': f"Failed to normalize columns. Available columns may not match expected format.",
                    'used_start_date': used_start,
                    'used_end_date': used_end,
                    'interval': interval
                }
            
            # Verifică că avem coloanele necesare
            required_cols = ['open', 'high', 'low', 'close', 'timestamp']
            if not all(col in df.columns for col in required_cols):
                print(f"DEBUG: After normalization, missing columns. Required: {required_cols}")
                print(f"DEBUG: Available: {list(df.columns)}")
                return None, {
                    'warning': f"Missing required price columns after normalization. Available: {list(df.columns)}",
                    'used_start_date': used_start,
                    'used_end_date': used_end,
                    'interval': interval
                }
            
            # Elimină rândurile cu close NaN
            df = df.dropna(subset=['close'])
            
            # Elimină duplicatele și sortă
            df.drop_duplicates(subset=['timestamp'], inplace=True)
            df.sort_values('timestamp', inplace=True)
            df.reset_index(drop=True, inplace=True)
            
            if df.empty:
                return None, {
                    'warning': "No valid data after cleaning",
                    'used_start_date': used_start,
                    'used_end_date': used_end,
                    'interval': interval
                }
            
            # Return DataFrame and meta
            meta = {
                'warning': warning,
                'used_start_date': used_start,
                'used_end_date': used_end,
                'interval': interval
            }
            
            return df, meta
            
        except Exception as e:
            error_msg = f"Error loading data for {pair}: {str(e)}"
            print(error_msg)
            return None, {
                'warning': error_msg,
                'used_start_date': start_date,
                'used_end_date': end_date,
                'interval': interval
            }
    
    @staticmethod
    def validate_symbol(symbol: str, market_type: str) -> bool:
        """
        Verifică dacă un simbol există pe piața specificată
        
        Args:
            symbol: Simbolul de verificat
            market_type: 'stock' sau 'forex'
        
        Returns:
            True dacă simbolul este valid, False altfel
        """
        try:
            if market_type == 'stock':
                # Verifică dacă simbolul este în listă sau încearcă să încarce date
                if symbol.upper() in DataProvider.STOCK_SYMBOLS:
                    return True
                
                # Testează dacă poate încărca date
                ticker = yf.Ticker(symbol.upper())
                info = ticker.info
                return info is not None and len(info) > 0
                
            elif market_type == 'forex':
                # Convertește pair-ul
                yf_symbol = DataProvider._convert_forex_pair(symbol)
                
                # Testează dacă poate încărca date
                ticker = yf.Ticker(yf_symbol)
                hist = ticker.history(period='5d')
                return not hist.empty
                
            return False
            
        except Exception:
            return False
    
    @staticmethod
    def get_available_symbols(market_type: str) -> List[str]:
        """
        Returnează lista de simboluri disponibile pentru un tip de piață
        
        Args:
            market_type: 'stock' sau 'forex'
        
        Returns:
            Lista de simboluri disponibile
        """
        if market_type == 'stock':
            return DataProvider.STOCK_SYMBOLS.copy()
        elif market_type == 'forex':
            return DataProvider.FOREX_PAIRS.copy()
        return []

