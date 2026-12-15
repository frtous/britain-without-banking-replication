"""Customer-weighted balances: an output index for UK banks (division 64) in the
spirit of Philippon (2015), with a non-resident component (Section 5 of the paper).

Idea (Philippon 2015): output is what END USERS obtain -- credit and liquidity -- counted on their side, at fixed
relative unit costs. For banks:
  households           M4 lending to + M4 deposits of households (reclassification breaks removed; boe_m4.py)
  non-financial firms  the same for private non-financial corporations
  non-residents        cross-border positions of banks located in the United Kingdom (BIS locational banking
                       statistics, reporting country GB), cumulated from the BIS exchange-rate- and break-adjusted
                       changes = constant exchange rates. Four definitions of the non-resident customer (NRDEF):
                       non-banks only; plus unrelated foreign banks, net; plus unrelated foreign banks, gross;
                       plus banks' own foreign offices.
Excluded as inside the financial system: lending to and deposits of other UK financial corporations.
Weights: each group's 2009 purchases of the banking product CPA_K64 (supply and use tables, Blue Book 2026):
households' final consumption plus the owner-occupied dwellings industry's purchases (mortgage FISIM), non-financial
industries' intermediate use, exports. Index_t = sum_i w_i * Q_it / Q_i2009, Q deflated by the GDP deflator.
The versions with new lending add gross mortgage lending (households) and gross lending to businesses (firms) to the
stocks, averaged over the year and the two before it.

The indices used in Table 2 are I['STOCK | <definition>'] and I['FLOW phil | <definition>']; the other entries of I
and ALT are variants and checks. alternatives.py computes UK TFP under each index.

report() prints the balances and writes output/series/customer_weighted_index.csv (called by code/table2.py)."""
import os, csv, math, warnings
import openpyxl
import paths
import boe_m4 as f4
import boe_series as fv
warnings.filterwarnings('ignore')
m = f4.m; Y = list(range(2009, 2025)); B = 2009
P = {y: (m.Yn[y] / m.Yr[y]) / (m.Yn[B] / m.Yr[B]) for y in Y}
lp = lambda s, a=B, b=2024: 100 * math.log(s[b] / s[a])

# ---- BIS locational banking statistics, UK-resident banks, cross-border, all currencies, USD mn
bis = {}
for r in csv.DictReader(open(paths.BIS_LBS)):
    if r['OBS_VALUE'] in ('', 'NaN'): continue
    y, q = r['TIME_PERIOD'].split('-Q')
    bis.setdefault((r['L_MEASURE'], r['L_POSITION'], r['L_INSTR'], r['L_CP_SECTOR']), {})[(int(y), int(q))] = float(r['OBS_VALUE'])
