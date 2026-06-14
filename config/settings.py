import os
from dotenv import load_dotenv

load_dotenv()

# KB증권 API
KB_APP_KEY = os.getenv("KB_APP_KEY", "")
KB_APP_SECRET = os.getenv("KB_APP_SECRET", "")
KB_ACCOUNT_NO = os.getenv("KB_ACCOUNT_NO", "")
KB_ACCOUNT_CODE = os.getenv("KB_ACCOUNT_CODE", "01")

MODE = os.getenv("MODE", "paper")  # paper | real

KB_BASE_URL = (
    "https://openapivts.koreainvestment.com:29443"
    if MODE == "paper"
    else "https://openapi.koreainvestment.com:9443"
)

# 텔레그램
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# 대시보드
DASHBOARD_PORT = int(os.getenv("DASHBOARD_PORT", "5000"))

# 매매 대상 종목
TICKERS = ["005930", "000660", "035420"]  # 삼성전자, SK하이닉스, NAVER

# 전략: ma | rsi | macd
STRATEGY = "ma"

# 리스크 파라미터
MAX_POSITION_RATIO = 0.10   # 종목당 최대 투자 비율
STOP_LOSS = -0.05           # 손절선
TAKE_PROFIT = 0.10          # 익절선
MAX_DAILY_LOSS = -0.03      # 일일 최대 손실 한도

# 이동평균 파라미터
MA_SHORT = 5
MA_LONG = 20

# RSI 파라미터
RSI_PERIOD = 14
RSI_OVERSOLD = 30
RSI_OVERBOUGHT = 70

# MACD 파라미터
MACD_FAST = 12
MACD_SLOW = 26
MACD_SIGNAL = 9

# 스케줄 (24시간 형식)
MARKET_OPEN = "09:00"
MARKET_CLOSE = "15:30"
CHECK_INTERVAL_SECONDS = 60   # 전략 실행 주기 (초)
