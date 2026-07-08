# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, structured Python CLI application for placing MARKET and LIMIT
orders on the Binance Futures Testnet, with input validation, structured
logging, and clean error handling.

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py           # Binance Futures Testnet REST client (signed requests)
    orders.py           # Order placement logic (validate -> submit -> report)
    validators.py       # CLI input validation
    logging_config.py   # Central logging setup (console + rotating file log)
  cli.py                # CLI entry point (argparse)
  requirements.txt
  .env.example
  README.md
  logs/                 # created automatically; trading_bot.log lives here
```

## Setup

### 1. Create a Binance Futures Testnet account

1. Go to https://testnet.binancefuture.com and log in with GitHub.
2. Once logged in, generate an **API Key** and **API Secret** from the
   testnet dashboard (top right, "API Key").
3. Fund your testnet futures wallet using the built-in testnet faucet
   (there's a button on the dashboard to receive test USDT).

### 2. Install dependencies

Requires Python 3.10+ (uses the `X | Y` type hint syntax).

```bash
python3 -m venv venv
source venv/bin/activate      # on Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Set your API credentials

Copy `.env.example` to `.env`, fill in your testnet keys, then export them
into your shell (this project reads credentials from environment variables,
not from a `.env` loader, to keep dependencies minimal):

```bash
cp .env.example .env
# edit .env with your real testnet keys, then:
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"
```

(If you'd prefer automatic `.env` loading, `pip install python-dotenv` and
add `from dotenv import load_dotenv; load_dotenv()` at the top of `cli.py`.)

## How to Run

### Place a MARKET order

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Place a LIMIT order

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
```

### CLI arguments

| Flag         | Required          | Description                              |
|--------------|-------------------|-------------------------------------------|
| `--symbol`   | Yes               | Trading pair, e.g. `BTCUSDT`               |
| `--side`     | Yes               | `BUY` or `SELL`                            |
| `--type`     | Yes               | `MARKET` or `LIMIT`                        |
| `--quantity` | Yes               | Order quantity, e.g. `0.01`                |
| `--price`    | Only for `LIMIT`  | Limit price, e.g. `60000`                  |
| `--base-url` | No                | Override API base URL (defaults to testnet)|

### Example output

```
----- ORDER REQUEST SUMMARY -----
Symbol     : BTCUSDT
Side       : BUY
Order Type : MARKET
Quantity   : 0.01
----------------------------------
----- ORDER RESPONSE DETAILS -----
Order ID     : 123456789
Status       : FILLED
Executed Qty : 0.01
Avg Price    : 60123.40
-----------------------------------
SUCCESS: Order accepted by Binance Futures Testnet.
Done.
```

On failure (bad input, rejected order, or network issue), the bot prints a
`FAILURE: <reason>` message and exits with a non-zero status code, while the
full error is written to `logs/trading_bot.log`.

## Logging

Every request, response, and error is logged to `logs/trading_bot.log`
(rotates at 2 MB, keeps 5 backups) as well as printed to the console.
API keys and request signatures are redacted from the logs.

## Error Handling Covered

- **Invalid input**: bad symbol format, invalid side/order type, non-numeric
  or non-positive quantity/price, missing price on LIMIT orders — all caught
  in `validators.py` before any network call is made.
- **API errors**: non-2xx / error-coded responses from Binance (e.g. invalid
  symbol, insufficient balance, invalid quantity precision) are caught and
  surfaced with Binance's own error code and message.
- **Network errors**: timeouts and connection failures are caught separately
  so the user gets a clear "network issue" message instead of a raw
  traceback.

## Assumptions

- Only USDT-M perpetual futures symbols are supported (symbols ending in
  `USDT`), matching the task's testnet scope.
- LIMIT orders use `timeInForce=GTC` (Good-Til-Cancelled) since the task
  didn't specify a particular time-in-force policy.
- Credentials are read from environment variables rather than a config file,
  to avoid ever committing secrets to source control.
- Quantity/price precision (tick size / lot size per symbol) is validated by
  Binance itself; the bot surfaces those errors rather than duplicating
  Binance's exchange-info rules client-side.
- Implemented with direct signed REST calls (`requests` + HMAC-SHA256)
  rather than the `python-binance` library, to keep the dependency footprint
  minimal and make the request/response cycle fully transparent for review.

## Bonus / Extension Ideas (not implemented)

The structure is set up so a third order type (e.g. STOP-LIMIT) could be
added as a new branch in `bot/client.py::place_order` and
`bot/validators.py`, without touching the CLI layer.
