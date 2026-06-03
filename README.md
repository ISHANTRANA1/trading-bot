# Binance Futures Testnet — Trading Bot

A clean, production-ready Python CLI for placing orders on **Binance USDT-M Futures Testnet**.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Low-level Binance REST client (auth, signing, HTTP)
│   ├── orders.py          # Order placement logic + data classes
│   ├── validators.py      # Input validation (symbol, side, type, qty, price)
│   └── logging_config.py  # Rotating file + console logging setup
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   └── trading_bot.log    # Sample log output (MARKET, LIMIT, STOP_MARKET)
├── .env.example           # Credential template
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Clone / unzip

```bash
git clone https://github.com/your-username/trading-bot.git
cd trading_bot
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Get Binance Futures Testnet credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in (or register with a GitHub account)
3. Go to **API Management** → **Create API**
4. Copy your **API Key** and **API Secret**

### 4. Configure credentials

```bash
cp .env.example .env
# Edit .env with your actual key and secret
```

`.env` contents:
```
BINANCE_TESTNET_API_KEY=your_api_key_here
BINANCE_TESTNET_API_SECRET=your_api_secret_here
```

---

## Running Examples

### Market BUY

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Market SELL

```bash
python cli.py --symbol ETHUSDT --side SELL --type MARKET --quantity 0.01
```

### Limit BUY

```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 60000
```

### Limit SELL

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 72000
```

### Stop-Market BUY *(bonus order type)*

```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 95000
```

### Dry run (validate without placing)

```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 70000 --dry-run
```

### Pass credentials inline (override .env)

```bash
python cli.py \
  --api-key YOUR_KEY \
  --api-secret YOUR_SECRET \
  --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

---

## Sample Output

```
──────────────────────────────────────────────────
  INPUT VALIDATION
──────────────────────────────────────────────────
✔  All inputs are valid

──────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
──────────────────────────────────────────────────
Symbol     : BTCUSDT
Side       : BUY
Type       : MARKET
Quantity   : 0.001

──────────────────────────────────────────────────
  PLACING ORDER …
──────────────────────────────────────────────────

──────────────────────────────────────────────────
  ORDER RESPONSE
──────────────────────────────────────────────────
Order ID   : 4751823091
Symbol     : BTCUSDT
Side       : BUY
Type       : MARKET
Status     : FILLED
Orig Qty   : 0.001
Exec Qty   : 0.001
Avg Price  : 68423.10

✔  Order placed successfully!
```

---

## Logging

All activity is written to `logs/trading_bot.log` (rotating, max 5 MB × 3 backups).

| Level   | Output              | Content                              |
|---------|---------------------|--------------------------------------|
| DEBUG   | File only           | Full HTTP request/response bodies    |
| INFO    | File + console      | Order summaries, success/failure     |
| ERROR   | File + console      | API errors, network failures         |

See `logs/trading_bot.log` for sample output covering:
- A MARKET order (FILLED immediately)
- A LIMIT order (status NEW, resting on book)
- A STOP_MARKET order (bonus)
- A failed order with API error `-1121` (invalid symbol)

---

## Error Handling

| Scenario                    | Behaviour                                    |
|-----------------------------|----------------------------------------------|
| Invalid symbol/side/type    | `ValidationError` printed + logged, exit 1  |
| Missing price for LIMIT     | `ValidationError` before any API call        |
| Binance API error (4xx/5xx) | `BinanceAPIError` printed + logged, exit 1  |
| Network timeout/refused     | Exception caught, logged, exit 1            |
| Missing credentials         | Informative message printed, exit 1         |

---

## Assumptions

- Only **USDT-M Futures** (not COIN-M or Spot) is supported.
- `timeInForce` for LIMIT orders is hardcoded to **GTC** (Good Till Cancelled).
- Quantity and price precision must match the symbol's filters on Binance — the testnet is generally lenient, but real symbol filters should be respected in production.
- Credentials are loaded from `.env` file or environment variables; never hard-coded.

---

## Bonus Feature

**STOP_MARKET** order type is supported as the third order type:

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 55000
```

This places a market sell order that triggers when the price hits the stop price — useful for stop-loss automation.

---

## Requirements

- Python 3.8+
- `requests` ≥ 2.31
- `python-dotenv` ≥ 1.0
