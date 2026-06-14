import pandas as pd
from config import settings
from strategy.base_strategy import BaseStrategy


class RSIStrategy(BaseStrategy):
    def __init__(self):
        super().__init__({
            "period": settings.RSI_PERIOD,
            "oversold": settings.RSI_OVERSOLD,
            "overbought": settings.RSI_OVERBOUGHT,
        })

    def _calc_rsi(self, series: pd.Series, period: int) -> pd.Series:
        delta = series.diff()
        gain = delta.clip(lower=0).rolling(period).mean()
        loss = (-delta.clip(upper=0)).rolling(period).mean()
        rs = gain / loss.replace(0, float("nan"))
        return 100 - (100 / (1 + rs))

    def generate_signal(self, prices: pd.DataFrame) -> str:
        period = self.params["period"]
        if not self._validate(prices, min_rows=period + 2):
            return "hold"

        df = prices.copy().sort_values("date")
        df["rsi"] = self._calc_rsi(df["close"], period)

        prev_rsi = df.iloc[-2]["rsi"]
        curr_rsi = df.iloc[-1]["rsi"]

        if prev_rsi < self.params["oversold"] and curr_rsi >= self.params["oversold"]:
            return "buy"
        if prev_rsi > self.params["overbought"] and curr_rsi <= self.params["overbought"]:
            return "sell"
        return "hold"
