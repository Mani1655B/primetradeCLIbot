# PrimeTrade Futures Testnet Trading Bot

A simplified Binance Futures Testnet trading bot supporting market, limit, and stop‑limit (STOP) orders via REST.

## Features
- Binance USDT-M Futures Testnet (`https://testnet.binancefuture.com`)
- Market, Limit, Stop-Limit order types (BUY/SELL)
- Order status query
- Signature + HMAC authentication
- Centralized logging (`logs/tradebot.log`, rotation enabled)
- Input validation and structured order result dataclass
- Environment-based API key loading (`.env` file supported)

## Prerequisites
1. Register on Binance Futures Testnet.
2. Generate API Key & Secret (Futures Testnet).
3. Save them in a local `.env` file (never commit real secrets):
   ```env
   BINANCE_API_KEY=your_testnet_api_key
   BINANCE_API_SECRET=your_testnet_api_secret
   ```

## Setup
```powershell
# From project root
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env  # then edit with your keys
```

## Usage
Activate your virtual environment first.

### Market Order
```powershell
python -m bot.cli market --symbol BTCUSDT --side BUY --quantity 0.001
```

### Limit Order
```powershell
python -m bot.cli limit --symbol BTCUSDT --side SELL --quantity 0.001 --price 48000 --timeInForce GTC
```

Or target a notional and let the bot compute quantity (meets $100 min):
```powershell
python -m bot.cli market --symbol BTCUSDT --side BUY --usdt 100
python -m bot.cli limit --symbol BTCUSDT --side SELL --price 48000 --usdt 100 --timeInForce GTC
```

### Stop-Limit (STOP) Order
Trigger when `stopPrice` reached, then submits limit at `price`.
```powershell
python -m bot.cli stop-limit --symbol BTCUSDT --side SELL --quantity 0.001 --price 47900 --stopPrice 48000 --timeInForce GTC
```

### Query Order Status
```powershell
python -m bot.cli status --symbol BTCUSDT --orderId 123456789
```

## Logs
- All requests, responses, and errors are written to `logs/tradebot.log` with rotation.
- Include this log file in your submission.

## Error Handling
- Network and API errors raise exceptions and are logged.
- Input validation ensures side, quantity, prices are positive.

## Extending
- Add OCO, Grid or TWAP strategies by creating new methods in `basic_bot.py` and a CLI subcommand.
- Consider wrapping retries & rate-limit handling.

## Submission Instructions
Email your resume, repo link (or zipped assignment) and the latest `logs/tradebot.log` to:
```
saami@bajarangs.com
nagasai@bajarangs.com
chetan@bajarangs.com
CC: sonika@primetrade.ai
Subject: "Junior Python Developer – Crypto Trading Bot"
```

## Security Notes
- Use ONLY testnet keys.
- Never push real secrets. `.env` is excluded if you add a `.gitignore` (recommended).

## Publish to GitHub
1. Create a new empty repository on GitHub (do not add README/.gitignore on GitHub).
2. Initialize locally and push:
```powershell
git init
git add .
git commit -m "Initial commit: Testnet Futures Trading Bot"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```
3. Verify the repo contains no secrets. `.env` should NOT be committed; use `.env.example` only.

## Disclaimer
This bot is for educational purposes on the Binance Futures Testnet. Not production-ready; lacks advanced risk controls and full error taxonomy.
