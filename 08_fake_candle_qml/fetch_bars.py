"""Download real OHLCV history with tradingview_ws (~/www/tradingview_ws) into data/*.csv.

Run with the tradingview_ws venv (it holds your TradingView session):
    ~/www/tradingview_ws/.venv/bin/python fetch_bars.py
The CSVs are gitignored: TradingView data is for your own research, not redistribution.
"""
import csv
import os
import sys
import threading
from datetime import datetime, timezone

TVWS = os.path.expanduser("~/www/tradingview_ws")
sys.path.insert(0, os.path.join(TVWS, "src"))
import tradingview_ws as td  # noqa: E402

td.load_env() if hasattr(td, "load_env") else None

JOBS = [  # (symbol, market, interval, bars)
    ("AMEX:SPY", "stock", "1D", 5000),
    ("BINANCE:BTCUSDT", "crypto", "1D", 3000),
    ("AMEX:SPY", "stock", "60", 10000),
    ("BINANCE:BTCUSDT", "crypto", "60", 10000),
    ("NASDAQ:QQQ", "stock", "1D", 5000),
    ("AMEX:IWM", "stock", "1D", 5000),
    ("AMEX:GLD", "stock", "1D", 5000),
    ("NASDAQ:TLT", "stock", "1D", 5000),
    ("NASDAQ:AAPL", "stock", "1D", 5000),
    ("NASDAQ:NVDA", "stock", "1D", 5000),
    ("BINANCE:ETHUSDT", "crypto", "1D", 3000),
]
ONLY = sys.argv[1:]  # optional: fetch only these output names, e.g. NASDAQ_QQQ_1D
OUT = os.path.join(os.path.dirname(__file__), "data")


def fetch(symbol, market, interval, n):
    t = td.TradingViewWs(symbol, market, reconnect=False)
    done = threading.Event()
    got = {}

    def cb(bars):
        got["bars"] = list(bars)
        if len(bars) >= n - 5 or len(bars) > 0:
            done.set()

    th = threading.Thread(target=t.realtime_bar_chart, args=(interval, n, cb), daemon=True)
    th.start()
    done.wait(60)
    import time; time.sleep(3)  # let the rest of the history frames land
    t.stop()
    bars = got.get("bars", [])[:-1]  # drop the forming bar
    name = f"{symbol.replace(':', '_')}_{interval}.csv"
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["datetime", "open", "high", "low", "close", "volume"])
        for b in bars:
            w.writerow([datetime.fromtimestamp(b["datetime"], timezone.utc).isoformat(),
                        b["open"], b["high"], b["low"], b["close"], b["volume"]])
    print(f"{name}: {len(bars)} bars, {bars[0]['datetime'] if bars else '-'}")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for job in JOBS:
        if not ONLY or f"{job[0].replace(':', '_')}_{job[2]}" in ONLY:
            fetch(*job)