fxm = fv.monthly('boe_fx_2026-11-10.csv')['XUMAUSS']                      # USD per GBP, monthly average
usd = {(d.year, d.month // 3): v for d, v in fxm.items() if d.month % 3 == 0}
def series(pos, instr, sec, const):
    """annual average of quarter-end positions, GBP mn; const=True: cumulated adjusted changes, scaled to the
    reported sterling value in 2009"""
    S, F = bis[('S', pos, instr, sec)], bis[('F', pos, instr, sec)]
    qs = sorted(S)
    if const:
        lvl = {qs[0]: S[qs[0]]}
        for a, b in zip(qs, qs[1:]): lvl[b] = lvl[a] + F[b]
    ann = lambda d: {y: sum(d[(y, q)] for q in range(1, 5)) / 4 for y in Y if all((y, q) in d for q in range(1, 5))}
    rep = ann({k: S[k] / usd[k] for k in qs if k in usd})
    if not const: return rep
    c = ann(lvl); return {y: c[y] * rep[B] / c[B] for y in c}
def nonres(instr, sec, const): 
    c, l = series('C', instr, sec, const), series('L', instr, sec, const)
    return {y: c[y] + l[y] for y in Y}, c, l

# ---- nominal balances, GBP mn
dom = lambda k: {y: f4.S[(k, 'lending')][y] + f4.S[(k, 'deposits')][y] for y in Y}
Q = {'Households': dom('Households'), 'Non-financial firms': dom('Non-financial businesses')}
Q['Non-resident non-banks'], nrC, nrL = nonres('G', 'N', True)
ALT = {'non-residents as reported in pounds': nonres('G', 'N', False)[0],
       'non-residents, all instruments': nonres('A', 'N', True)[0],
       'non-residents incl. banks (all sectors)': nonres('G', 'A', True)[0],
       'financial firms (domestic)': dom('Financial businesses')}
real = lambda s: {y: s[y] / P[y] for y in Y}
def cumann(pos, sec):
    S, F = bis[('S', pos, 'A', sec)], bis[('F', pos, 'A', sec)]; qs = sorted(S); lvl = {qs[0]: S[qs[0]]}
    for a, b in zip(qs, qs[1:]): lvl[b] = lvl[a] + F[b]
    return {y: sum(lvl[(y, q)] for q in range(1, 5)) / 4 for y in range(2014, 2025)}
_pf = {y: cumann('C', 'P')[y] + cumann('L', 'P')[y] for y in range(2014, 2025)}; _na = ALT['non-residents, all instruments']
ALT['non-resident non-financial (non-banks to 2014, then non-financial)'] = {y: (_na[y] if y <= 2014 else _na[2014] * _pf[y] / _pf[2014]) for y in Y}

# ---- weights: purchases of CPA_K64 by user, GBP mn
wbS = openpyxl.load_workbook(paths.SUT_SERIES, read_only=True, data_only=True)
rows = list(wbS['Table 1'].iter_rows(values_only=True)); h = next(i for i, r in enumerate(rows) if r[0] == 'Price')
ys = [int(str(c)) for c in rows[h][5:] if c is not None]
T1 = {tuple(str(x).strip() for x in r[:4]): {y: float(v) for y, v in zip(ys, r[5:]) if v not in (None, '')} for r in rows[h + 1:] if r[0]}
wbU = openpyxl.load_workbook(paths.SUT_TABLES, read_only=True, data_only=True)
def revenue(y):
    rr = list(wbU[f'Table 2 - Int Con {y}'].iter_rows(values_only=True)); hd = [str(x).strip() if x is not None else '' for x in rr[3]]
    r = next(r for r in rr if r[0] and str(r[0]).strip() == 'CPA_K64'); v = {hd[j]: float(r[j] or 0) for j in range(2, len(hd)) if hd[j]}
    fin = sum(x for k, x in v.items() if k.startswith('K')); oo = v['L68A']
    return {'Households': T1[('CP', 'P3', 'S14', 'CPA_K64')][y] + oo, 'Non-financial firms': sum(v.values()) - fin - oo,
            'Non-resident non-banks': T1[('CP', 'P6', 'S1', 'CPA_K64')][y], '_financial': fin}
REV = {y: revenue(y) for y in Y}; G = list(Q)
def index(Qd, w):
    s = sum(w[g] for g in G); R = {g: real(Qd[g]) for g in G}
    return {y: sum(w[g] / s * R[g][y] / R[g][B] for g in G) for y in Y}
w09 = REV[B]; wavg = {g: sum(REV[y][g] for y in Y) / len(Y) for g in G}; weq = {g: Q[g][B] for g in G}
I = {'benchmark (2009 revenue weights)': index(Q, w09),
     'average 2009-24 revenue weights': index(Q, wavg),
     'equal unit weights (simple sum of balances)': index(Q, weq),
     'non-residents as reported in pounds': index({**Q, 'Non-resident non-banks': ALT['non-residents as reported in pounds']}, w09),
     'non-residents, all instruments': index({**Q, 'Non-resident non-banks': ALT['non-residents, all instruments']}, w09),
     'non-residents incl. banks': index({**Q, 'Non-resident non-banks': ALT['non-residents incl. banks (all sectors)']}, w09),
     'non-resident non-financial only from 2014': index({**Q, 'Non-resident non-banks': ALT['non-resident non-financial (non-banks to 2014, then non-financial)']}, w09),
     'households and non-financial firms only': index(Q, {**w09, 'Non-resident non-banks': 0.0})}

# ---- boundary variants: the box is UK banks, so only the banks' own foreign offices are inside it
def _tot(sec):
    c, l = series('C', 'A', sec, True), series('L', 'A', sec, True); return {y: c[y] + l[y] for y in Y}
_all, _own = _tot('A'), _tot('I'); ALT['non-residents excl. own offices, all instruments'] = {y: _all[y] - _own[y] for y in Y}
ALT['non-resident banks other than own offices, all instruments'] = {y: _tot('B')[y] - _own[y] for y in Y}
ALT['own foreign offices, all instruments'] = _own
I['non-residents excl. own offices only'] = index({**Q, 'Non-resident non-banks': ALT['non-residents excl. own offices, all instruments']}, w09)
def _idx4(nr, wf=1488.0 + 725.0):   # plus domestic financial firms, weight = purchases of CPA_K64 by K65 and K66 in 2009
    s = sum(w09[g] for g in G) + wf; R = {g: real(q) for g, q in {**Q, 'Non-resident non-banks': nr}.items()}; Rf = real(ALT['financial firms (domestic)'])
    return {y: (sum(w09[g] * R[g][y] / R[g][B] for g in G) + wf * Rf[y] / Rf[B]) / s for y in Y}
I['excl. own offices, plus domestic financial firms'] = _idx4(ALT['non-residents excl. own offices, all instruments'])

# ---- netting variant: positions with foreign banks other than own offices enter NET (aggregate claims less
# liabilities, absolute value), on top of gross positions with non-banks. Bilateral netting is not observable.
def _cl(sec): return series('C', 'A', sec, True), series('L', 'A', sec, True)
(_cb, _lb), (_ci, _li) = _cl('B'), _cl('I')
NETB = {y: (_cb[y] - _ci[y]) - (_lb[y] - _li[y]) for y in Y}       # net claims on other banks, GBP mn (negative = net borrower)
ALT['non-banks gross + net position with other banks'] = {y: ALT['non-residents, all instruments'][y] + abs(NETB[y]) for y in Y}
I['non-banks gross + net position with other banks'] = index({**Q, 'Non-resident non-banks': ALT['non-banks gross + net position with other banks']}, w09)

# ---- versions with new lending. Philippon adds new lending to the stock, pound for pound.
# Households: gross mortgage lending (BoE LPMVTVC, all lenders, seasonally adjusted; consumer credit not included).
# Non-financial firms: gross lending to businesses (BoE RPMZ8Y4, from 2012); 2008-2011 backcast as net lending
# (LPMVWNQ) plus a run-off share of the stock, the share being the 2012-14 mean of (gross - net) / stock.
# Non-residents: no gross lending data, stock only. Two timings: the year's own flow, and Philippon's
# (average of the year and the two before, as far as the data go back).
def _boe_annual(f, code, n=12):
    a = {}
    for r in csv.DictReader(open(os.path.join(paths.BOE, f))):
        if r.get(code) not in ('', None): a.setdefault(int(r['DATE'][-4:]), []).append(float(r[code]))
    return {y: sum(v) for y, v in a.items() if len(v) == n}
GM = _boe_annual('boe_gross_mortgage_2026-11-11.csv', 'LPMVTVC')
_gb, _net = _boe_annual('boe_gross_business_2026-11-11.csv', 'RPMZ8Y4'), _boe_annual('boe_m4_2026-11-09.csv', 'LPMVWNQ')
_stk = f4.S[('Non-financial businesses', 'lending')]
RUNOFF = sum((_gb[y] - _net[y]) / _stk[y] for y in (2012, 2013, 2014)) / 3
GB = {y: (_gb[y] if y in _gb else _net[y] + RUNOFF * _stk[y]) for y in range(2008, 2025)}
def _timing(F, kind):
    if kind == 'same': return {y: F[y] for y in Y}
    return {y: sum(F[t] for t in (y - 2, y - 1, y) if t in F) / sum(1 for t in (y - 2, y - 1, y) if t in F) for y in Y}
NRDEF = {'non-banks only': ALT['non-residents, all instruments'], 'plus other foreign banks, net': ALT['non-banks gross + net position with other banks'],
         'plus other foreign banks, gross': ALT['non-residents excl. own offices, all instruments'], 'plus own offices': _all}
FLOWROWS = []
for nm, nr in NRDEF.items():
    I[f'STOCK | {nm}'] = index({**Q, 'Non-resident non-banks': nr}, w09)
    for kind in ('same', 'phil'):
        Qf = {'Households': {y: Q['Households'][y] + _timing(GM, kind)[y] for y in Y}, 'Non-financial firms': {y: Q['Non-financial firms'][y] + _timing(GB, kind)[y] for y in Y}, 'Non-resident non-banks': nr}
        I[f'FLOW {kind} | {nm}'] = index(Qf, w09)

def report():
    print('2009 purchases of the banking product, GBP bn: ' + ', '.join(f"{g} {w09[g]/1e3:.1f} ({100*w09[g]/sum(w09[x] for x in G):.0f}%)" for g in G) + f"; financial industries (excluded) {w09['_financial']/1e3:.1f}")
    print('average 2009-24 shares: ' + ', '.join(f"{g} {100*wavg[g]/sum(wavg.values()):.0f}%" for g in G))
    print(f"\n{'balances (credit + deposits)':44}{'2009 bn':>9}{'2024 bn':>9}{'nominal':>9}{'real':>8}{'09-15':>8}{'15-24':>8}")
    for g, s in {**Q, **ALT}.items():
        r = real(s); print(f"{g:44}{s[B]/1e3:9.0f}{s[2024]/1e3:9.0f}{lp(s):+9.1f}{lp(r):+8.1f}{lp(r,B,2015):+8.1f}{lp(r,2015,2024):+8.1f}")
    print(f"   non-resident non-banks by side, real: loans {lp(real(nrC)):+.1f}, deposits {lp(real(nrL)):+.1f}")
    for sec, lab in (('B', 'banks'), ('I', 'of which own offices'), ('N', 'non-banks')):
        c, l = series('C', 'A', sec, False), series('L', 'A', sec, False)
        print(f"   cross-border positions, all instruments, {lab:22} 2009 {(c[B]+l[B])/1e3:6.0f}bn  2024 {(c[2024]+l[2024])/1e3:6.0f}bn")
    def cum(pos, sec, a, b):
        S, F = bis[('S', pos, 'A', sec)], bis[('F', pos, 'A', sec)]; lvl = S[(a, 4)]; l0 = lvl
        for y in range(a + 1, b + 1):
            for q in range(1, 5): lvl += F[(y, q)]
        return l0, lvl
    for sec, lab in (('F', 'non-bank financial'), ('P', 'non-financial'), ('N', 'all non-banks')):
        a0, a1 = cum('C', sec, 2014, 2024); b0, b1 = cum('L', sec, 2014, 2024)
        print(f"   end-2014 to end-2024, constant FX, all instruments, {lab:20} USD {(a0+b0)/1e3:6.0f}bn -> {(a1+b1)/1e3:6.0f}bn ({100*math.log((a1+b1)/(a0+b0)):+.1f} nominal log pts)")
    print(f"\nrun-off share used for the 2008-11 business backcast: {RUNOFF:.3f}")
    print('gross mortgage lending, bn: ' + ', '.join(f"{y} {GM[y]/1e3:.0f}" for y in (2008, 2009, 2012, 2015, 2019, 2021, 2024)))
    print('gross business lending, bn: ' + ', '.join(f"{y} {GB[y]/1e3:.0f}{'*' if y not in _gb else ''}" for y in (2008, 2009, 2010, 2011, 2012, 2015, 2019, 2021, 2024)) + '   (* backcast)')
    for kind in ('same', 'phil'):
        a, b = _timing(GM, kind), _timing(GB, kind)
        print(f"   timing {kind}: mortgage flow real 2009-24 {lp(real(a)):+.1f} (share of household quantity {100*a[B]/(Q['Households'][B]+a[B]):.0f}% -> {100*a[2024]/(Q['Households'][2024]+a[2024]):.0f}%); business flow real {lp(real(b)):+.1f} (share {100*b[B]/(Q['Non-financial firms'][B]+b[B]):.0f}% -> {100*b[2024]/(Q['Non-financial firms'][2024]+b[2024]):.0f}%)")
    print(f"\n{'index, log points from 2009':46}" + ''.join(f"{y:>7}" for y in (2012, 2015, 2019, 2021, 2024)))
    for k, s in I.items(): print(f"{k:46}" + ''.join(f"{lp(s,B,y):+7.1f}" for y in (2012, 2015, 2019, 2021, 2024)))
    with open(os.path.join(paths.SER, 'customer_weighted_index.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['year', 'gdp_deflator_2009=1'] + [f'{g}, GBP mn nominal' for g in G] + [f'ALT {g}, GBP mn nominal' for g in ALT] + [f'index: {k}' for k in I])
        for y in Y: w.writerow([y, round(P[y], 5)] + [round(Q[g][y]) for g in G] + [round(ALT[g][y]) for g in ALT] + [round(I[k][y], 5) for k in I])
    print('wrote output/series/customer_weighted_index.csv')
