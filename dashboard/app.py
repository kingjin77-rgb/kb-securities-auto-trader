import threading
from flask import Flask, jsonify, render_template
from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)

app = Flask(__name__)
_order_manager = None


def init_app(order_manager):
    global _order_manager
    _order_manager = order_manager


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def api_status():
    if _order_manager is None:
        return jsonify({"error": "초기화 중"}), 503

    try:
        balance = _order_manager.refresh_balance()
        summary = _order_manager.portfolio.summary()
        return jsonify({
            "mode": settings.MODE,
            "strategy": settings.STRATEGY,
            "cash": balance["cash"],
            "total_eval": balance["total_eval"],
            "halted": _order_manager.risk.is_halted(),
            "holdings": summary["holdings"],
            "trades_today": summary["trades_today"],
        })
    except Exception as e:
        logger.error(f"API 오류: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/toggle", methods=["POST"])
def api_toggle():
    if _order_manager is None:
        return jsonify({"error": "초기화 중"}), 503
    if _order_manager.risk.is_halted():
        _order_manager.risk.reset_daily()
        return jsonify({"halted": False})
    _order_manager.risk._trading_halted = True
    return jsonify({"halted": True})


def run_dashboard(order_manager, port: int = None):
    init_app(order_manager)
    port = port or settings.DASHBOARD_PORT
    t = threading.Thread(
        target=lambda: app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False),
        daemon=True,
    )
    t.start()
    logger.info(f"대시보드 실행: http://localhost:{port}")
