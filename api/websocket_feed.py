import json
import threading
import websocket
from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)

WS_URL = (
    "ws://ops.koreainvestment.com:21000"
    if settings.MODE == "paper"
    else "ws://ops.koreainvestment.com:21000"
)


class RealtimeFeed:
    def __init__(self, on_tick=None):
        self._on_tick = on_tick or (lambda data: None)
        self._ws = None
        self._thread = None
        self._subscribed = set()

    def subscribe(self, tickers: list[str]):
        self._subscribed.update(tickers)
        if self._ws and self._ws.sock and self._ws.sock.connected:
            for ticker in tickers:
                self._send_subscribe(ticker)

    def _send_subscribe(self, ticker: str):
        msg = {
            "header": {
                "approval_key": settings.KB_APP_KEY,
                "custtype": "P",
                "tr_type": "1",
                "content-type": "utf-8",
            },
            "body": {
                "input": {
                    "tr_id": "H0STCNT0",
                    "tr_key": ticker,
                }
            },
        }
        self._ws.send(json.dumps(msg))

    def _on_message(self, ws, message):
        try:
            if message.startswith("{"):
                return
            parts = message.split("^")
            if len(parts) < 13:
                return
            ticker = parts[0].split("|")[-1] if "|" in parts[0] else parts[0]
            tick = {
                "ticker": ticker,
                "price": int(parts[2]),
                "volume": int(parts[9]),
                "time": parts[1],
            }
            self._on_tick(tick)
        except Exception as e:
            logger.debug(f"tick 파싱 오류: {e}")

    def _on_open(self, ws):
        logger.info("WebSocket 연결됨")
        for ticker in self._subscribed:
            self._send_subscribe(ticker)

    def _on_error(self, ws, error):
        logger.warning(f"WebSocket 오류: {error}")

    def _on_close(self, ws, code, msg):
        logger.info("WebSocket 연결 종료")

    def start(self):
        self._ws = websocket.WebSocketApp(
            WS_URL,
            on_open=self._on_open,
            on_message=self._on_message,
            on_error=self._on_error,
            on_close=self._on_close,
        )
        self._thread = threading.Thread(target=self._ws.run_forever, daemon=True)
        self._thread.start()
        logger.info("실시간 시세 피드 시작")

    def stop(self):
        if self._ws:
            self._ws.close()
