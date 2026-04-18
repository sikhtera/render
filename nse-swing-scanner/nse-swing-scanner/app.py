"""
NSE Swing Trading Scanner — Sahil Rohmetra Strategy Engine
=============================================================
Strategy: Trend-following with EMA stack + RSI momentum filter + Volume confirmation
- Primary trend: 20 EMA > 50 EMA > 200 EMA (bullish structure)
- Momentum: RSI(14) between 50–65 (momentum zone, not overbought)
- Entry trigger: Price pullback to 20 EMA + RSI recovering from 40-55
- Volume confirmation: Current volume > 1.2x 20-day avg volume
- MACD confirmation: MACD line above signal, histogram turning positive
- Risk: SL = recent swing low or 1.5% below 20 EMA (whichever is smaller)
- Target: Previous swing high (R:R min 1.5:1)
"""

from flask import Flask, render_template, jsonify, request
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
import threading
import time
import os

app = Flask(__name__)

# ─── NSE Stock Universe ───────────────────────────────────────────────────────

FNO_STOCKS = [
    "RELIANCE", "TCS", "HDFCBANK", "INFY", "ICICIBANK", "KOTAKBANK", "HINDUNILVR",
    "AXISBANK", "SBIN", "BAJFINANCE", "BHARTIARTL", "MARUTI", "ITC", "ASIANPAINT",
    "WIPRO", "HCLTECH", "ULTRACEMCO", "TITAN", "NESTLEIND", "POWERGRID",
    "NTPC", "SUNPHARMA", "ONGC", "TATAMOTORS", "TATASTEEL", "JSWSTEEL",
    "ADANIENT", "ADANIPORTS", "COALINDIA", "BPCL", "GRASIM", "HEROMOTOCO",
    "DIVISLAB", "DRREDDY", "CIPLA", "APOLLOHOSP", "TECHM", "LTIM",
    "INDUSINDBK", "BAJAJFINSV", "SHRIRAMFIN", "SBILIFE", "HDFCLIFE",
    "PIDILITIND", "BERGEPAINT", "MCDOWELL-N", "HAVELLS", "DABUR", "MARICO",
    "BALKRISIND", "BANDHANBNK", "FEDERALBNK", "PNB", "CANBK", "UNIONBANK",
    "TATACONSUM", "BRITANNIA", "GODREJCP", "COLPAL", "EMAMILTD",
    "AUROPHARMA", "TORNTPHARM", "BIOCON", "LUPIN", "ALKEM", "ABBOTINDIA",
    "VOLTAS", "WHIRLPOOL", "CROMPTON", "POLYCAB", "SIEMENS", "ABB",
    "CUMMINSIND", "THERMAX", "BHEL", "L&TFH", "MFSL", "ICICIGI", "NAUKRI",
    "ZOMATO", "PAYTM", "DMART", "TRENT", "VEDL", "HINDALCO", "NMDC",
    "SAIL", "JINDALSTEL", "APLAPOLLO", "RAMCOCEM", "AMBUJACEM", "ACC",
    "DLF", "GODREJPROP", "OBEROIRLTY", "PRESTIGE", "BRIGADE"
]

