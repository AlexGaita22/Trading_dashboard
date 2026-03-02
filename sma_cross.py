"""
Strategie SMA Crossover
Cumpără când SMA50 traversează peste SMA200 (golden cross)
Vinde când SMA50 traversează sub SMA200 (death cross)
"""
import pandas as pd
import numpy as np
from typing import Dict
from .base import BaseStrategy


class SMACrossStrategy(BaseStrategy):
    """
    Strategie bazată pe crossover între două medii mobile simple (SMA)
    """
    
    def __init__(self, fast_period: int = 50, slow_period: int = 200, **kwargs):
        """
        Inițializează strategia SMA Crossover
        
        Args:
            fast_period: Perioada pentru SMA rapidă (default: 50)
            slow_period: Perioada pentru SMA lentă (default: 200)
        """
        super().__init__(**kwargs)
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.params.update({
            'fast_period': fast_period,
            'slow_period': slow_period
        })
    
    def prepare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculează SMA-urile necesare"""
        df = df.copy()
        df['sma_fast'] = df['close'].rolling(window=self.fast_period).mean()
        df['sma_slow'] = df['close'].rolling(window=self.slow_period).mean()
        return df
    
    def analyze(self, df: pd.DataFrame, current_index: int) -> Dict[str, any]:
        """
        Analizează datele și returnează acțiunea
        
        Golden Cross: SMA50 traversează peste SMA200 → BUY
        Death Cross: SMA50 traversează sub SMA200 → SELL
        """
        # Trebuie să avem suficiente date pentru calcularea SMA-urilor
        if current_index < self.slow_period:
            return {'action': 'hold', 'reason': 'Insufficient data for SMA calculation'}
        
        # Obține valorile curente și anterioare
        current_fast = df.iloc[current_index]['sma_fast']
        current_slow = df.iloc[current_index]['sma_slow']
        prev_fast = df.iloc[current_index - 1]['sma_fast']
        prev_slow = df.iloc[current_index - 1]['sma_slow']
        
        # Verifică dacă există NaN
        if pd.isna(current_fast) or pd.isna(current_slow) or pd.isna(prev_fast) or pd.isna(prev_slow):
            return {'action': 'hold', 'reason': 'SMA values not available'}
        
        # Golden Cross: SMA rapidă traversează peste SMA lentă
        if prev_fast <= prev_slow and current_fast > current_slow:
            return {
                'action': 'buy',
                'reason': f'Golden Cross: SMA{self.fast_period} crossed above SMA{self.slow_period}'
            }
        
        # Death Cross: SMA rapidă traversează sub SMA lentă
        if prev_fast >= prev_slow and current_fast < current_slow:
            return {
                'action': 'sell',
                'reason': f'Death Cross: SMA{self.fast_period} crossed below SMA{self.slow_period}'
            }
        
        return {'action': 'hold', 'reason': 'No crossover signal'}
    
    def get_stop_loss(self, entry_price: float, direction: str) -> float:
        """Stop loss de 3% pentru strategia SMA"""
        if direction == 'long':
            return entry_price * 0.97
        elif direction == 'short':
            return entry_price * 1.03
        return None
    
    def get_take_profit(self, entry_price: float, direction: str) -> float:
        """Take profit de 6% pentru strategia SMA"""
        if direction == 'long':
            return entry_price * 1.06
        elif direction == 'short':
            return entry_price * 0.94
        return None

