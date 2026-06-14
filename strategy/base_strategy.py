from abc import ABC, abstractmethod
import pandas as pd


class BaseStrategy(ABC):
    def __init__(self, params: dict = None):
        self.params = params or {}

    @abstractmethod
    def generate_signal(self, prices: pd.DataFrame) -> str:
        """
        prices: DataFrame with columns [date, close, open, high, low, volume]
        returns: 'buy' | 'sell' | 'hold'
        """

    def _validate(self, prices: pd.DataFrame, min_rows: int = 30) -> bool:
        return prices is not None and len(prices) >= min_rows
