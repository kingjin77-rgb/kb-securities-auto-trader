import pandas as pd
from config import settings
from strategy.base_strategy import BaseStrategy


class MovingAverageStrategy(BaseStrategy):
    def __init__(self):
        super().__init__({
            "short": settings.MA_SHORT,
            "long": settings.MA_LONG,
        })

    def generate_signal(self, prices: pd.DataFrame) -> str:
        short = self.params["short"]
        long = self.params["long"]

        if not self._validate(prices, min_rows=long + 2):
            return "hold"

        df = prices.copy().sort_values("date")
        df["ma_short"] = df["close"].rolling(short).mean()
        df["ma_long"] = df["close"].rolling(long).mean()

        prev = df.iloc[-2]
        curr = df.iloc[-1]

        # 골든크로스: 단기 MA가 장기 MA를 상향 돌파
        if prev["ma_short"] <= prev["ma_long"] and curr["ma_short"] > curr["ma_long"]:
            return "buy"
        # 데드크로스: 단기 MA가 장기 MA를 하향 돌파
        if prev["ma_short"] >= prev["ma_long"] and curr["ma_short"] < curr["ma_long"]:
            return "sell"
        return "hold"
