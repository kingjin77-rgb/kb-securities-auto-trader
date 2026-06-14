"""
백테스트 실행기
사용법:
  python backtest/backtest.py --ticker 005930 --start 2024-01-01 --end 2024-12-31 --strategy ma
"""
import argparse
import importlib
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pandas as pd
import FinanceDataReader as fdr
from config import settings

STRATEGY_MAP = {
    "ma": "strategy.moving_average.MovingAverageStrategy",
    "rsi": "strategy.rsi_strategy.RSIStrategy",
    "macd": "strategy.macd_strategy.MACDStrategy",
}


def load_strategy(name: str):
    path, cls = STRATEGY_MAP[name].rsplit(".", 1)
    mod = importlib.import_module(path)
    return getattr(mod, cls)()


def run_backtest(ticker: str, start: str, end: str, strategy_name: str, initial_cash: int = 10_000_000):
    print(f"\n{'='*50}")
    print(f"백테스트: {ticker} | {start} ~ {end} | 전략: {strategy_name.upper()}")
    print(f"초기 자금: {initial_cash:,}원")
    print("="*50)

    df = fdr.DataReader(ticker, start, end)
    if df.empty:
        print("데이터 없음")
        return

    df = df.reset_index()
    df.columns = [c.lower() for c in df.columns]
    if "date" not in df.columns and "index" in df.columns:
        df = df.rename(columns={"index": "date"})
    df["date"] = df["date"].astype(str)

    strategy = load_strategy(strategy_name)

    cash = initial_cash
    qty = 0
    buy_price = 0
    trades = []

    window = max(60, len(df) // 10)

    for i in range(window, len(df)):
        window_df = df.iloc[i - window: i].copy()
        signal = strategy.generate_signal(window_df)
        row = df.iloc[i]
        price = int(row["close"])

        if signal == "buy" and qty == 0 and cash >= price:
            qty = cash // price
            buy_price = price
            cash -= qty * price
            trades.append({"date": row["date"], "side": "buy", "price": price, "qty": qty})

        elif signal == "sell" and qty > 0:
            cash += qty * price
            pnl = (price - buy_price) / buy_price * 100
            trades.append({"date": row["date"], "side": "sell", "price": price, "qty": qty, "pnl": pnl})
            qty = 0
            buy_price = 0

    # 미청산 포지션
    if qty > 0:
        final_price = int(df.iloc[-1]["close"])
        cash += qty * final_price
        pnl = (final_price - buy_price) / buy_price * 100
        trades.append({"date": df.iloc[-1]["date"], "side": "sell(청산)", "price": final_price, "qty": qty, "pnl": pnl})

    total_return = (cash - initial_cash) / initial_cash * 100
    sell_trades = [t for t in trades if "pnl" in t]
    win_trades = [t for t in sell_trades if t["pnl"] > 0]
    win_rate = len(win_trades) / len(sell_trades) * 100 if sell_trades else 0

    print(f"\n총 매매 횟수: {len(sell_trades)}회")
    print(f"승률:         {win_rate:.1f}%")
    print(f"최종 자산:    {cash:,}원")
    print(f"수익률:       {total_return:+.2f}%")
    print()
    for t in trades[:10]:
        pnl_str = f"  수익률: {t['pnl']:+.2f}%" if "pnl" in t else ""
        print(f"  {t['date']} {t['side'].upper():8} {t['qty']:>5}주 @ {t['price']:,}{pnl_str}")
    if len(trades) > 10:
        print(f"  ... 외 {len(trades)-10}건")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="KB증권 자동매매 백테스트")
    parser.add_argument("--ticker", default="005930", help="종목코드 (기본: 005930)")
    parser.add_argument("--start", default="2024-01-01", help="시작일 (YYYY-MM-DD)")
    parser.add_argument("--end", default="2024-12-31", help="종료일 (YYYY-MM-DD)")
    parser.add_argument("--strategy", default="ma", choices=["ma", "rsi", "macd"], help="전략")
    parser.add_argument("--cash", type=int, default=10_000_000, help="초기 자금 (원)")
    args = parser.parse_args()

    run_backtest(args.ticker, args.start, args.end, args.strategy, args.cash)
