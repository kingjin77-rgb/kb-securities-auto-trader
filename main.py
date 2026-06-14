"""
KB증권 주식 자동매매 메인 진입점
사용법:
  python main.py               # 모의투자 모드 (기본)
  python main.py --mode real   # 실투자 모드
  python main.py --dashboard-only  # 대시보드만 실행
"""
import argparse
import os
import time
import schedule
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

from config import settings
from trading.order_manager import OrderManager
from dashboard.app import run_dashboard
from utils.logger import get_logger
from utils.notifier import Notifier

logger = get_logger("main")


def is_market_open() -> bool:
    now = datetime.now()
    if now.weekday() >= 5:  # 주말
        return False
    h, m = now.hour, now.minute
    open_h, open_m = map(int, settings.MARKET_OPEN.split(":"))
    close_h, close_m = map(int, settings.MARKET_CLOSE.split(":"))
    after_open = (h, m) >= (open_h, open_m)
    before_close = (h, m) < (close_h, close_m)
    return after_open and before_close


def main(mode: str = None, dashboard_only: bool = False):
    if mode:
        os.environ["MODE"] = mode
        settings.MODE = mode
        settings.KB_BASE_URL = (
            "https://openapivts.koreainvestment.com:29443"
            if mode == "paper"
            else "https://openapi.koreainvestment.com:9443"
        )

    logger.info(f"KB증권 자동매매 시작 | 모드: {settings.MODE.upper()} | 전략: {settings.STRATEGY.upper()}")
    logger.info(f"대상 종목: {', '.join(settings.TICKERS)}")

    manager = OrderManager()
    notifier = Notifier()

    run_dashboard(manager)

    if dashboard_only:
        logger.info("대시보드 전용 모드로 실행 중...")
        while True:
            time.sleep(60)
        return

    def trading_job():
        if is_market_open():
            logger.info("매매 사이클 실행")
            manager.run_cycle()
        else:
            logger.debug("장 외 시간 - 매매 건너뜀")

    def daily_close_job():
        balance = manager.refresh_balance()
        trades = manager.portfolio.get_trades_today()
        logger.info(f"장 마감: 오늘 매매 {len(trades)}건")
        notifier.send_daily_summary(trades, 0.0)
        manager.risk.reset_daily()

    schedule.every(settings.CHECK_INTERVAL_SECONDS).seconds.do(trading_job)
    schedule.every().day.at(settings.MARKET_CLOSE).do(daily_close_job)

    logger.info(f"스케줄러 시작 (매 {settings.CHECK_INTERVAL_SECONDS}초 실행)")
    try:
        while True:
            schedule.run_pending()
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("사용자 종료 요청")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="KB증권 자동매매")
    parser.add_argument("--mode", choices=["paper", "real"], default=None, help="거래 모드")
    parser.add_argument("--dashboard-only", action="store_true", help="대시보드만 실행")
    args = parser.parse_args()
    main(mode=args.mode, dashboard_only=args.dashboard_only)
