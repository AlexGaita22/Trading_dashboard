"""
Strategie RSI (Relative Strength Index)
Cumpără când RSI < 30 (oversold)
Vinde când RSI > 70 (overbought)
"""
import pandas as pd
import numpy as np
from typing import Dict
from .base import BaseStrategy


class RSIStrategy(BaseStrategy):
    """
    Strategie bazată pe indicatorul RSI
    """
    
    def __init__(self, period: int = 14, oversold: float = 30.0, overbought: float = 70.0, **kwargs):
        """
        Inițializează strategia RSI
        
        Args:
            period: Perioada pentru calculul RSI (default: 14)
            oversold: Nivel RSI pentru oversold (default: 30)
            overbought: Nivel RSI pentru overbought (default: 70)
        """
        super().__init__(**kwargs)
        self.period = period
        self.oversold = oversold
        self.overbought = overbought
        self.params.update({
            'period': period,
            'oversold': oversold,
            'overbought': overbought
        })
    
    def _calculate_rsi(self, prices: pd.Series, period: int) -> pd.Series:
        """Calculează RSI"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def prepare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculează RSI"""
        df = df.copy()
        df['rsi'] = self._calculate_rsi(df['close'], self.period)
        return df
    
    def analyze(self, df: pd.DataFrame, current_index: int) -> Dict[str, any]:
        """
        Analizează datele și returnează acțiunea
        
        RSI < oversold → BUY (oversold, preț probabil să crească)
        RSI > overbought → SELL (overbought, preț probabil să scadă)
        """
        # Trebuie să avem suficiente date
        if current_index < self.period:
            return {'action': 'hold', 'reason': 'Insufficient data for RSI calculation'}
        
        current_rsi = df.iloc[current_index]['rsi']
        prev_rsi = df.iloc[current_index - 1]['rsi'] if current_index > 0 else None
        
        # Verifică dacă există NaN
        if pd.isna(current_rsi):
            return {'action': 'hold', 'reason': 'RSI value not available'}
        
        # Oversold: RSI a scăzut sub pragul de oversold
        if current_rsi < self.oversold and (prev_rsi is None or prev_rsi >= self.oversold):
            return {
                'action': 'buy',
                'reason': f'RSI oversold: {current_rsi:.2f} < {self.oversold}'
            }
        
        # Overbought: RSI a crescut peste pragul de overbought
        if current_rsi > self.overbought and (prev_rsi is None or prev_rsi <= self.overbought):
            return {
                'action': 'sell',
                'reason': f'RSI overbought: {current_rsi:.2f} > {self.overbought}'
            }
        
        return {'action': 'hold', 'reason': f'RSI neutral: {current_rsi:.2f}'}
    
    def get_stop_loss(self, entry_price: float, direction: str) -> float:
        """Stop loss de 2.5% pentru strategia RSI"""
        if direction == 'long':
            return entry_price * 0.975
        elif direction == 'short':
            return entry_price * 1.025
        return None
    
    def get_take_profit(self, entry_price: float, direction: str) -> float:
        """Take profit de 5% pentru strategia RSI"""
        if direction == 'long':
            return entry_price * 1.05
        elif direction == 'short':
            return entry_price * 0.95
        return None

