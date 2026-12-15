"""M4 (deposits of the UK private sector outside the banking system at UK banks) and
M4 lending, by sector, annual averages of month-end stocks, GBP million.

Bank of England Bankstats, seasonally adjusted (data/boe/boe_m4_2026-11-09.csv).
Reclassification breaks are removed: any month in which the change in the stock
differs from the Bank's flow series by GBP 10 billion or more is treated as a
break and taken out of all earlier levels; smaller differences (write-offs and
revaluations) are kept.
M4: households LPMVVHR (flow LPMVVHS), private non-financial corporations LPMVVHL
(LPMVVHM), other financial corporations LPMVVHF (LPMVVHG).
M4 lending: households LPMBC44 (LPMVWNV), private non-financial corporations
LPMBC57 (LPMVWNQ), other financial corporations LPMBC56 (LPMVWNL).
S[(sector, 'deposits' or 'lending')] = {year: stock}. Imported by the scripts of
Section 5 and Table B.5; no output."""
import csv
import datetime as dt
import math
import os

import paths
import sut_tables as m

r = list(csv.DictReader(open(os.path.join(paths.BOE, 'boe_m4_2026-11-09.csv'))))
dates = [dt.datetime.strptime(x['DATE'], '%d %b %Y') for x in r]


def adjusted(sk, fk):
    st = [float(x[sk]) for x in r]; fl = [float(x[fk]) for x in r]
    br = [0.0] + [st[i] - st[i - 1] - fl[i] for i in range(1, len(r))]
    big = [(i, b) for i, b in enumerate(br) if abs(b) >= 10000]
    adj = [st[i] + sum(b for j, b in big if j > i) for i in range(len(r))]
    return adj, [(r[i]['DATE'][3:], round(b / 1e3)) for i, b in big if dates[i].year >= 2009]


def ann(v):
    a = {}
    for d, x in zip(dates, v): a.setdefault(d.year, []).append(x)
    return {y: sum(x) / len(x) for y, x in a.items() if len(x) == 12}


S = {}; breaks = {}
for sec, (dk, df, lk, lf) in {'Households': ('LPMVVHR', 'LPMVVHS', 'LPMBC44', 'LPMVWNV'), 'Non-financial businesses': ('LPMVVHL', 'LPMVVHM', 'LPMBC57', 'LPMVWNQ'), 'Financial businesses': ('LPMVVHF', 'LPMVVHG', 'LPMBC56', 'LPMVWNL')}.items():
    d, bd = adjusted(dk, df); l, bl = adjusted(lk, lf)
    S[(sec, 'deposits')] = ann(d); S[(sec, 'lending')] = ann(l); breaks[(sec, 'deposits')] = bd; breaks[(sec, 'lending')] = bl
Y = list(range(2009, 2025))

if __name__ == '__main__':
    lp = lambda s: [100 * math.log(s[y] / s[2009]) for y in Y]
    print(f"{'':40}{'GBP bn 2009':>12}{'GBP bn 2024':>12}{'2009-24':>9}")
    for k, s in S.items(): print(f"{k[0] + ', ' + k[1]:40}{s[2009] / 1e3:12.0f}{s[2024] / 1e3:12.0f}{lp(s)[-1]:+9.1f}   breaks removed: {breaks[k]}")
