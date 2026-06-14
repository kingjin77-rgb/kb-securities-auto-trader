import time
import requests
from datetime import datetime, timedelta
from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)

TOKEN_EXPIRY_BUFFER = 300  # 만료 5분 전 갱신


class KBClient:
    def __init__(self):
        self.base_url = settings.KB_BASE_URL
        self.app_key = settings.KB_APP_KEY
        self.app_secret = settings.KB_APP_SECRET
        self.account_no = settings.KB_ACCOUNT_NO
        self.account_code = settings.KB_ACCOUNT_CODE
        self._token = None
        self._token_expires_at = None
        self._last_request_time = 0
        self._rate_limit_interval = 0.2  # 초당 5회 제한

    def _get_token(self) -> str:
        now = datetime.now()
        if self._token and self._token_expires_at and now < self._token_expires_at:
            return self._token

        url = f"{self.base_url}/oauth2/tokenP"
        payload = {
            "grant_type": "client_credentials",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
        }
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        self._token = data["access_token"]
        expires_in = int(data.get("expires_in", 86400))
        self._token_expires_at = now + timedelta(seconds=expires_in - TOKEN_EXPIRY_BUFFER)
        logger.info("액세스 토큰 발급 완료")
        return self._token

    def _rate_limit(self):
        elapsed = time.time() - self._last_request_time
        if elapsed < self._rate_limit_interval:
            time.sleep(self._rate_limit_interval - elapsed)
        self._last_request_time = time.time()

    def _headers(self, tr_id: str) -> dict:
        return {
            "content-type": "application/json",
            "authorization": f"Bearer {self._get_token()}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "tr_id": tr_id,
            "custtype": "P",
        }

    def get_price(self, ticker: str) -> dict:
        self._rate_limit()
        url = f"{self.base_url}/uapi/domestic-stock/v1/quotations/inquire-price"
        params = {"fid_cond_mrkt_div_code": "J", "fid_input_iscd": ticker}
        resp = requests.get(url, headers=self._headers("FHKST01010100"), params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        output = data.get("output", {})
        return {
            "ticker": ticker,
            "price": int(output.get("stck_prpr", 0)),
            "change_rate": float(output.get("prdy_ctrt", 0)),
            "volume": int(output.get("acml_vol", 0)),
        }

    def get_daily_prices(self, ticker: str, period: int = 60) -> list[dict]:
        self._rate_limit()
        url = f"{self.base_url}/uapi/domestic-stock/v1/quotations/inquire-daily-price"
        params = {
            "fid_cond_mrkt_div_code": "J",
            "fid_input_iscd": ticker,
            "fid_period_div_code": "D",
            "fid_org_adj_prc": "0",
        }
        resp = requests.get(url, headers=self._headers("FHKST01010400"), params=params, timeout=10)
        resp.raise_for_status()
        output = resp.json().get("output2", [])
        return [
            {
                "date": row.get("stck_bsop_date", ""),
                "close": int(row.get("stck_clpr", 0)),
                "open": int(row.get("stck_oprc", 0)),
                "high": int(row.get("stck_hgpr", 0)),
                "low": int(row.get("stck_lwpr", 0)),
                "volume": int(row.get("acml_vol", 0)),
            }
            for row in output[:period]
        ]

    def get_balance(self) -> dict:
        self._rate_limit()
        url = f"{self.base_url}/uapi/domestic-stock/v1/trading/inquire-balance"
        params = {
            "CANO": self.account_no,
            "ACNT_PRDT_CD": self.account_code,
            "AFHR_FLPR_YN": "N",
            "OFL_YN": "",
            "INQR_DVSN": "02",
            "UNPR_DVSN": "01",
            "FUND_STTL_ICLD_YN": "N",
            "FNCG_AMT_AUTO_RDPT_YN": "N",
            "PRCS_DVSN": "01",
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": "",
        }
        tr_id = "VTTC8434R" if settings.MODE == "paper" else "TTTC8434R"
        resp = requests.get(url, headers=self._headers(tr_id), params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        output2 = data.get("output2", [{}])[0]
        holdings = [
            {
                "ticker": h.get("pdno", ""),
                "name": h.get("prdt_name", ""),
                "qty": int(h.get("hldg_qty", 0)),
                "avg_price": float(h.get("pchs_avg_pric", 0)),
                "current_price": int(h.get("prpr", 0)),
                "profit_loss": float(h.get("evlu_pfls_rt", 0)),
            }
            for h in data.get("output1", [])
        ]
        return {
            "cash": int(output2.get("nass_amt", 0)),
            "total_eval": int(output2.get("tot_evlu_amt", 0)),
            "holdings": holdings,
        }

    def place_order(self, ticker: str, side: str, qty: int, price: int = 0) -> dict:
        """
        side: 'buy' | 'sell'
        price: 0 이면 시장가
        """
        if settings.MODE == "paper":
            logger.info(f"[모의] {side.upper()} {ticker} {qty}주 @ {'시장가' if price == 0 else price}")
            return {"rt_cd": "0", "msg1": "모의 주문 완료", "ticker": ticker, "side": side, "qty": qty}

        self._rate_limit()
        url = f"{self.base_url}/uapi/domestic-stock/v1/trading/order-cash"
        ord_dvsn = "01" if price == 0 else "00"
        tr_id = "TTTC0802U" if side == "buy" else "TTTC0801U"
        payload = {
            "CANO": self.account_no,
            "ACNT_PRDT_CD": self.account_code,
            "PDNO": ticker,
            "ORD_DVSN": ord_dvsn,
            "ORD_QTY": str(qty),
            "ORD_UNPR": str(price),
        }
        resp = requests.post(url, headers=self._headers(tr_id), json=payload, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        logger.info(f"주문 결과: {data.get('msg1')} | {ticker} {side} {qty}주")
        return data
