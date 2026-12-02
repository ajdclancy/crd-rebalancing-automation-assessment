# CRD rebalancing — automated tests

Self-contained Python project for the Charles River Development / Alpha Platform Engineering technical assessment.

## What it tests

The application under test (`rebalancing.py`) computes shares to **buy/sell** so each security’s target variance goes to zero:

```text
dollar_delta = (target_variance / 100) * total_assets
shares       = dollar_delta / unit_price   # negative => buy, positive => sell
```

For the sample account (\$100,000 total assets):

| Security | Action | Shares |
|----------|--------|--------|
| IBM | BUY | 66.6667… (200/3) |
| MSFT | HOLD | 0 |
| ORCL | SELL | 45.4545… (500/11) |
| AAPL | HOLD | 0 |
| HD | HOLD | 0 |

## Run tests

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -q
```

No network access is required after installing `pytest`.

## Layout

| Path | Role |
|------|------|
| `rebalancing.py` | Pure AUT (formula + portfolio helper + validation) |
| `test_rebalancing.py` | pytest suite (sample + manual cases that automate cleanly) |
| `requirements.txt` | `pytest` |

## Assumptions (summary)

1. **Python 3** + **pytest**.
2. **Fractional shares** are the default (`rounding="none"`). Exact sample notionals cancel (buy \$10k IBM / sell \$10k ORCL).
3. Optional `rounding="nearest"` rounds signed shares half-away-from-zero (sample → buy 67 IBM, sell 45 ORCL).
4. Invalid inputs (non-positive price/assets, empty security id, non-finite numbers) raise `ValueError`.
5. Empty portfolio → empty trade list.
6. Fees, lots, slippage, and unsettled cash are out of scope.

Full narrative answers and manual cases: `../assessment-answers.md`.
