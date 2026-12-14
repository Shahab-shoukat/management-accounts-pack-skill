---
name: management-accounts-pack
description: Use to build monthly management accounts: P&L, balance sheet, cash summary, key ratios and a one-page commentary, with every figure traced to the trial balance.
---

# Management accounts pack

## 1. Purpose
Produce a one-month pack for a finance manager or board: profit and loss, balance sheet, cash summary, key ratios and a one-page commentary. Use it after the close and variance review.

## 2. Inputs
- `trial_balance.csv`: `period, account_code, account_name, category, debit, credit`. Categories: Revenue, Cost of sales, Overheads, Fixed assets, Current assets, Current liabilities, Equity. P&L balances are year-to-date; balance sheet balances are closing.
- Trial balance for the previous period (needed for month activity and cash movement).
- Output of `variance-commentary` (approved wording) and `bank-reconciliation` (reconciled bank balance).
- Optional: budget, for a budget column.

## 3. Steps
1. Check both trial balances balance (debits = credits).
2. Run the script to build the P&L (month and year to date), balance sheet and cash summary.
3. Calculate ratios: gross margin, net margin, current ratio, debtor days, creditor days. State each definition on the page.
4. Check the balance sheet balances: net assets = equity + profit for the year to date.
5. Trace every figure: each line carries its account code, and totals are sums of those accounts only.
6. Write a one-page commentary:
   - headline (profit vs last month and budget);
   - three to five key movements from the approved variance commentary;
   - cash position and anything affecting it;
   - risks and open items (unreconciled accounts, unposted draft journals).
7. Mark the pack "DRAFT" until approved.

```
python scripts/build_pack.py trial_balance.csv --period 2026-10 --bank-rec-balance 27634.10 --out pack_output
```

## 4. Checks
- Trial balance balances for both periods.
- Net assets = total equity (including profit for the year to date).
- Net assets movement in the month = profit for the month (no unexplained movement in equity).
- Bank per trial balance = bank reconciliation ledger balance (and note unposted reconciliation adjustments).
- Revenue less costs = net profit, for month and year to date.
- Ratios recompute from the figures shown.

## 5. Flags

| Item | Amount | Reason | Suggested action |
|---|---:|---|---|
| Check name | Difference | Tie-out failed | Fix source, re-run; do not adjust the pack |
| Unposted adjustments | £ | Reconciliation or VAT journals awaiting approval | Show as a note on the pack |
| Unusual balance | £ | Negative debtor, stale creditor | Query before issue |

## 6. Sign-off point
Stop with the draft pack, the tie-out table and the commentary. The user approves, edits or rejects the figures and wording. Issue to readers only after approval, and the user sends it, not the assistant.

## 7. Output
- `management_accounts.md`: P&L, balance sheet, cash summary, ratios and tie-outs.
- `commentary.md`: the one-page commentary, marked draft until approved.
- If the user wants Excel or PDF, build it from the checked markdown tables, not from fresh calculations.
