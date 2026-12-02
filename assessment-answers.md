# CRD / Alpha Platform Engineering — Technical Assessment Answers

Source brief: supplied separately as part of the technical assessment.

Automated project: this repository (calculation, validation, pytest suite, and CI).

---

## Requirements from the brief vs assumptions

### Assessment-supplied

- Account **ABC**, securities IBM, MSFT, ORCL, AAPL, HD; **\$100,000** total assets (100% vested).  
- Columns: target%, current%, target variance, unit price; output = shares to buy/sell.  
- **−ve variance ⇒ buy**, **+ve variance ⇒ sell**; goal = zero target variance.  
- Write **manual** and **automated** tests; note any assumptions; be ready to discuss.

### Assumptions (ours — not stated in the brief)

| ID | Assumption |
|----|------------|
| A1 | Implementation language = **Python 3**; runner = **pytest**; CI = **GitHub Actions**. |
| A2 | Money uses **`decimal.Decimal`**; share quantities use exact **`fractions.Fraction`** (Decimal rendering at prec 50). |
| A3 | Default share model = **fractional**; recurring quotients retained exactly (e.g. IBM `-200/3`, ORCL `500/11`) until explicit rounding. |
| A4 | Signed shares: negative = buy, positive = sell, zero = hold. |
| A5 | `targetVariance` is an input; portfolio mode also asserts it equals `current% − target%`. |
| A6 | Optional whole-share mode rounds **half-away-from-zero** on the signed quantity. |
| A7 | Portfolio rejects **duplicate** security ids (case-insensitive). |
| A8 | Portfolio requires **target%** and **current%** each sum to **100**. |
| A9 | Empty portfolio → empty trade list (not an error). |
| A10 | No fees, slippage, lot sizes, taxes, or unsettled-cash constraints. |

---

## 1. Rebalancing formula

```text
dollar_delta = (targetVariance / 100) * totalAssets
shares_signed = dollar_delta / unitPrice
```

| Sign | Meaning |
|------|---------|
| `< 0` | **Buy** `abs(shares)` |
| `> 0` | **Sell** `abs(shares)` |
| `= 0` | Hold |

---

## 2. Sample account ABC — shares to buy/sell

| Security | target% | current% | variance | unit price | dollar_delta | shares (exact Fraction) | Action |
|----------|---------|----------|----------|------------|--------------|------------------|--------|
| IBM | 20 | 10 | −10 | 150 | −\$10,000 | **−10000/150 = −66.6…** | BUY |
| MSFT | 20 | 20 | 0 | 90 | \$0 | **0** | HOLD |
| ORCL | 20 | 30 | +10 | 220 | +\$10,000 | **10000/220 = 45.45…** | SELL |
| AAPL | 20 | 20 | 0 | 450 | \$0 | **0** | HOLD |
| HD | 20 | 20 | 0 | 70 | \$0 | **0** | HOLD |

### Recurring decimals

IBM and ORCL produce **repeating** share quantities. They are retained exactly as rationals (`IBM = -200/3`, `ORCL = 500/11`) via `fractions.Fraction`, with `Decimal` used for monetary amounts and for display renderings of those fractions — not binary floats and not prematurely rounded to 2 dp.

### Fractional cash check

| Side | Notional |
|------|----------|
| Buy IBM | \$10,000 |
| Sell ORCL | \$10,000 |
| Net | **\$0** |

### Whole-share mode (assumption A6) — **corrected cash residual**

Round half-away-from-zero: IBM **−67**, ORCL **+45**.

| Leg | Shares × price |
|-----|----------------|
| IBM buy | −67 × 150 = **−\$10,050** |
| ORCL sell | 45 × 220 = **+\$9,900** |
| **Executed net notional (cash residual)** | **−\$150** |

Interpretation: after integer rounding the book needs **\$150** additional cash (shortfall). An earlier draft incorrectly cited ≈ −\$550; the arithmetic above is the corrected figure.

---

## 3. Manual test cases

### Happy path / sample

| ID | Scenario | Expected |
|----|----------|----------|
| M01 | Sample ABC | IBM buy 66.6…; ORCL sell 45.45…; MSFT/AAPL/HD = 0 |
| M02 | Fractional cash conservation | Σ dollar_delta = 0; Σ shares×price = 0 |
| M03 | Variance identity | variance == current% − target% on each sample row |

### Zero variance / hold

| ID | Scenario | Expected |
|----|----------|----------|
| M10 | All variances 0 | All shares 0 / HOLD |
| M11 | One flat row in mixed book | Flat row 0; others trade per formula |

