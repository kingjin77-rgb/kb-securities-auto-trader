import pandas as pd
from config import settings
from strategy.base_strategy import BaseStrategy


class MACDStrategy(BaseStrategy):
    def __init__(self):
        super().__init__({
            "fast": settings.MACD_FAST,
            "slow": settings.MACD_SLOW,
            "signal": settings.MACD_SIGNAL,
        })

    def generate_signal(self, prices: pd.DataFrame) -> str:
        fast = self.params["fast"]
        slow = self.params["slow"]
        sig = self.params["signal"]

        if not self._validate(prices, min_rows=slow + sig + 2):
            return "hold"

        df = prices.copy().sort_values("date")
        ema_fast = df["close"].ewm(span=fast, adjust=False).mean()
        ema_slow = df["close"].ewm(span=slow, adjust=False).mean()
        df["macd"] = ema_fast - ema_slow
        df["signal_line"] = df["macd"].ewm(span=sig, adjust=False).mean()

        prev = df.iloc[-2]
        curr = df.iloc[-1]

        if prev["macd"] <= prev["signal_line"] and curr["macd"] > curr["signal_line"]:
            return "buy"
        if prev["macd"] >= prev["signal_line"] and curr["macd"] < curr["signal_line"]:
            return "sell"
        return "hold"
