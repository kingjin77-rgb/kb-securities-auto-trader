# KB증권 주식 자동매매 시스템

KB증권 Open API를 활용한 Python 기반 주식 자동매매 프로그램입니다.

## 주요 기능

- **자동 매매**: 이동평균(MA), RSI, MACD 전략 기반 자동 매수/매도
- **리스크 관리**: 손절/익절, 종목당 투자 한도, 일일 손실 한도 자동 적용
- **웹 대시보드**: 실시간 보유 종목·손익 현황 (Flask)
- **텔레그램 알림**: 매매 체결 및 일별 손익 요약 알림
- **백테스트**: 과거 데이터로 전략 성과 검증
- **모의투자 지원**: `MODE=paper` 설정으로 실제 주문 없이 테스트

## 빠른 시작

### 1. 의존성 설치

```bash
pip install -r requirements.txt
```

### 2. 환경 변수 설정

```bash
cp .env.example .env
# .env 파일을 열어 KB증권 API 키 및 계좌 정보 입력
```

KB증권 Open API 키는 [KB증권 Open API](https://apiportal.koreainvestment.com/) 에서 발급받으세요.

### 3. 실행

```bash
# 모의투자 모드 (기본)
python main.py

# 실투자 모드
python main.py --mode real

# 대시보드만 실행
python main.py --dashboard-only

# 백테스트
python backtest/backtest.py --ticker 005930 --start 2024-01-01 --end 2024-12-31 --strategy ma
```

### 4. 대시보드

실행 후 브라우저에서 `http://localhost:5000` 접속

## 매매 전략

| 전략 | 설명 | 매수 조건 | 매도 조건 |
|------|------|-----------|-----------|
| `ma` | 이동평균 골든크로스 | 5일 MA > 20일 MA 교차 | 5일 MA < 20일 MA 교차 |
| `rsi` | RSI 과매도/과매수 | RSI < 30 | RSI > 70 |
| `macd` | MACD 시그널 교차 | MACD > Signal 교차 | MACD < Signal 교차 |

## 설정 (`config/settings.py`)

```python
TICKERS = ["005930", "000660", "035420"]  # 삼성전자, SK하이닉스, NAVER
STRATEGY = "ma"          # 사용할 전략
MAX_POSITION_RATIO = 0.1 # 종목당 최대 투자 비율 (10%)
STOP_LOSS = -0.05        # 손절선 (-5%)
TAKE_PROFIT = 0.10       # 익절선 (+10%)
MAX_DAILY_LOSS = -0.03   # 일일 최대 손실 (-3%)
```

## 프로젝트 구조

```
kb-securities-auto-trader/
├── main.py              # 메인 진입점
├── config/settings.py   # 설정
├── api/
│   ├── kb_client.py     # KB증권 REST API 클라이언트
│   └── websocket_feed.py# 실시간 시세
├── strategy/            # 매매 전략
├── trading/             # 주문·포트폴리오·리스크 관리
├── dashboard/           # 웹 대시보드
├── utils/               # 로거·텔레그램 알림
└── backtest/            # 백테스트
```

## 주의사항

- **실투자 전 반드시 모의투자로 충분히 테스트하세요.**
- 이 프로그램은 교육 및 참고 목적으로 제공됩니다. 투자 손실에 대한 책임은 사용자에게 있습니다.
- KB증권 Open API 이용약관을 준수하세요.