MIDCAP_STOCKS = [
    "PERSISTENT", "COFORGE", "MPHASIS", "LTTS", "KPITTECH", "TATAELXSI",
    "ZYDUSLIFE", "IPCALAB", "NATCOPHARM", "GRANULES", "SUVEN", "JBCHEPHARM",
    "KANSAINER", "INDIAMART", "JUSTDIAL", "IRCTC", "RVNL", "IRFC",
    "HUDCO", "RECLTD", "PFC", "NHPC", "SJVN", "CESC", "TORNTPOWER",
    "ADANIGREEN", "ADANITRANS", "TATAPOWER", "JSW ENERGY", "SUZLON",
    "KAJARIACER", "AIAENG", "GRINDWELL", "TIMKEN", "SCHAEFFLER",
    "RELAXO", "BATAIND", "VMART", "METROPOLIS", "LALPATHLAB", "THYROCARE",
    "ASHOKLEY", "ESCORTS", "TIINDIA", "MOTHERSON", "APOLLOTYRE",
    "MRF", "CEAT", "BALKRISHNA", "VARROC", "ENDURANCE", "SUPRAJIT",
    "RATNAMANI", "WELSPUNIND", "HIKAL", "FINEORG", "NOCIL",
    "SUNDRAMBRAK", "ELGIEQUIP", "GREAVESCOT", "BLUESTAR", "SYMPHONY",
    "IIFL", "MUTHOOTFIN", "CHOLAFIN", "MANAPPURAM", "SUNTV", "PVRINOX",
    "ZEEL", "NETWORK18", "TV18BRDCST", "OBEROIRLTY", "SOBHA", "MAHLIFE",
    "CANFINHOME", "APTUS", "AAVAS", "HOMEFIRST", "CREDITACC"
]

SMALLCAP_STOCKS = [
    "IFCI", "SYRMA", "KAYNES", "IDEAFORGE", "AVALON", "CENTUM",
    "DATAPATTNS", "TANLA", "NUCLEUS", "NEWGEN", "MASTEK", "HEXAWARE",
    "EQUITAS", "SURYODAY", "UJJIVAN", "ESAFSFB", "JANA",
    "RAMKRISHNA", "GPIL", "HGINFRA", "SPSINFRA", "NCC", "PNCINFRA",
    "KNR", "AHLUCONT", "GALFAR", "ORIENTCEM", "JKLAKSHMI", "SAGAR",
    "IGARASHI", "LINC", "KFINTECH", "CAMS", "CDSL", "BSE",
    "MSTCLTD", "IRCON", "NBCC", "RITES", "RAILTEL", "BEML",
    "NELCO", "DELTACORP", "NAZARA", "PLAYGAMES", "INFIBEAM",
    "WONDERLA", "IMAGICAA", "CAPACITE", "MNAPL", "RAMCOIND",
    "TIMETECHNO", "TEXRAIL", "SEQUENT", "OPTIEMUS", "ONMOBILE"
]

# Cache
scan_cache = {
    "results": [],
    "last_updated": None,
    "status": "idle",  # idle, scanning, done, error
    "progress": 0,
    "total": 0
}

# ─── Technical Indicator Engine ───────────────────────────────────────────────

def compute_ema(series, period):
    return series.ewm(span=period, adjust=False).mean()

