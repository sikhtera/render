# 📈 NSE Swing Trading Scanner
## Sahil Rohmetra Strategy Engine

A full-stack, cloud-deployable NSE stock screener implementing Sahil Rohmetra's
swing trading methodology — SEBI Registered Research Analyst.

---

## 🎯 Strategy Overview (Sahil Rohmetra Method)

Sahil Rohmetra is a SEBI-registered Research Analyst and full-time trader with 10+ years
of experience. He is known for his statistical, trend-following approach to markets.

### Core Strategy Rules

| Rule | Condition | Why |
|------|-----------|-----|
| **EMA Stack** | 20 EMA > 50 EMA > 200 EMA | Confirms primary uptrend structure (Dow Theory) |
| **Trend Position** | Price > 50 EMA | Price is in uptrend territory |
| **Entry Zone** | Price within 3% of 20 EMA | Pullback entry at dynamic support |
| **RSI Zone** | RSI(14) between 40–65 | Momentum recovering, not overbought |
| **MACD Pickup** | Histogram turning positive | Momentum shift confirmation |
| **Volume** | Volume ≥ 1.2x 20-day average | Institutional/smart money participation |
| **Not Overbought** | Price < Bollinger Upper Band | Room to run |

### Signal Ratings
- **STRONG BUY** (7/7 conditions) — Highest probability setup
- **BUY** (5-6/7 conditions) — Good setup, proceed with caution
- **WATCH** (4/7 conditions) — Monitor, wait for more confirmation

### Trade Setup
- **Entry**: Current Market Price (CMP)
- **Stop Loss**: Max(swing low × 0.995, 20 EMA × 0.985)
- **Target 1**: Recent 30-day swing high
- **Target 2**: Entry + (Risk × 2.5)
- **Minimum R:R**: 1.2:1 required to qualify

---

## 🏗️ Tech Stack

- **Backend**: Python / Flask
- **Data**: Yahoo Finance (yfinance) — Free, no API key needed
- **Indicators**: Custom implementation (EMA, RSI, MACD, ATR, Bollinger Bands)
- **Frontend**: Vanilla HTML/CSS/JS — No framework needed
- **Deployment**: Render (Free Tier) / Railway / Fly.io / Docker

---

## 🚀 Free Cloud Deployment Options

### Option 1: Render.com (Recommended — Truly Free)
1. Create account at [render.com](https://render.com) (free, no card for static sites)
2. Connect your GitHub repo
3. New → Web Service → Connect repo
4. Settings:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app --workers 2 --timeout 120 --bind 0.0.0.0:$PORT`
   - **Instance Type**: Free
5. Deploy → Your app is live at `https://your-app.onrender.com`

> ⚠️ Free tier spins down after 15min inactivity, wakes on request (~30s delay)

### Option 2: Railway.app (Easy, $5/month credit)
1. Create account at [railway.app](https://railway.app)
2. New Project → Deploy from GitHub
3. Set PORT=5000 env variable
4. Auto-detects Python and deploys
5. Get free domain at `*.up.railway.app`

### Option 3: Fly.io (Docker-based)
```bash
# Install flyctl
curl -L https://fly.io/install.sh | sh

# Login and launch
flyctl auth login
flyctl launch  # Auto-detects Dockerfile
flyctl deploy
```

### Option 4: Local Development
```bash
# Clone and install
pip install -r requirements.txt

# Run locally
python app.py
# Open http://localhost:5000
```

### Option 5: Google Cloud Run (Pay-per-request, essentially free for light use)
```bash
# Build and push to GCR
docker build -t nse-scanner .
docker tag nse-scanner gcr.io/PROJECT_ID/nse-scanner
docker push gcr.io/PROJECT_ID/nse-scanner

# Deploy to Cloud Run
gcloud run deploy nse-scanner \
  --image gcr.io/PROJECT_ID/nse-scanner \
  --platform managed \
  --region asia-south1 \
  --allow-unauthenticated
```

---

## 📁 Project Structure

```
nse-swing-scanner/
├── app.py              # Main Flask application + scanner engine
├── templates/
│   └── index.html      # Full UI (dark trading terminal)
├── requirements.txt    # Python dependencies
├── Procfile           # For Render/Heroku deployment
├── Dockerfile         # For Railway/Fly.io/Cloud Run
├── render.yaml        # One-click Render deployment
└── README.md
```

---

## 📊 Universe Scanned

| Category | Count | Examples |
|----------|-------|---------|
| **F&O Stocks** | 90+ | RELIANCE, TCS, HDFCBANK, INFY, AXISBANK... |
| **Midcap** | 80+ | PERSISTENT, IRCTC, RVNL, KPITTECH, TATAPOWER... |
| **Smallcap** | 50+ | KAYNES, CDSL, CAMS, RAILTEL, NBCC... |

---

## 🔧 Technical Indicators Used

### EMA (Exponential Moving Average)
- **EMA 20**: Short-term trend, acts as dynamic support in uptrends
- **EMA 50**: Medium-term trend, Sahil's primary trend filter
- **EMA 200**: Long-term trend, bull/bear market separator

### RSI (Relative Strength Index) — Period 14
- Below 40: Oversold (avoid entries)
- 40–65: Sweet spot for swing entries (trending up, not overbought)
- Above 70: Overbought (avoid entries)

### MACD (Moving Average Convergence Divergence)
- Settings: 12, 26, 9 (standard)
- Signal: Histogram turning positive = momentum pickup

### ATR (Average True Range) — Period 14
- Used for volatility assessment
- Higher ATR = more volatile stock (adjust position size)

### Bollinger Bands — Period 20, 2 SD
- Used to avoid buying overbought stocks (price near upper band)

---

## ⚠️ Risk Management (Sahil Rohmetra Principles)

1. **Never risk more than 1–2% of capital per trade**
2. **Position sizing**: Risk Amount ÷ (Entry - Stop Loss)
3. **Minimum R:R of 1.2:1** before entering
4. **Exit if price closes below 20 EMA for 2 consecutive days**
5. **Trail stop to breakeven after 1R move in profit**

---

## 📝 Disclaimer

This tool is for **educational purposes only**. It implements Sahil Rohmetra's
publicly available swing trading methodology for learning purposes.
- NOT financial advice
- NOT affiliated with Sahil Rohmetra or his courses
- Data from Yahoo Finance (may have delays)
- Always verify signals with your own analysis
- Past performance does not guarantee future results

---

## 🔄 Data Freshness

- Data fetched in real-time from Yahoo Finance
- Historical data: 6 months of daily OHLCV
- Scan takes 2–5 minutes for full universe (~220 stocks)
- Free Yahoo Finance data may have 15-min delay during market hours

---

## 📞 Support

Star the repo if this helps your trading journey! 🌟
Always learn, always backtest before going live.
