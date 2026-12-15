"""Activity counts: an output index for UK banks (division 64) built from counts of what
banks do, in the spirit of the US BLS/BEA method and of Inklaar and Wang (2013) (Section 5).

Each service is measured by a COUNT where a public count exists, not by pounds deflated by a price index:
  household mortgages          number of mortgages outstanding (UK Finance via the UK Housing Review; average of year-ends)
  household credit cards       number of credit- and charge-card payments (CPMI Red Book / BIS payment statistics)
  other consumer credit        balances / CPI durables (ONS DK9K)
  sight deposits (hh, firms)   number of payments: credit transfers, direct debits, debit-card payments, cheques,
                               cash withdrawals at ATMs
  household time deposits      number of accounts -- not published after 2011; proxied by the population aged 16+ (ONS MGSL)
  no public count              loans to firms and to unincorporated businesses, firms' time deposits -> balances
                               deflated by the GDP deflator; non-residents -> constant-exchange-rate balances, as in
                               customer_weighted.py
Payment counts: 2009-2014 from the Red Book country tables (old format), 2014-2024 from the BIS payment statistics
(new format), each instrument chained at 2014.
Weights. Outer: 2009 purchases of the banking product by households, non-financial firms and non-residents (the weights
of customer_weighted.py). Inner: each cell's 2009 balance (so with every cell on deflated balances the index is
the balance-based one; the count rows differ from it only in how each book's volume is measured).

The indices used in Table 2 are I['counts, main specification'], I['counts, payments without card payments'],
I["counts, households' interest-bearing sight deposits as savings accounts"] and I['counts, non-residents incl. own
offices']; the other entries of I are variants and checks. alternatives.py computes UK TFP under each index.

report() prints the indicators and writes output/series/activity_count_index.csv (called by code/table2.py)."""
import os, csv, math, collections, datetime as dt
import paths
import customer_weighted as pb
T = paths.BOE
f4, Y, B, P = pb.f4, pb.Y, pb.B, pb.P
lp = lambda s, a=B, b=2024: 100 * math.log(s[b] / s[a])
norm = lambda s: {y: s[y] / s[B] for y in Y}

# ---------------------------------------------------------------- data
def boe(path, daily=False):
    rows = list(csv.reader(open(path))); hdr = [c.strip() for c in rows[0][1:]]; acc = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows[1:]:
        try: d = dt.datetime.strptime(r[0].strip(), '%d %b %Y')
        except Exception: continue
        for j, c in enumerate(hdr):
            v = r[j + 1].strip() if j + 1 < len(r) else ''
            if v: acc[c][d.year].append(float(v))
    return {c: {y: sum(v) / len(v) for y, v in a.items() if len(v) >= (200 if daily else 12)} for c, a in acc.items()}
lend, dep = boe(os.path.join(T, 'boe_m4lending_2026-08-07.csv')), boe(os.path.join(T, 'boe_deposits_2026-08-07.csv'))
def ons(f):
    out = {}
    for r in csv.reader(open(f)):
        if len(r) == 2 and r[0].strip().isdigit() and len(r[0].strip()) == 4: out[int(r[0])] = float(r[1])
    return out
POP, CPID = ons(paths.MGSL), ons(paths.DK9K)
_m = {int(r[0]): float(r[1]) for r in csv.reader(open(paths.MORTGAGES)) if r[0].isdigit()}
NMORT = {y: (_m[y - 1] + _m[y]) / 2 for y in Y}                                  # thousands, average of year-ends

# payments, millions a year: Red Book (old format) to 2014, BIS CPMI dataflow from 2014, chained at 2014
rb = {int(r[0]): [float(x) for x in r[1:]] for r in csv.reader(open(paths.REDBOOK_PAYMENTS)) if r[0].isdigit()}
RBK = ['credit_transfers', 'direct_debits', 'card', 'debit_card', 'cheques', 'atm']
RB = {k: {y: rb[y][i] for y in rb} for i, k in enumerate(RBK)}; RB['credit_card'] = {y: RB['card'][y] - RB['debit_card'][y] for y in rb}
_dims = ['MEASURE', 'INSTRUMENT_TYPE', 'DIRECTION', 'TERMINAL_LOC', 'CARD_ISS_LOC', 'DEV_STATE_TECH', 'TERMINAL_TYPE', 'CARD_FCT', 'PAYMT_SPEED', 'ISSUER_OR_ONUS']
_b = collections.defaultdict(dict)
for r in csv.DictReader(open(paths.BIS_PAYMENTS)):
    if r['OBS_VALUE'] not in ('', 'NaN'): _b['.'.join(r[c] for c in _dims)][int(r['TIME_PERIOD'])] = float(r['OBS_VALUE'])
