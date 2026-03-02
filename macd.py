"""
Strategie MACD (Moving Average Convergence Divergence)
Cumpără când linia MACD traversează peste linia Signal (bullish crossover)
Vinde când linia MACD traversează sub linia Signal (bearish crossover)
"""
import pandas as pd
import numpy as np
from typing import Dict
from .base import BaseStrategy


class MACDStrategy(BaseStrategy):
    """
    Strategie bazată pe indicatorul MACD
    """
    
    def __init__(self, fast_period: int = 12, slow_period: int = 26, signal_period: int = 9, **kwargs):
        """
        Inițializează strategia MACD
        
        Args:
            fast_period: Perioada pentru EMA rapidă (default: 12)
            slow_period: Perioada pentru EMA lentă (default: 26)
            signal_period: Perioada pentru linia Signal (default: 9)
        """
        super().__init__(**kwargs)
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.signal_period = signal_period
        self.params.update({
            'fast_period': fast_period,
            'slow_period': slow_period,
            'signal_period': signal_period
        })
    
    def _calculate_ema(self, prices: pd.Series, period: int) -> pd.Series:
        """Calculează EMA (Exponential Moving Average)"""
        return prices.ewm(span=period, adjust=False).mean()
    
    def _calculate_macd(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculează MACD, Signal și Histogram"""
        df = df.copy()
        
        # Calculează EMA rapidă și lentă
        ema_fast = self._calculate_ema(df['close'], self.fast_period)
        ema_slow = self._calculate_ema(df['close'], self.slow_period)
        
        # MACD = EMA rapidă - EMA lentă
        df['macd'] = ema_fast - ema_slow
        
        # Signal = EMA a liniei MACD
        df['signal'] = self._calculate_ema(df['macd'], self.signal_period)
        
        # Histogram = MACD - Signal
        df['histogram'] = df['macd'] - df['signal']
        
        return df
    
    def prepare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculează MACD și componentele sale"""
        return self._calculate_macd(df)
    
    def analyze(self, df: pd.DataFrame, current_index: int) -> Dict[str, any]:
        """
        Analizează datele și returnează acțiunea
        
        Bullish Crossover: MACD traversează peste Signal → BUY
        Bearish Crossover: MACD traversează sub Signal → SELL
        """
        # Trebuie să avem suficiente date
        min_period = max(self.slow_period, self.signal_period) + 5
        if current_index < min_period:
            return {'action': 'hold', 'reason': 'Insufficient data for MACD calculation'}
        
        # Obține valorile curente și anterioare
        current_macd = df.iloc[current_index]['macd']
        current_signal = df.iloc[current_index]['signal']
        prev_macd = df.iloc[current_index - 1]['macd']
        prev_signal = df.iloc[current_index - 1]['signal']
        
        # Verifică dacă există NaN
        if pd.isna(current_macd) or pd.isna(current_signal) or pd.isna(prev_macd) or pd.isna(prev_signal):
            return {'action': 'hold', 'reason': 'MACD values not available'}
        
        # Bullish Crossover: MACD traversează peste Signal
        if prev_macd <= prev_signal and current_macd > current_signal:
            return {
                'action': 'buy',
                'reason': f'Bullish MACD crossover: MACD ({current_macd:.4f}) crossed above Signal ({current_signal:.4f})'
            }
        
        # Bearish Crossover: MACD traversează sub Signal
        if prev_macd >= prev_signal and current_macd < current_signal:
            return {
                'action': 'sell',
                'reason': f'Bearish MACD crossover: MACD ({current_macd:.4f}) crossed below Signal ({current_signal:.4f})'
            }
        
        return {'action': 'hold', 'reason': 'No MACD crossover signal'}
    
    def get_stop_loss(self, entry_price: float, direction: str) -> float:
        """Stop loss de 2% pentru strategia MACD"""
        if direction == 'long':
            return entry_price * 0.98
        elif direction == 'short':
            return entry_price * 1.02
        return None
    
    def get_take_profit(self, entry_price: float, direction: str) -> float:
        """Take profit de 4% pentru strategia MACD"""
        if direction == 'long':
            return entry_price * 1.04
        elif direction == 'short':
            return entry_price * 0.96
        return None