### Buy vs sell

| ID | Scenario | Expected |
|----|----------|----------|
| M20 | variance −5, price 100, assets 100k | shares = −50 |
| M21 | variance +5, price 100, assets 100k | shares = +50 |
| M22 | Mixed under/overweight | BUY neg / SELL pos |

### Prices, recurring qty, rounding

| ID | Scenario | Expected |
|----|----------|----------|
| M30 | ORCL 10000/220 | Fraction `500/11` (45.45…) |
| M31 | IBM −10000/150 | Fraction `-200/3` (−66.6…) |
| M32 | price 0.01, variance −1 | −100,000 shares |
| M33 | price 5000, variance −1 | −0.2 shares |
| M34 | Whole-share sample | IBM −67, ORCL +45, residual **−150** |

### Totals

| ID | Scenario | Expected |
|----|----------|----------|
| M40 | total assets 50k, IBM −10 @ 150 | −5000/150 shares |
| M41 | Balanced multi-security book | planned/executed net notional 0 |

### Invalid / portfolio edge inputs

| ID | Scenario | Expected |
|----|----------|----------|
| M50 | unit price ≤ 0 | ValidationError |
| M51 | total assets ≤ 0 | ValidationError |
| M52 | empty security id | ValidationError |
| M53 | NaN / Inf | ValidationError |
| M54 | empty portfolio | `[]` |
| M55 | allocation percentage boundaries | 0 and 100 accepted; negative and above 100 rejected |
| M60 | duplicate security ids | PortfolioValidationError |
| M61 | variance ≠ current − target | PortfolioValidationError |
| M62 | target% or current% sum ≠ 100 | PortfolioValidationError |

---

## 4. Manual ↔ automated mapping

| Manual | Automated |
|--------|-----------|
| M01 | `tests/test_sample.py::test_m01_sample_share_counts_per_security` |
| M02 | `tests/test_sample.py::test_m02_sample_cash_conservation_fractional` |
| M03 | `tests/test_sample.py::test_m03_sample_variance_equals_current_minus_target` |
| M10 | `tests/test_portfolio.py::test_m10_all_zero_variance_means_hold_everywhere` |
| M11 | `tests/test_portfolio.py::test_m11_flat_security_in_mixed_book_stays_zero` |
| M20 | `tests/test_calculation.py::test_m20_pure_buy_expected_negative_fifty_shares` |
| M21 | `tests/test_calculation.py::test_m21_pure_sell_expected_positive_fifty_shares` |
| M22 | `tests/test_portfolio.py::test_m22_mixed_book_buy_and_sell_signs` |
| M30 | `tests/test_calculation.py::test_m30_orcl_recurring_decimal_exact_quotient` |
| M31 | `tests/test_calculation.py::test_m31_ibm_recurring_decimal_exact_quotient` |
| M32 | `tests/test_calculation.py::test_m32_very_small_price_buys_one_hundred_thousand_shares` |
| M33 | `tests/test_calculation.py::test_m33_high_price_buys_point_two_shares` |
| M34 | `tests/test_portfolio.py::test_m34_whole_share_cash_residual_is_negative_one_hundred_fifty` (+ calculation rounding helpers) |
| M40 | `tests/test_calculation.py::test_m40_total_assets_scales_linearly` |
| M41 | `tests/test_portfolio.py::test_m41_multi_security_planned_notional_nets_to_zero` |
| M50–M54 | `tests/test_validation.py` — invalid field inputs and empty portfolio |
| M55 | `tests/test_validation.py::test_valid_allocation_percentages_accepted`, `test_out_of_range_allocation_percentages_rejected`, `test_out_of_range_current_percentages_rejected` |
| M60–M62 | `tests/test_portfolio.py::test_duplicate_*`, `test_inconsistent_*`, `test_allocation_*` |

Run:

```bash
python3 -m pip install -r requirements.txt
python3 -m pytest -q
```

---

## 5. Design notes for interview discussion

- **Layers:** calculation / field validation / portfolio validation keep failures local.  
- **Decimal:** recurring share sizes are first-class; whole-share mode is an explicit policy switch.  
- **Residual cash:** integer lots break cash flatness; production systems need a cash sleeve or residual optimizer (out of scope here).  
- **Validation policy** is assumed for testability; a production CRD workflow might instead soft-warn or repair.

---

## 6. GitHub

Project includes `.github/workflows/pytest.yml`. Remote: `https://github.com/ajdclancy/crd-rebalancing-automation-assessment`. Commands above run from the repository root.
