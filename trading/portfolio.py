from datetime import datetime
from utils.logger import get_logger

logger = get_logger(__name__)


class Portfolio:
    def __init__(self):
        self._holdings: dict[str, dict] = {}
        self._trade_history: list[dict] = []

    def update_from_balance(self, balance: dict):
        self._holdings = {
            h["ticker"]: h for h in balance.get("holdings", [])
        }

    def get_holding(self, ticker: str) -> dict | None:
        return self._holdings.get(ticker)

    def record_trade(self, ticker: str, side: str, qty: int, price: int):
        self._trade_history.append({
            "time": datetime.now().isoformat(),
            "ticker": ticker,
            "side": side,
            "qty": qty,
            "price": price,
            "amount": qty * price,
        })
        logger.info(f"매매 기록: {side.upper()} {ticker} {qty}주 @ {price:,}원")

    def get_trades_today(self) -> list[dict]:
        today = datetime.now().date().isoformat()
        return [t for t in self._trade_history if t["time"].startswith(today)]

    def summary(self) -> dict:
        return {
            "holdings": list(self._holdings.values()),
            "trades_today": self.get_trades_today(),
        }