NEW = {'credit_transfers': _b['N.B.A.Z.Z.A.A.Z.A.A'], 'direct_debits': _b['N.C.A.Z.Z.A.A.Z.A.A'], 'cheques': _b['N.D.A.Z.Z.A.A.Z.A.A'],
       'debit_card': _b['N.F.A.A.I.A.A.D.A.A'], 'atm': _b['N.M.A.A.I.O.A.A.A.A'],
       'credit_card': {y: _b['N.F.A.A.I.A.A.E.A.A'][y] + _b['N.F.A.A.I.A.A.F.A.A'][y] for y in range(2014, 2025)}}
PAY = {k: {y: (NEW[k][y] if y >= 2014 else RB[k][y] * NEW[k][2014] / RB[k][2014]) for y in Y} for k in NEW}
SPLICE = {k: NEW[k][2014] / RB[k][2014] for k in NEW}
NPAY = {y: sum(PAY[k][y] for k in ('credit_transfers', 'direct_debits', 'debit_card', 'cheques', 'atm')) for y in Y}
NPAY_NOCARD = {y: sum(PAY[k][y] for k in ('credit_transfers', 'direct_debits', 'cheques', 'atm')) for y in Y}

# ---------------------------------------------------------------- cells
realbal = lambda s: norm({y: s[y] / P[y] for y in Y})
side = lambda g, k: f4.S[(g, k)]                                                   # group totals of the balance-based index (breaks removed)
def shares(cells, total):                                                          # cell balances scaled to the group total of that side
    s = {y: sum(c[y] for c in cells.values()) for y in Y}
    return {k: {y: c[y] * total[y] / s[y] for y in Y} for k, c in cells.items()}
HL = shares({'mortgages': lend['LPMBC55'], 'credit cards': lend['LPMBC53'], 'other consumer credit': lend['LPMBC54'], 'unincorporated businesses': lend['LPMBC58']}, side('Households', 'lending'))
HD = shares({'sight, non-interest': dep['LPMBF88'], 'sight, interest-bearing': dep['LPMZ3TH'], 'time': dep['LPMZ3TN']}, side('Households', 'deposits'))
FD = shares({'sight, non-interest': dep['LPMBF92'], 'sight, interest-bearing': dep['LPMZ3TL'], 'time': dep['LPMZ3TR']}, side('Non-financial businesses', 'deposits'))
FL = side('Non-financial businesses', 'lending')
# group, cell, nominal balance, count indicator (2009 = 1)
CELLS = [
 ('Households', 'mortgages', HL['mortgages'], norm(NMORT)),
 ('Households', 'credit cards', HL['credit cards'], norm(PAY['credit_card'])),
 ('Households', 'other consumer credit', HL['other consumer credit'], norm({y: HL['other consumer credit'][y] / CPID[y] for y in Y})),
 ('Households', 'loans to unincorporated businesses', HL['unincorporated businesses'], realbal(HL['unincorporated businesses'])),
 ('Households', 'sight deposits, non-interest', HD['sight, non-interest'], norm(NPAY)),
 ('Households', 'sight deposits, interest-bearing', HD['sight, interest-bearing'], norm(NPAY)),
 ('Households', 'time deposits', HD['time'], norm(POP)),
 ('Non-financial firms', 'loans', FL, realbal(FL)),
 ('Non-financial firms', 'sight deposits, non-interest', FD['sight, non-interest'], norm(NPAY)),
 ('Non-financial firms', 'sight deposits, interest-bearing', FD['sight, interest-bearing'], norm(NPAY)),
 ('Non-financial firms', 'time deposits', FD['time'], realbal(FD['time']))]
NR = {'non-banks only': pb.NRDEF['non-banks only'], 'plus other foreign banks, gross': pb.NRDEF['plus other foreign banks, gross'], 'plus own offices': pb.NRDEF['plus own offices']}
w09 = pb.w09; WS = sum(w09[g] for g in pb.G)

