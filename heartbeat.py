"""
Heartbeat Strategy - Test Strategy pentru validare
Garantează trade-uri periodice fără indicatori
"""
import pandas as pd
from typing import Dict
from .base import BaseStrategy


class HeartbeatStrategy(BaseStrategy):
    """
    Strategie simplă de test care garantează trade-uri periodice
    """
    
    def __init__(self, buy_every: int = 20, hold_bars: int = 10, **kwargs):
        """
        Inițializează strategia Heartbeat
        
        Args:
            buy_every: Câte bare între cumpărări (default: 20)
            hold_bars: Câte bare se ține poziția (default: 10)
        """
        super().__init__(**kwargs)
        self.buy_every = buy_every
        self.hold_bars = hold_bars
        self.params.update({
            'buy_every': buy_every,
            'hold_bars': hold_bars
        })
    
    def prepare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Nu necesită indicatori"""
        return df.copy()
    
    def analyze(self, df: pd.DataFrame, current_index: int) -> Dict[str, any]:
        """
        Analizează datele și returnează acțiunea
        
        - Dacă current_index < 1 -> hold
        - Dacă current_index % buy_every == 0 -> buy
        - Dacă current_index % buy_every == hold_bars -> sell
        """
        # Trebuie să avem cel puțin 1 bar anterior
        if current_index < 1:
            return {'action': 'hold', 'reason': 'Insufficient data'}
        
        # Calculează poziția în ciclul buy_every
        cycle_position = current_index % self.buy_every
        
        # Buy când începe un nou ciclu
        if cycle_position == 0:
            return {
                'action': 'buy',
                'reason': f'Heartbeat buy signal (cycle position: {cycle_position}, index: {current_index})'
            }
        
        # Sell după hold_bars
        if cycle_position == self.hold_bars:
            return {
                'action': 'sell',
                'reason': f'Heartbeat sell signal (hold bars reached: {self.hold_bars}, index: {current_index})'
            }
        
        return {'action': 'hold', 'reason': f'Waiting in cycle (position: {cycle_position})'}

