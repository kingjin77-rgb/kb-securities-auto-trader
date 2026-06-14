import requests
from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)


class Notifier:
    def __init__(self):
        self._token = settings.TELEGRAM_BOT_TOKEN
        self._chat_id = settings.TELEGRAM_CHAT_ID

    def send(self, message: str):
        if not self._token or not self._chat_id:
            logger.debug(f"[알림 스킵] {message}")
            return
        try:
            url = f"https://api.telegram.org/bot{self._token}/sendMessage"
            payload = {"chat_id": self._chat_id, "text": message, "parse_mode": "HTML"}
            resp = requests.post(url, json=payload, timeout=5)
            resp.raise_for_status()
        except Exception as e:
            logger.warning(f"텔레그램 알림 실패: {e}")

    def send_daily_summary(self, trades: list[dict], total_pnl: float):
        if not trades:
            message = "📊 오늘의 매매 내역이 없습니다."
        else:
            lines = [f"📊 <b>오늘의 매매 요약</b> (총 {len(trades)}건)", ""]
            for t in trades:
                icon = "✅" if t["side"] == "buy" else "🔴"
                lines.append(f"{icon} {t['ticker']} {t['side'].upper()} {t['qty']}주 @ {t['price']:,}원")
            lines.append(f"\n💰 일일 손익: {total_pnl:+.2%}")
            message = "\n".join(lines)
        self.send(message)
