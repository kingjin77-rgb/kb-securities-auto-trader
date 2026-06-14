import pandas as pd
from api.kb_client import KBClient
from trading.portfolio import Portfolio
from trading.risk_manager import RiskManager
from utils.logger import get_logger
from utils.notifier import Notifier
from config import settings

logger = get_logger(__name__)

STRATEGY_MAP = {
    "ma": "strategy.moving_average.MovingAverageStrategy",
    "rsi": "strategy.rsi_strategy.RSIStrategy",
    "macd": "strategy.macd_strategy.MACDStrategy",
}


def _load_strategy(name: str):
    module_path, class_name = STRATEGY_MAP[name].rsplit(".", 1)
    import importlib
    module = importlib.import_module(module_path)
    return getattr(module, class_name)()


class OrderManager:
    def __init__(self):
        self.client = KBClient()
        self.portfolio = Portfolio()
        self.risk = RiskManager()
        self.notifier = Notifier()
        self.strategy = _load_strategy(settings.STRATEGY)

    def refresh_balance(self):
        balance = self.client.get_balance()
        self.portfolio.update_from_balance(balance)
        return balance

    def run_cycle(self):
        if self.risk.is_halted():
            logger.info("자동매매 중지 상태 (일일 손실 한도 도달)")
            return

        balance = self.refresh_balance()
        cash = balance["cash"]
        total_eval = balance["total_eval"] or 1

        for ticker in settings.TICKERS:
            self._process_ticker(ticker, cash, total_eval)

    def _process_ticker(self, ticker: str, cash: float, total_eval: float):
        try:
            raw_prices = self.client.get_daily_prices(ticker)
            if not raw_prices:
                return

            prices = pd.DataFrame(raw_prices)
            prices["close"] = prices["close"].astype(float)

            holding = self.portfolio.get_holding(ticker)
            current_price = self.client.get_price(ticker)["price"]

            # 보유 중이면 손절/익절 먼저 확인
            if holding and holding["qty"] > 0:
                avg_price = holding["avg_price"]
                if self.risk.should_stop_loss(avg_price, current_price):
                    self._sell(ticker, holding["qty"], current_price, reason="손절")
                    return
                if self.risk.should_take_profit(avg_price, current_price):
                    self._sell(ticker, holding["qty"], current_price, reason="익절")
                    return

            signal = self.strategy.generate_signal(prices)
            logger.info(f"{ticker} 신호: {signal}")

            if signal == "buy" and not holding:
                qty = self.risk.calc_buy_qty(cash, current_price, total_eval)
                if qty > 0:
                    self._buy(ticker, qty, current_price)

            elif signal == "sell" and holding and holding["qty"] > 0:
                self._sell(ticker, holding["qty"], current_price, reason="전략 매도")

        except Exception as e:
            logger.error(f"{ticker} 처리 오류: {e}")

    def _buy(self, ticker: str, qty: int, price: int):
        result = self.client.place_order(ticker, "buy", qty, price=0)
        if result.get("rt_cd") == "0":
            self.portfolio.record_trade(ticker, "buy", qty, price)
            self.notifier.send(f"✅ 매수 체결: {ticker} {qty}주 @ {price:,}원")

    def _sell(self, ticker: str, qty: int, price: int, reason: str = ""):
        result = self.client.place_order(ticker, "sell", qty, price=0)
        if result.get("rt_cd") == "0":
            self.portfolio.record_trade(ticker, "sell", qty, price)
            self.notifier.send(f"🔴 매도 체결: {ticker} {qty}주 @ {price:,}원 ({reason})")