def build(swap=None, nr='non-banks only'):
    """swap: {(group or None, cell-name prefix): indicator}. Returns the index (2009 = 1) and the group sub-indices."""
    swap = swap or {}; grp = {}
    for g in ('Households', 'Non-financial firms'):
        cs = [c for c in CELLS if c[0] == g]
        w = {c[1]: c[2][B] for c in cs}; s = sum(w.values())
        ind = {c[1]: next((v for (gg, k), v in swap.items() if gg in (None, g) and c[1].startswith(k)), c[3]) for c in cs}
        grp[g] = {y: sum(w[k] / s * ind[k][y] for k in w) for y in Y}
    grp['Non-resident non-banks'] = realbal(NR[nr])
    return {y: sum(w09[g] / WS * grp[g][y] for g in pb.G) for y in Y}, grp

ALLBAL = {(c[0], c[1]): realbal(c[2]) for c in CELLS}
I, GRP = {}, {}
def add(name, **kw): I[name], GRP[name] = build(**kw)
add('counts, main specification')
add('counts, payments without card payments', swap={(None, 'sight deposits'): norm(NPAY_NOCARD)})
add('counts, households\' interest-bearing sight deposits as savings accounts', swap={('Households', 'sight deposits, interest-bearing'): norm(POP)})
add('counts, households\' time deposits = deflated balances', swap={('Households', 'time deposits'): realbal(HD['time'])})
add('counts, non-residents incl. other foreign banks', nr='plus other foreign banks, gross')
add('counts, non-residents incl. own offices', nr='plus own offices')
add('check: every cell on deflated balances', swap=ALLBAL)
def report():
    print('splice factors at 2014 (new / old): ' + ', '.join(f'{k} {v:.3f}' for k, v in SPLICE.items()))
    print(f"\n{'indicator':46}{'2009':>10}{'2024':>10}{'log pts':>9}")
    for nm, s in [('payments, millions (5 instruments)', NPAY), ('  credit transfers', PAY['credit_transfers']), ('  direct debits', PAY['direct_debits']), ('  debit-card payments', PAY['debit_card']),
                  ('  cheques', PAY['cheques']), ('  ATM cash withdrawals', PAY['atm']), ('payments without cards, millions', NPAY_NOCARD), ('credit/charge-card payments, millions', PAY['credit_card']),
                  ('mortgages outstanding, thousands', NMORT), ('population 16+, thousands', POP), ('CPI durables', CPID), ('GDP deflator', P)]:
        print(f"{nm:46}{s[B]:10.1f}{s[2024]:10.1f}{lp(s):+9.1f}")
    print(f"\n{'cell':52}{'2009 bn':>8}{'share':>7}{'count':>8}{'real bal':>9}")
    for g in ('Households', 'Non-financial firms'):
        tot = sum(c[2][B] for c in CELLS if c[0] == g)
        for c in CELLS:
            if c[0] == g: print(f"{g[:10] + ': ' + c[1]:52}{c[2][B]/1e3:8.0f}{100*c[2][B]/tot:6.0f}%{lp(c[3]):+8.1f}{lp(realbal(c[2])):+9.1f}")
    print(f"\n{'index, log points from 2009':58}" + ''.join(f"{y:>7}" for y in (2012, 2015, 2019, 2021, 2024)) + '   hh   firms  non-res (2024)')
    for k, s in I.items():
        print(f"{k:58}" + ''.join(f"{lp(s, B, y):+7.1f}" for y in (2012, 2015, 2019, 2021, 2024)) + ''.join(f"{lp(GRP[k][g]):+7.1f}" for g in pb.G))
    print(f"{'balance-based index (STOCK | non-banks only)':58}" + ''.join(f"{lp(pb.I['STOCK | non-banks only'], B, y):+7.1f}" for y in (2012, 2015, 2019, 2021, 2024)))
    with open(os.path.join(paths.SER, 'activity_count_index.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['year', 'payments_mn', 'payments_without_cards_mn', 'credit_card_payments_mn', 'mortgages_outstanding_000', 'population_16plus_000', 'cpi_durables', 'gdp_deflator_2009=1'] + [f'index: {k}' for k in I])
        for y in Y: w.writerow([y, round(NPAY[y], 1), round(NPAY_NOCARD[y], 1), round(PAY['credit_card'][y], 1), round(NMORT[y], 1), POP[y], CPID[y], round(P[y], 5)] + [round(I[k][y], 5) for k in I])
    print('wrote output/series/activity_count_index.csv')
