# Senior interviewer review — Engineering Manager candidate

**Context:** Review of the CRD / Alpha Platform Engineering take-home (rebalancing Q&A + automated tests) as submitted in this Project store.  
**Lens:** Would I advance this Engineering Manager candidate based on technical judgment, test design, clarity of assumptions, and leadership signal — not based on shipping a production OMS.

Related artifacts:

- `/cursor/stores/self/docs/assessment-answers.md`
- `/cursor/stores/self/docs/crd-rebalancing-tests/`

In this repository:

- [`assessment-answers.md`](assessment-answers.md)
- repository root (automated tests and CI)

---

## Overall verdict

**Lean hire / advance to onsite discussion**, with pointed follow-ups. The packet now shows the habits I’d want in an EM who still owns technical quality: correct math, explicit assumptions, layered design, Decimal for financial qty, mapped manual↔automated cases, and CI. It is still clearly a **take-home AUT**, not a portfolio management product — and that scoping is mostly honest.

Score-style summary (interview rubric, not HR):

| Dimension | Rating | Note |
|-----------|--------|------|
| Problem comprehension | Strong | Formula, buy/sell semantics, sample answers correct |
| Numerical rigor | Strong after fix | Residual corrected to **−$150**; Decimal money + Fraction shares for recurring qty |
| Test design | Good | Broad themes; clear expected values; mapping table |
| Architecture / separation | Good | calculation / validation / portfolio layers |
| Product & risk awareness | Adequate | Mentions residual cash; thin on real trading controls |
| Communication | Good | Requirements vs assumptions called out |
| EM leadership signal | Mixed | Solid IC craft; limited evidence of stakeholder/ops framing |

---

## What works well

1. **Correct core output** — Sample share counts match the brief’s formula; fractional cash nets to zero.  
2. **Honest boundary between brief and invention** — Allocation sum checks, duplicate detection, and variance consistency are labeled assumptions rather than smuggled in as “requirements.”  
3. **Layering** — Pure calculation is separable from field validation and portfolio policy; that is what I’d want a manager to demand from a team.  
4. **Financial numerics instinct** — Choosing `Decimal` for money, `Fraction` for recurring share quantities, and only lot-rounding behind an explicit mode is the right conversation for an EM interviewing with Platform Engineering.  
5. **Traceability** — Manual IDs map to named tests; CI workflow exists; README explains how to run.  
6. **Self-correction** — Fixing the whole-share residual (−\$150, not −\$550) is exactly the kind of quantitative care I’d probe for in an EM who reviews others’ work.

---

## Production readiness — what I would require before launch

The current implementation deliberately focuses on the calculation and validation layers. Before taking this into production, I would expect the engineering team to address the following operational controls:

1. **Auditability and traceability** — Every rebalance run should have a unique identifier, with the input positions, calculation results, proposed trades, timestamps and subsequent decisions recorded. We should be able to reconstruct why a particular trade was proposed.

2. **Authorisation and approval** — Calculating a trade must remain separate from executing it. Appropriate approval controls, permissions and segregation of duties should exist before instructions reach an execution system.

3. **Idempotency and duplicate prevention** — Reprocessing the same rebalance request must not generate duplicate orders. Requests should have stable identifiers and execution safeguards.

4. **Reconciliation and exception handling** — Proposed trades must be compared with executed trades. Partial fills, rejected orders, stale prices and unexpected residual cash should be surfaced as exceptions rather than silently ignored.

5. **Monitoring and operational ownership** — Teams should monitor failed runs, processing delays, unusual trade volumes and calculation anomalies, with clear alerting, ownership and recovery procedures.

6. **Data quality and risk controls** — Invalid or inconsistent input data should be handled through agreed warning or blocking policies. Tolerance thresholds and escalation paths should be agreed with Product, Portfolio Management and Risk.

My principle would be to keep the calculation engine deterministic, independently testable and separate from execution. Production safety should be provided through controls around the engine, rather than introducing unnecessary complexity into the calculation layer itself.
---

## Remaining weaknesses (probe these live)

### 1. “Application” is still a calculator

The brief frames a team application; the submission is a pure function library. That’s acceptable for time-boxed scope, but an EM should spontaneously mention: input sources (IBOR/positions UI), audit log of orders, idempotency, authorization, and how bad rows are surfaced to users — even if unimplemented.

**Ask live:** “If your squad owned this in CRD, what would you refuse to ship without?”

### 2. Portfolio validation may be over-fitted

Rejecting allocation sums ≠ 100 and hard-failing inconsistent variance is reasonable for a demo AUT, but real books have cash sleeves, residuals, and corporate actions. An EM should discuss **warn vs block**, tolerance bands, and who owns data quality.

### 3. Whole-share policy is underspecified for production

Half-away-from-zero is documented, but alternatives (floor buys / ceil sells, lot size, notional-minimizing residual, cash buffer) aren’t compared. Residual **−\$150** is computed, not *managed*.

**Ask live:** “How would you prioritize residual handling with a PM and a risk officer in the room?”

### 4. Property-based / fuzz testing absent

Cases are example-driven. Missing: randomized portfolios with conserved variance, monotonicity in total assets, and invariant `sign(shares) == sign(variance)` (for price > 0).

### 5. No performance, concurrency, or scale story

Fine for five securities; thin if the interviewer pivots to “10k accounts × 2k positions nightly.” EM should sketch batching, determinism, and replay.

### 6. CI is minimal

pytest on 3.11/3.12 is good hygiene; no coverage gate, no lint, no dependency pinning strategy beyond a loose pytest range. For a take-home that’s OK; for an EM narrative, mention what you’d add on a real repo.

### 7. GitHub delivery risk

If the candidate cannot publish a URL, the brief’s “upload to GitHub” ask is unmet. Process/ownership matter: unblock auth, or provide a bundle + clear README. Don’t leave it as a silent gap in the interview loop.

### 8. Limited evidence of coaching / review culture

The code is tidy, but the packet doesn’t show how the candidate would **review a junior’s PR** on the same problem (checklist, comments on naming, what they’d request changed). That’s a gap for an EM bar.

### 9. UX / explanatory output

Outputs are signed Decimals and enums. An EM talking to PMs might also want human-readable “BUY 66.6667 IBM (\$10,000)” and an explain-diff of % → \$.

### 10. Ambiguity handling could be richer

The brief highlights questions in yellow and invites research. Strong EM candidates often list **clarifying questions they would have asked before coding** (fractional shares? odd lots? must targets sum to 100? is variance authoritative?). Some of that is implied via assumptions; a short “questions I would ask CRD” section would strengthen the leadership read.

---

## Suggested live interview probes

1. Walk through IBM/ORCL recurring decimals without a calculator — do they still trust Decimal vs float?  
2. Derive the **−\$150** residual on a whiteboard; change rounding mode and re-derive.  
3. “Variance on the wire disagrees with current−target by 0.01 — block, coerce, or ticket?”  
4. How they’d structure a team’s test pyramid for a real rebalance service.  
5. A time they killed scope to hit an interview/deadline without hiding assumptions.

---

## Bottom line for the hiring panel

Advance the candidate if the live discussion shows they can **defend assumptions, teach the residual-cash issue, and zoom out to operating a real platform service**. Treat the remaining weaknesses above as the agenda — not as automatic rejects. The corrected quantitative work and clean separation of concerns clear the technical floor for an Engineering Manager conversation in this org’s assessment format.
