# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, structured Python CLI application that places **MARKET**, **LIMIT**,
and (bonus) **STOP_MARKET** orders on the Binance Futures Testnet (USDT-M),
with input validation, structured logging, and clean console output.

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance Futures REST API client (signed requests)
│   ├── orders.py           # Order request building, placement, formatting
│   ├── validators.py        # CLI input validation
│   └── logging_config.py     # Logging setup (console + rotating file)
├── cli.py                  # CLI entry point (argparse)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 1. Setup

### 1.1 Register on Binance Futures Testnet

1. Go to https://testnet.binancefuture.com
2. Log in with a GitHub account (the testnet uses GitHub OAuth).
3. Once logged in, generate an **API Key** and **API Secret** from the
   API Key management page on the testnet site.
4. The testnet account comes pre-funded with test USDT — no real funds
   are involved.

### 1.2 Clone / download this project

```bash
git clone <your-repo-url>
cd trading_bot
```

### 1.3 Create a virtual environment and install dependencies

```bash
python3 -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 1.4 Configure API credentials

Copy `.env.example` to `.env` and fill in your testnet API key/secret:

```bash
cp .env.example .env
```

```
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

The CLI automatically loads `.env` via `python-dotenv`. Alternatively,
export the variables directly in your shell, or pass `--api-key` /
`--api-secret` on the command line.

## 2. How to Run

The entry point is `cli.py`, run from the project root.

### 2.1 Place a MARKET order

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### 2.2 Place a LIMIT order

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 \
  --price 65000 --time-in-force GTC
```

### 2.3 (Bonus) Place a STOP_MARKET order

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET \
  --quantity 0.01 --stop-price 60000
```

### 2.4 Dry run (validate input without sending the order)

Useful for checking your inputs before placing a real testnet order:

```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT \
  --quantity 0.01 --price 65000 --dry-run
```

### CLI Arguments

| Argument            | Required          | Description                                            |
|---------------------|--------------------|---------------------------------------------------------|
| `--symbol`          | Yes                | Trading pair, e.g. `BTCUSDT`                            |
| `--side`            | Yes                | `BUY` or `SELL`                                         |
| `--type`            | Yes                | `MARKET`, `LIMIT`, or `STOP_MARKET` (bonus)             |
| `--quantity`        | Yes                | Order quantity (positive number)                        |
| `--price`           | Required for LIMIT | Limit price                                             |
| `--stop-price`      | Required for STOP_MARKET | Trigger price                                     |
| `--time-in-force`   | No (default `GTC`) | `GTC`, `IOC`, or `FOK` (LIMIT orders only)               |
| `--api-key`         | No                 | Overrides `BINANCE_API_KEY` env var                     |
| `--api-secret`      | No                 | Overrides `BINANCE_API_SECRET` env var                  |
| `--base-url`        | No                 | Defaults to `https://testnet.binancefuture.com`         |
| `--dry-run`         | No                 | Validate only, don't call the API                       |

## 3. Output

On success, the CLI prints:

1. **Order Request summary** — the parameters sent to Binance.
2. **Order Response** — `orderId`, `status`, `executedQty`, `avgPrice`,
   etc. as returned by Binance.
3. A final `[SUCCESS]` or `[FAILED]` message.

Example:

```
Order Request:
  Symbol         : BTCUSDT
  Side           : BUY
  Type           : MARKET
  Quantity       : 0.01

Order Response:
  Symbol         : BTCUSDT
  Order ID       : 12345678
  Side           : BUY
  Type           : MARKET
  Status         : FILLED
  Original Qty   : 0.01
  Executed Qty   : 0.01
  Avg Price      : 65123.40

[SUCCESS] Order placed successfully.
```

## 4. Logging

All API requests, responses, and errors are logged to:

```
trading_bot/logs/trading_bot.log
```

- Console output shows `INFO`-level messages (high-level progress and
  success/failure).
- The log file captures `DEBUG`-level details, including the full
  request parameters (with the HMAC signature redacted) and raw API
  responses — useful for debugging and as an audit trail.
- The log file rotates automatically at 5 MB (keeping up to 3 backups)
  to avoid unbounded growth.

Sample log entries from running one MARKET order and one LIMIT order are
included in `logs/trading_bot.log` as part of this submission (or can be
regenerated by running the commands in section 2).

## 5. Error Handling

The application handles and reports the following error categories
distinctly:

- **Input validation errors** (e.g. invalid symbol, missing price for a
  LIMIT order, non-numeric quantity) — caught before any network call is
  made, reported with a clear `[FAILED] Invalid input: ...` message.
- **Binance API errors** (e.g. invalid symbol, insufficient balance,
  invalid signature) — caught from the HTTP response and reported as
  `[FAILED] Binance API error: ...` with the raw error payload logged.
- **Network errors** (e.g. timeouts, DNS failures, connection resets) —
  caught and reported as `[FAILED] Network error while contacting
  Binance: ...`.
- **Unexpected errors** — caught by a top-level handler, logged with a
  full traceback (`logger.exception`), and reported generically to the
  user.

## 6. Assumptions

- The Binance Futures **Testnet** (`https://testnet.binancefuture.com`)
  is used for all API calls; no real funds are at risk.
- The account is assumed to already have sufficient testnet USDT balance
  and the relevant symbol (e.g. `BTCUSDT`) is tradable on Futures
  Testnet.
- `quantity`/`price`/`stopPrice` precision (step size, tick size) is
  assumed to be handled by the user supplying values that comply with
  the symbol's exchange filters (e.g. `LOT_SIZE`, `PRICE_FILTER`). The
  client does not auto-round these values, since doing so silently could
  mask incorrect user input — Binance will return a descriptive API
  error (`BinanceAPIError`) if a filter is violated, which is logged and
  surfaced to the user.
- `--time-in-force` defaults to `GTC` for LIMIT orders, which is the most
  common default and is required by Binance for LIMIT orders.
- The bonus order type implemented is **STOP_MARKET** (a stop-loss /
  take-profit style order), since it reuses the existing order pipeline
  with one additional `stopPrice` parameter and is natively supported by
  the Binance Futures API.
- Only USDT-M Futures (`/fapi/v1/...` endpoints) are used, as specified
  in the task.

## 7. Extending the Project

- `bot/client.py` is a thin, generic wrapper around the signed Binance
  Futures REST endpoints — additional endpoints (e.g. position info,
  leverage adjustment, OCO orders) can be added as new methods following
  the same `_request(...)` pattern.
- `bot/orders.py` and `bot/validators.py` separate "what the order looks
  like" (data + validation) from "how it's sent" (the client), so new
  order types can be supported by extending `validators.py` and adding
  any extra fields to `OrderRequest`.
- `cli.py` is intentionally thin — it parses arguments, builds an
  `OrderRequest`, and delegates to `bot.orders.place_order`. A future
  interactive menu-based CLI (e.g. using `Typer`/`Rich`) could reuse
  `bot/` unchanged.