def compute_rsi(series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(com=period - 1, min_periods=period).mean()
    avg_loss = loss.ewm(com=period - 1, min_periods=period).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def compute_macd(series, fast=12, slow=26, signal=9):
    ema_fast = compute_ema(series, fast)
    ema_slow = compute_ema(series, slow)
    macd_line = ema_fast - ema_slow
    signal_line = compute_ema(macd_line, signal)
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram

def compute_atr(high, low, close, period=14):
    tr1 = high - low
    tr2 = (high - close.shift()).abs()
    tr3 = (low - close.shift()).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return tr.ewm(com=period - 1, min_periods=period).mean()

def compute_bollinger(series, period=20, std_dev=2):
    sma = series.rolling(window=period).mean()
    std = series.rolling(window=period).std()
    upper = sma + std_dev * std
    lower = sma - std_dev * std
    return upper, sma, lower

def find_swing_low(series, window=10):
    """Find recent swing low for SL calculation"""
    recent = series.tail(window)
    return recent.min()

def find_swing_high(series, window=20):
    """Find recent swing high for Target calculation"""
    recent = series.tail(window)
    return recent.max()

# ─── Sahil Rohmetra Strategy Scoring ─────────────────────────────────────────

def score_stock(ticker_ns, category):
    """
    Implements Sahil Rohmetra's swing trading strategy scoring.
    Returns detailed analysis dict or None if data unavailable.
    """
    try:
        df = yf.download(ticker_ns, period="6mo", interval="1d", progress=False, auto_adjust=True)
        if df is None or len(df) < 60:
            return None

        # Flatten MultiIndex if needed
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        close = df['Close'].squeeze()
        high  = df['High'].squeeze()
        low   = df['Low'].squeeze()
        volume= df['Volume'].squeeze()

        # ── EMAs ──
        ema20  = compute_ema(close, 20)
        ema50  = compute_ema(close, 50)
        ema200 = compute_ema(close, 200)

        # ── RSI ──
        rsi = compute_rsi(close, 14)

        # ── MACD ──
        macd_line, signal_line, histogram = compute_macd(close)

        # ── ATR ──
        atr = compute_atr(high, low, close, 14)

        # ── Bollinger Bands ──
        bb_upper, bb_mid, bb_lower = compute_bollinger(close, 20)

        # ── Volume metrics ──
        vol_sma20 = volume.rolling(20).mean()

        # ── Latest values ──
        cur_close   = float(close.iloc[-1])
        cur_ema20   = float(ema20.iloc[-1])
        cur_ema50   = float(ema50.iloc[-1])
        cur_ema200  = float(ema200.iloc[-1])
        cur_rsi     = float(rsi.iloc[-1])
        cur_macd    = float(macd_line.iloc[-1])
        cur_signal  = float(signal_line.iloc[-1])
        cur_hist    = float(histogram.iloc[-1])
        prev_hist   = float(histogram.iloc[-2])
        cur_atr     = float(atr.iloc[-1])
        cur_vol     = float(volume.iloc[-1])
        avg_vol20   = float(vol_sma20.iloc[-1])
        cur_bb_upper= float(bb_upper.iloc[-1])
        cur_bb_lower= float(bb_lower.iloc[-1])
        swing_low   = float(find_swing_low(low, 15))
        swing_high  = float(find_swing_high(high, 30))

        # 52-week high/low
        w52_high = float(high.tail(252).max())
        w52_low  = float(low.tail(252).min())

        # Price % change
        chg_1d  = float((close.iloc[-1] - close.iloc[-2]) / close.iloc[-2] * 100)
        chg_1w  = float((close.iloc[-1] - close.iloc[-6]) / close.iloc[-6] * 100) if len(close) >= 7 else 0
        chg_1m  = float((close.iloc[-1] - close.iloc[-22]) / close.iloc[-22] * 100) if len(close) >= 23 else 0

        # ── Strategy Conditions (Sahil Rohmetra rules) ──

        # C1: Bullish EMA Stack — primary trend is up
        c1_ema_stack = (cur_ema20 > cur_ema50) and (cur_ema50 > cur_ema200)

        # C2: Price is above 50 EMA — in uptrend
        c2_above_50ema = cur_close > cur_ema50

        # C3: Price pulled back to 20 EMA zone (within 3%) — entry zone
        ema20_dist_pct = abs(cur_close - cur_ema20) / cur_ema20 * 100
        c3_pullback_zone = ema20_dist_pct <= 3.0

        # C4: RSI in optimal momentum zone (40–65, recovering)
        c4_rsi_zone = 40 <= cur_rsi <= 65

        # C5: MACD histogram turning positive (momentum pickup)
        c5_macd_pickup = cur_hist > prev_hist and cur_macd > cur_signal - 0.5

        # C6: Volume confirmation (current > 1.2x 20-day avg)
        vol_ratio = cur_vol / avg_vol20 if avg_vol20 > 0 else 0
        c6_volume = vol_ratio >= 1.2

        # C7: Not overbought — price not near BB upper
        bb_width_pct = abs(cur_close - cur_bb_upper) / cur_bb_upper * 100
        c7_not_overbought = bb_width_pct > 1.0

        # ── Score calculation ──
        conditions = [c1_ema_stack, c2_above_50ema, c3_pullback_zone, c4_rsi_zone,
                      c5_macd_pickup, c6_volume, c7_not_overbought]
        score = sum(conditions)

        # Minimum 4/7 conditions to qualify
        if score < 4:
            return None

        # ── Trade setup ──
        entry_price = cur_close
        sl_ema_based = cur_ema20 * 0.985          # 1.5% below 20 EMA
        sl_swing     = swing_low * 0.995           # Just below swing low
        stop_loss    = max(sl_ema_based, sl_swing) # Use closer SL
        risk         = entry_price - stop_loss
        target_1     = swing_high                  # First target: swing high
        target_2     = entry_price + (risk * 2.5)  # 2.5:1 R:R extension
        rr_ratio     = (target_1 - entry_price) / risk if risk > 0 else 0

        # Skip if R:R < 1.2
        if rr_ratio < 1.2:
            return None

        # ── Signal strength rating ──
        if score == 7:
            signal_strength = "STRONG BUY"
            signal_class = "strong"
        elif score >= 5:
            signal_strength = "BUY"
            signal_class = "buy"
        else:
            signal_strength = "WATCH"
            signal_class = "watch"

        # ── Entry conditions text ──
        entry_conditions = []
        cond_details = [
            (c1_ema_stack,     "✅ EMA Stack Bullish (20>50>200) — Primary uptrend confirmed"),
            (c2_above_50ema,   "✅ Price above 50 EMA — In uptrend territory"),
            (c3_pullback_zone, f"✅ Price within {ema20_dist_pct:.1f}% of 20 EMA — Pullback entry zone"),
            (c4_rsi_zone,      f"✅ RSI at {cur_rsi:.1f} — Optimal momentum zone (40–65)"),
            (c5_macd_pickup,   "✅ MACD histogram turning up — Momentum pickup confirmed"),
            (c6_volume,        f"✅ Volume {vol_ratio:.1f}x above average — Strong participation"),
            (c7_not_overbought,"✅ Not overbought — Room to run above BB midline"),
        ]
        failed_details = [
            (not c1_ema_stack,     f"⚠️ EMA Stack not bullish (20 EMA: {cur_ema20:.1f}, 50 EMA: {cur_ema50:.1f})"),
            (not c2_above_50ema,   f"⚠️ Price below 50 EMA — Trend not confirmed"),
            (not c3_pullback_zone, f"⚠️ Price {ema20_dist_pct:.1f}% from 20 EMA — Not in pullback zone"),
            (not c4_rsi_zone,      f"⚠️ RSI at {cur_rsi:.1f} — Outside 40–65 zone"),
            (not c5_macd_pickup,   "⚠️ MACD histogram declining — No momentum pickup"),
            (not c6_volume,        f"⚠️ Volume {vol_ratio:.1f}x average — Weak participation"),
            (not c7_not_overbought,"⚠️ Price near upper Bollinger Band — Overbought risk"),
        ]

        for passed, text in cond_details:
            if passed:
                entry_conditions.append({"text": text, "passed": True})
        for failed, text in failed_details:
            if failed:
                entry_conditions.append({"text": text, "passed": False})

        # Symbol for display
        symbol = ticker_ns.replace(".NS", "")

        return {
            "symbol": symbol,
            "category": category,
            "signal": signal_strength,
            "signal_class": signal_class,
            "score": score,
            "score_max": 7,

            # Price data
            "ltp": round(cur_close, 2),
            "chg_1d": round(chg_1d, 2),
            "chg_1w": round(chg_1w, 2),
            "chg_1m": round(chg_1m, 2),
            "w52_high": round(w52_high, 2),
            "w52_low": round(w52_low, 2),
            "from_52w_high_pct": round((w52_high - cur_close) / w52_high * 100, 1),

            # Indicators
            "ema20": round(cur_ema20, 2),
            "ema50": round(cur_ema50, 2),
            "ema200": round(cur_ema200, 2),
            "rsi": round(cur_rsi, 1),
            "macd": round(cur_macd, 3),
            "macd_signal": round(cur_signal, 3),
            "macd_hist": round(cur_hist, 3),
            "atr": round(cur_atr, 2),
            "atr_pct": round(cur_atr / cur_close * 100, 2),
            "vol_ratio": round(vol_ratio, 2),
            "bb_upper": round(cur_bb_upper, 2),
            "bb_lower": round(cur_bb_lower, 2),

            # Trade setup
            "entry": round(entry_price, 2),
            "stop_loss": round(stop_loss, 2),
            "target_1": round(target_1, 2),
            "target_2": round(target_2, 2),
            "rr_ratio": round(rr_ratio, 2),
            "risk_pct": round((entry_price - stop_loss) / entry_price * 100, 2),
            "upside_pct": round((target_1 - entry_price) / entry_price * 100, 2),

            # Conditions
            "conditions": entry_conditions,
            "conditions_met": score,
        }

    except Exception as e:
        return None


# ─── Background Scanner ───────────────────────────────────────────────────────

def run_scan(categories):
    global scan_cache
    scan_cache["status"] = "scanning"
    scan_cache["results"] = []
    scan_cache["progress"] = 0

    stocks_to_scan = []
    if "FNO" in categories:
        stocks_to_scan += [(s + ".NS", "FNO") for s in FNO_STOCKS]
    if "MIDCAP" in categories:
        stocks_to_scan += [(s + ".NS", "MIDCAP") for s in MIDCAP_STOCKS]
    if "SMALLCAP" in categories:
        stocks_to_scan += [(s + ".NS", "SMALLCAP") for s in SMALLCAP_STOCKS]

    scan_cache["total"] = len(stocks_to_scan)
    results = []

    for i, (ticker, cat) in enumerate(stocks_to_scan):
        result = score_stock(ticker, cat)
        if result:
            results.append(result)
        scan_cache["progress"] = i + 1
        time.sleep(0.05)  # Rate limiting

    # Sort by score desc, then R:R desc
    results.sort(key=lambda x: (x["score"], x["rr_ratio"]), reverse=True)

    scan_cache["results"] = results
    scan_cache["last_updated"] = datetime.now().strftime("%d %b %Y, %I:%M %p")
    scan_cache["status"] = "done"


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/scan", methods=["POST"])
def start_scan():
    if scan_cache["status"] == "scanning":
        return jsonify({"error": "Scan already in progress"}), 400

    data = request.get_json()
    categories = data.get("categories", ["FNO", "MIDCAP", "SMALLCAP"])

    thread = threading.Thread(target=run_scan, args=(categories,))
    thread.daemon = True
    thread.start()

    return jsonify({"message": "Scan started"})

@app.route("/api/status")
def scan_status():
    return jsonify({
        "status": scan_cache["status"],
        "progress": scan_cache["progress"],
        "total": scan_cache["total"],
        "results_count": len(scan_cache["results"]),
        "last_updated": scan_cache["last_updated"],
        "pct": round(scan_cache["progress"] / max(scan_cache["total"], 1) * 100, 1)
    })

@app.route("/api/results")
def get_results():
    signal_filter = request.args.get("signal", "ALL")
    cat_filter = request.args.get("category", "ALL")

    results = scan_cache["results"]

    if signal_filter != "ALL":
        results = [r for r in results if r["signal"] == signal_filter]
    if cat_filter != "ALL":
        results = [r for r in results if r["category"] == cat_filter]

    return jsonify({
        "results": results,
        "last_updated": scan_cache["last_updated"],
        "total": len(results)
    })

@app.route("/api/stock/<symbol>")
def get_stock_detail(symbol):
    """Get detailed info for a single stock"""
    result = score_stock(symbol + ".NS", "DETAIL")
    if result:
        return jsonify(result)
    return jsonify({"error": "Could not fetch data"}), 404


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
