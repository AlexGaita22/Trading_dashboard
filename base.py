"""
Clasa de bază pentru strategii de trading
Toate strategiile trebuie să moștenească din această clasă
"""
import pandas as pd
from abc import ABC, abstractmethod
from typing import Dict, Optional


class BaseStrategy(ABC):
    """
    Clasă abstractă de bază pentru strategii de trading
    
    Fiecare strategie trebuie să implementeze:
    - analyze(): Analizează datele și returnează acțiunea (buy/sell/hold)
    - get_stop_loss(): Calculează prețul stop loss
    - get_take_profit(): Calculează prețul take profit
    """
    
    def __init__(self, **params):
        """
        Inițializează strategia cu parametri opționali
        
        Args:
            **params: Parametri specifici strategiei
        """
        self.params = params
        self.name = self.__class__.__name__
    
    @abstractmethod
    def analyze(self, df: pd.DataFrame, current_index: int) -> Dict[str, any]:
        """
        Analizează datele până la indexul curent și returnează acțiunea
        
        Args:
            df: DataFrame cu datele istorice (trebuie să aibă coloane: open, high, low, close, volume)
            current_index: Indexul curent în DataFrame (0-based)
        
        Returns:
            Dict cu:
                - 'action': 'buy', 'sell', sau 'hold'
                - 'reason': Descrierea motivului acțiunii
                - 'confidence': (opțional) Nivel de încredere 0-1
        """
        pass
    
    def get_stop_loss(self, entry_price: float, direction: str) -> Optional[float]:
        """
        Calculează prețul stop loss pentru o poziție
        
        Args:
            entry_price: Prețul de intrare
            direction: 'long' sau 'short'
        
        Returns:
            Prețul stop loss sau None dacă nu se folosește stop loss
        """
        # Implementare default: 2% stop loss
        if direction == 'long':
            return entry_price * 0.98  # 2% sub entry
        elif direction == 'short':
            return entry_price * 1.02  # 2% peste entry
        return None
    
    def get_take_profit(self, entry_price: float, direction: str) -> Optional[float]:
        """
        Calculează prețul take profit pentru o poziție
        
        Args:
            entry_price: Prețul de intrare
            direction: 'long' sau 'short'
        
        Returns:
            Prețul take profit sau None dacă nu se folosește take profit
        """
        # Implementare default: 4% take profit
        if direction == 'long':
            return entry_price * 1.04  # 4% peste entry
        elif direction == 'short':
            return entry_price * 0.96  # 4% sub entry
        return None
    
    def prepare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Pregătește datele pentru analiză (calcul indicatori etc.)
        Poate fi suprascrisă de strategii pentru a calcula indicatori personalizați
        
        Args:
            df: DataFrame cu datele brute
        
        Returns:
            DataFrame cu datele pregătite (cu indicatori adăugați)
        """
        return df.copy()
    
    def get_params(self) -> Dict:
        """Returnează parametrii strategiei"""
        return self.params
    
    def set_params(self, **params):
        """Setează parametrii strategiei"""
        self.params.update(params)

