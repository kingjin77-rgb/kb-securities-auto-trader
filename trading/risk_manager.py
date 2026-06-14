from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)


class RiskManager:
    def __init__(self):
        self._daily_pnl = 0.0
        self._trading_halted = False

    def update_daily_pnl(self, pnl_rate: float):
        self._daily_pnl = pnl_rate
        if pnl_rate <= settings.MAX_DAILY_LOSS:
            self._trading_halted = True
            logger.warning(f"일일 손실 한도 도달 ({pnl_rate:.2%}) → 자동매매 중지")

    def reset_daily(self):
        self._daily_pnl = 0.0
        self._trading_halted = False

    def is_halted(self) -> bool:
        return self._trading_halted

    def calc_buy_qty(self, cash: float, price: int, total_eval: float) -> int:
        if price <= 0:
            return 0
        max_invest = total_eval * settings.MAX_POSITION_RATIO
        invest = min(cash, max_invest)
        return max(int(invest // price), 0)

    def should_stop_loss(self, avg_price: float, current_price: int) -> bool:
        if avg_price <= 0:
            return False
        rate = (current_price - avg_price) / avg_price
        return rate <= settings.STOP_LOSS

    def should_take_profit(self, avg_price: float, current_price: int) -> bool:
        if avg_price <= 0:
            return False
        rate = (current_price - avg_price) / avg_price
        return rate >= settings.TAKE_PROFIT
