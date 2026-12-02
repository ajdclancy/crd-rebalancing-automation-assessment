# CRD rebalancing — automated tests
[![Python tests](https://github.com/ajdclancy/crd-rebalancing-automation-assessment/actions/workflows/pytest.yml/badge.svg)](https://github.com/ajdclancy/crd-rebalancing-automation-assessment/actions/workflows/pytest.yml)

Repository: **crd-rebalancing-automation-assessment**

Automated testing solution for a portfolio rebalancing application, built with Python and pytest. Includes rebalancing calculation validation, manual test scenarios, automated test coverage, edge-case handling and financial calculation accuracy.

Self-contained **Python 3 + pytest** project for the Charles River Development / Alpha Platform Engineering technical assessment.

Narrative answers and manual cases: [`assessment-answers.md`](assessment-answers.md)  
Interviewer critique: [`assessment-interviewer-review.md`](assessment-interviewer-review.md)

---

## Assessment-supplied requirements vs assumptions

| Source | Item |
|--------|------|
| **Brief** | Account ABC, \$100,000 total assets, table of target%/current%/variance/price for IBM–HD |
| **Brief** | Negative variance ⇒ buy; positive ⇒ sell; get each security to zero target variance |
| **Brief** | Output under test = number of shares to buy/sell **per security** |
| **Brief** | Provide manual + automated tests; note assumptions |
| **Assumption** | Language/tooling = Python 3 + pytest + GitHub Actions |
| **Assumption** | Money uses `decimal.Decimal`; recurring share qtys use exact `fractions.Fraction` (Decimal rendering for display) |
| **Assumption** | Default mode allows fractional shares; optional whole-share rounding is half-away-from-zero |
| **Assumption** | Portfolio rejects duplicates, inconsistent variance, and allocation sums ≠ 100 |
| **Assumption** | Empty portfolio → empty trade list |
| **Out of scope** | Fees, slippage, lots, taxes, unsettled cash, order routing |

---

## Architecture

```text
rebalancing/
  models.py         # SecurityPosition, TradeInstruction (Decimal money + Fraction shares)
  calculation.py    # Pure formula: dollar_delta, shares_fraction, rounding
  validation.py     # Field-level input validation (ValidationError)
  portfolio.py      # Portfolio rules + rebalance_portfolio orchestration
  sample.py         # Canonical assessment table
tests/              # pytest suite mapped to manual IDs Mxx
.github/workflows/  # CI: pytest on Python 3.11/3.12
```

**Layering**

1. **Calculation** — no I/O, no portfolio policy; Decimal money + Fraction shares.  
2. **Input validation** — finiteness, positivity, non-empty security ids.  
3. **Portfolio validation** — duplicates, `variance == current − target`, allocation sums.  
4. **Orchestration** — `rebalance_portfolio()` validates then emits `TradeInstruction`s.

---

## Formula & sample expected results

```text
dollar_delta = (target_variance / 100) * total_assets
shares       = dollar_delta / unit_price    # negative => BUY, positive => SELL
```

| Security | Action | Fractional shares (Decimal) |
|----------|--------|-----------------------------|
| IBM | BUY | `-10000/150` ≈ **-66.6…** |
| MSFT | HOLD | **0** |
| ORCL | SELL | `10000/220` ≈ **45.45…** |
| AAPL | HOLD | **0** |
| HD | HOLD | **0** |

**Whole-share mode (`rounding="nearest"`)** — assumption: round magnitude half-away-from-zero.

| Security | Shares | Executed notional |
|----------|--------|-------------------|
| IBM | −67 | −\$10,050 |
| ORCL | +45 | +\$9,900 |
| others | 0 | \$0 |
| **Cash residual** | | **−\$150** (net shortfall; previously misstated as −\$550) |

Recurring share quantities are retained exactly as rationals (`-200/3`, `500/11`) until an explicit whole-share rounding mode is requested; Decimal is used for money and display renderings.

---

## Technology rationale

- **Python 3**: clear numeric types, fast to review in an interview.  
- **`decimal.Decimal` + `fractions.Fraction`**: money stays Decimal; recurring share quantities (66.6…, 45.45…) stay exact rationals (`-200/3`, `500/11`) with Decimal renderings for display.
- **pytest**: readable assertions, parametrize, CI-friendly.  
- **GitHub Actions**: reproducible suite on push/PR without local setup debates.

---

## How to run

```bash
python3 -m pip install -r requirements.txt
python3 -m pytest -q
```

Optional venv (requires `python3-venv` on Debian/Ubuntu):

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

CI entrypoint: `.github/workflows/pytest.yml` runs the same `pytest -q` on Python 3.11 and 3.12.

---

## Manual ↔ automated mapping

| Manual ID | Theme | Automated test(s) |
|-----------|-------|-------------------|
| M01 | Sample share counts | `tests/test_sample.py::test_m01_*` |
| M02 | Fractional cash conservation | `tests/test_sample.py::test_m02_*` |
| M03 | Variance identity on sample | `tests/test_sample.py::test_m03_*` |
| M10 | All zero variance | `tests/test_portfolio.py::test_m10_*` |
| M11 | Flat row in mixed book | `tests/test_portfolio.py::test_m11_*` |
| M20 | Pure buy | `tests/test_calculation.py::test_m20_*` |
| M21 | Pure sell | `tests/test_calculation.py::test_m21_*` |
| M22 | Mixed signs | `tests/test_portfolio.py::test_m22_*` |
| M30 | ORCL recurring quotient | `tests/test_calculation.py::test_m30_*` |
| M31 | IBM recurring quotient | `tests/test_calculation.py::test_m31_*` |
| M32 | Tiny price | `tests/test_calculation.py::test_m32_*` |
| M33 | High price | `tests/test_calculation.py::test_m33_*` |
| M34 | Whole-share + **−150 residual** | `tests/test_portfolio.py::test_m34_*`, `test_calculation.py::test_m34_*` |
| M40 | Scale with total assets | `tests/test_calculation.py::test_m40_*` |
| M41 | Multi-security net zero | `tests/test_portfolio.py::test_m41_*` |
| M50 | Bad unit price | `tests/test_validation.py::test_m50_*` |
| M51 | Bad total assets | `tests/test_validation.py::test_m51_*` |
| M52 | Empty security id | `tests/test_validation.py::test_m52_*` |
| M53 | Non-finite numerics | `tests/test_validation.py::test_m53_*` |
| M54 | Empty portfolio | `tests/test_validation.py::test_m54_*` |
| M54 | Empty portfolio | `tests/test_validation.py::test_m54_*` |
| — | Allocation percentage boundaries (0–100) | `tests/test_validation.py::test_valid_allocation_percentages_accepted`, `test_out_of_range_allocation_percentages_rejected`, `test_out_of_range_current_percentages_rejected` |
| — | Duplicates | `tests/test_portfolio.py::test_duplicate_*` |
| — | Inconsistent variance | `tests/test_portfolio.py::test_inconsistent_*` |
| — | Allocation sum ≠ 100 | `tests/test_portfolio.py::test_allocation_*` / `test_current_allocation_*` |
| — | Rounding boundaries (.5) | `tests/test_calculation.py::test_half_away_*` |

---

## Test coverage (themes)

- Happy path sample output per security  
- Recurring Decimal share quantities (no float truncation)  
- Buy / sell / hold sign behaviour  
- Boundary prices and zero variance  
- Whole-share rounding + corrected cash residual  
- Invalid field inputs  
- Allocation percentage boundaries (0%, 100%, negative and above 100%)
- Portfolio: duplicates, inconsistent variance, allocation totals  
- Empty book and optional relaxed portfolio checks  
