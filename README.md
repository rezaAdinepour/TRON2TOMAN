# TRON2TOMAN

Plan a GBP → TRX → Toman transfer with live prices and every fee accounted for.

Type how much should arrive in Iran (in **Toman** or **Rial**) and TRON2TOMAN tells you:

- how many **GBP** to spend on CoinJar,
- how many **TRX** that buys,
- what each hop costs, and how your effective rate compares with the open-market GBP rate.

## Quick start (Ubuntu)

```bash
./run.sh
```

The first run creates a Python virtual environment, installs packages and builds the interface. Later runs start in a second or two. The app opens at <http://127.0.0.1:8000>.

Requirements: Python 3.10+ (`sudo apt install python3 python3-venv`) and Node.js 18+ with npm.

| Command | What it does |
| --- | --- |
| `./run.sh` | Start the app and open it in your browser |
| `./run.sh shortcut` | Add TRON2TOMAN to the Ubuntu app launcher (press Super, type *TRON2TOMAN*) |
| `./run.sh dev` | Hot-reload development mode (UI on :5173, API on :8000) |
| `./run.sh test` | Run all backend and frontend tests |

Use a different port with `T2T_PORT=8010 ./run.sh`.

## How the numbers are worked out

The route your money takes:

```
GBP ─▶ CoinJar (buy TRX) ─▶ your Trust Wallet ─▶ father's Trust Wallet ─▶ BitPin (sell TRX) ─▶ Toman
```

The calculator starts from the Toman amount that should arrive and works **backwards** through each hop:

| Hop | Fee | Default |
| --- | --- | --- |
| FPS deposit into CoinJar | none | – |
| Buy TRX on CoinJar Exchange | % of the GBP spent | 0.10 % |
| CoinJar → your Trust Wallet | TRX network fee, charged on top | 1.5 TRX |
| Your wallet → father's wallet | TRON network fee | 0.3 TRX |
| Father's wallet → BitPin | TRON network fee | 0.3 TRX |
| Sell TRX on BitPin | % of the proceeds | 0.35 % |

Notes on the defaults:

- **CoinJar's withdrawal fee is dynamic.** CoinJar recalculates it every 15 minutes from network conditions, so check the figure in their withdrawal screen and adjust it in the app.
- **TRON transfers between wallets are usually free.** Every TRON account gets 600 free bandwidth points a day, which covers about two plain TRX transfers. Once those are used up, a transfer burns roughly 0.27 TRX. The 0.3 TRX default is the safe case.
- All fees are editable in the **Fees** panel. Your values are remembered in the browser, and **Defaults** restores them.

### Live prices

| Price | Source |
| --- | --- |
| 1 GBP in Toman (reference only) | [tgju.org](https://www.tgju.org/profile/price_gbp) or [alanchand.com](https://alanchand.com/en/currencies-price/gbp), your choice |
| 1 TRX in GBP | [CoinJar](https://www.coinjar.com/uk/buy/tron) PriceHub, the same price the buy page shows (Exchange ticker as fallback) |
| 1 TRX in Toman | [BitPin](https://bitpin.ir/coin/TRX) public market API |

Rial prices are converted at 10 Rial = 1 Toman. Prices are cached for 60 seconds and the interface refreshes every minute.

**Price basis**
- **Market price** (the default) uses the price each site shows on its page: CoinJar's reference price and BitPin's last trade.
- **Order book** uses CoinJar's ask and BitPin's best bid. That's what an instant market order would actually get.

If a source is down, click the pencil next to its rate and type the rate yourself.

## Project layout

```
backend/                     FastAPI service (Python)
  app/
    core/                    settings (.env support) and currency helpers
    providers/               one module per price source + registry
    services/
      rates.py               concurrent fetching with a short cache
      calculator.py          pure route/fee engine (Decimal maths)
    api/                     HTTP schemas and routes
    main.py                  app factory; also serves the built UI
  tests/                     pytest suite
frontend/                    React + TypeScript + Vite
  src/
    api/                     typed API client (mirrors backend schemas)
    hooks/                   data fetching and persisted state
    components/              UI building blocks and feature panels
    lib/                     formatting helpers (+ tests)
run.sh                       one-command launcher
```

## Extending it

- **New price source:** add a `RateProvider` subclass in `backend/app/providers/`, then register it in `registry.py`. It shows up in the API and the UI automatically.
- **New fee or hop:** add the field to `FeeDefaults` (`core/config.py`) and `Fees` (`services/calculator.py`), add a `Hop` in `build_route()`, then add the matching row to `FEE_FIELDS` in `frontend/src/components/FeesPanel.tsx` and the field to `Fees` in `frontend/src/api/types.ts`.
- **Change defaults without touching code:** copy `.env.example` to `.env`.

API docs (Swagger UI) are available at <http://127.0.0.1:8000/docs> while the app is running.

---

Rates are indicative and move constantly. Always double-check the final numbers in CoinJar and BitPin before confirming.
