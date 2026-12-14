#!/usr/bin/env python3
"""Build P&L, balance sheet, cash summary and key ratios from a trial balance, with tie-outs.

Usage:
  python build_pack.py trial_balance.csv --period 2026-10 [--bank-rec-balance 27634.10] [--out outdir]

trial_balance.csv: period, account_code, account_name, category, debit, credit
  P&L accounts hold year-to-date balances; balance sheet accounts hold closing balances.
  Month activity = this period YTD - previous period YTD (previous period must be in the file).
Costs are shown positive and subtracted.
"""
import argparse, csv, os, sys
from decimal import Decimal as D

PL = ("Revenue", "Cost of sales", "Overheads")


def prev(p):
    y, m = map(int, p.split("-"))
    return f"{y-1}-12" if m == 1 else f"{y}-{m-1:02d}"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("tb"); ap.add_argument("--period", required=True)
    ap.add_argument("--bank-rec-balance", type=D); ap.add_argument("--out", default="pack_output")
    a = ap.parse_args()
    with open(a.tb, newline="", encoding="utf-8-sig") as f:
        tb = list(csv.DictReader(f))

    def accts(p):
        return {r["account_code"]: (r["account_name"], r["category"], D(r["debit"]) - D(r["credit"]))
                for r in tb if r["period"] == p}
    cur, pre = accts(a.period), accts(prev(a.period))
    if not cur or not pre:
        sys.exit("Need both the period and the previous period in the trial balance.")

    checks = []
    for p, acc in ((a.period, cur), (prev(a.period), pre)):
        checks.append((f"Trial balance {p} debits = credits", sum(v[2] for v in acc.values()), D(0)))

    def pl_lines(cat):
        out = []
        for code, (name, c, bal) in sorted(cur.items()):
            if c == cat:
                sign = -1 if cat == "Revenue" else 1
                ytd = sign * bal
                month = ytd - sign * pre.get(code, (0, 0, D(0)))[2]
                out.append((code, name, month, ytd))
        return out
    rev, cos, ovh = pl_lines("Revenue"), pl_lines("Cost of sales"), pl_lines("Overheads")
    tot = lambda L, i: sum(x[i] for x in L)
    gp = (tot(rev, 2) - tot(cos, 2), tot(rev, 3) - tot(cos, 3))
    np_ = (gp[0] - tot(ovh, 2), gp[1] - tot(ovh, 3))

    bs = lambda cat, sign: [(c, n, sign * b) for c, (n, k, b) in sorted(cur.items()) if k == cat]
    fa, ca = bs("Fixed assets", 1), bs("Current assets", 1)
    cl, eq = bs("Current liabilities", -1), bs("Equity", -1)
    t = lambda L: sum(x[2] for x in L)
    net_assets = t(fa) + t(ca) - t(cl)
    equity_total = t(eq) + np_[1]
    checks.append(("Net assets = equity + year-to-date profit", net_assets, equity_total))
    # profit movement ties to equity movement
    na_prev = sum(b for _, (n, k, b) in pre.items() if k in ("Fixed assets", "Current assets")) \
        + sum(b for _, (n, k, b) in pre.items() if k == "Current liabilities")
    checks.append(("Net assets movement = month profit", net_assets - na_prev, np_[0]))
    bank = cur.get("1300", ("", "", D(0)))[2]
    bank_prev = pre.get("1300", ("", "", D(0)))[2]
    if a.bank_rec_balance is not None:
        checks.append(("Bank per TB = bank reconciliation ledger balance", bank, a.bank_rec_balance))

    ratios = []
    pct = lambda x, y: f"{x / y * 100:.1f}%" if y else "n/a"
    ratios.append(("Gross margin (month)", pct(gp[0], tot(rev, 2))))
    ratios.append(("Net margin (month)", pct(np_[0], tot(rev, 2))))
    ratios.append(("Current ratio", f"{t(ca) / t(cl):.2f}" if t(cl) else "n/a"))
    debtors = cur.get("1100", ("", "", D(0)))[2]
    ratios.append(("Debtor days (debtors / month revenue x 31)", f"{debtors / tot(rev, 2) * 31:.0f}" if tot(rev, 2) else "n/a"))
    creditors = -cur.get("2000", ("", "", D(0)))[2]
    cost_m = tot(cos, 2)
    ratios.append(("Creditor days (creditors / month cost of sales x 31)", f"{creditors / cost_m * 31:.0f}" if cost_m else "n/a"))

    md = [f"# Management accounts - {a.period}", "", "## Profit and loss", "", "| | Month £ | YTD £ |", "|---|---:|---:|"]
    for title, L in (("Revenue", rev), ("Cost of sales", cos)):
        md += [f"| **{title}** | | |"] + [f"| {c} {n} | {m:,.2f} | {y:,.2f} |" for c, n, m, y in L]
        md += [f"| Total {title.lower()} | {tot(L, 2):,.2f} | {tot(L, 3):,.2f} |"]
    md += [f"| **Gross profit** | **{gp[0]:,.2f}** | **{gp[1]:,.2f}** |", "| **Overheads** | | |"]
    md += [f"| {c} {n} | {m:,.2f} | {y:,.2f} |" for c, n, m, y in ovh]
    md += [f"| Total overheads | {tot(ovh, 2):,.2f} | {tot(ovh, 3):,.2f} |",
           f"| **Net profit** | **{np_[0]:,.2f}** | **{np_[1]:,.2f}** |", "",
           "## Balance sheet", "", "| | £ |", "|---|---:|"]
    for title, L in (("Fixed assets", fa), ("Current assets", ca), ("Current liabilities", cl)):
        md += [f"| **{title}** | |"] + [f"| {c} {n} | {v:,.2f} |" for c, n, v in L] + [f"| Total {title.lower()} | {t(L):,.2f} |"]
    md += [f"| **Net assets** | **{net_assets:,.2f}** |", "| **Equity** | |"]
    md += [f"| {c} {n} | {v:,.2f} |" for c, n, v in eq] + [f"| Profit for the year to date | {np_[1]:,.2f} |",
                                                          f"| **Total equity** | **{equity_total:,.2f}** |", "",
           "## Cash summary", "", "| | £ |", "|---|---:|",
           f"| Bank at start of month | {bank_prev:,.2f} |", f"| Movement | {bank - bank_prev:,.2f} |",
           f"| Bank at end of month | {bank:,.2f} |", "", "## Key ratios", "", "| Ratio | Value |", "|---|---:|"]
    md += [f"| {n} | {v} |" for n, v in ratios]
    md += ["", "## Tie-outs", "", "| Check | A | B | Result |", "|---|---:|---:|---|"]
    md += [f"| {n} | {x:,.2f} | {y:,.2f} | {'OK' if x == y else f'MISMATCH {x - y:,.2f}'} |" for n, x, y in checks]
    md += ["", "Draft for the user's review. Not for circulation until approved."]
    text = "\n".join(md) + "\n"
    os.makedirs(a.out, exist_ok=True)
    with open(f"{a.out}/management_accounts.md", "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    sys.exit(0 if all(x == y for _, x, y in checks) else 2)


if __name__ == "__main__":
    main()
