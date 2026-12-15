#!/usr/bin/env python3
"""Table B.2 (online appendix): Domar Decomposition of TFP Growth -- measured UK TFP
growth split into each sector's size-weighted contribution, on the Table 1 inputs.

    python code/tableB2.py

g(A) = sum_i [cY_it - s_{i,t-1}(theta dln K_it + (1-theta) dln L_it)] + cY_wedge + resid

cY_it: industry i's share of the exact log growth of real GDP (ABMI), allocated in
proportion to arithmetic Laspeyres contributions w_{i,t-1}(V_it/V_i,t-1 - 1), with
w = previous-year current-price GVA / nominal GDP; the wedge (taxes less subsidies)
uses NTAO volume and weight (YBHA - total GVA)/YBHA, as in Table 1.
Inputs exactly as in Table 1's removal: K_i = PIM aggregate K x industry share of the
published net capital stock; L_i = total hours L x section hours share;
division 64: K x section-K share x 64's within-K hours share, and measured 64 hours.
resid = input reallocation (VA-share weights on inputs vs aggregate inputs).
Writes output/tables/tableB2.tex (the table as printed) and tableB2.csv (every section,
the wedge and the residual)."""
import csv, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import paths
import removal as M

secs, cp, cv, dcp, dcv = M.parse_low_level_aggregates(paths.LLA)
nk = M.parse_net_capital_stock(paths.STOCKS)
sh = M.parse_section_hours_shares(paths.OPH_AUG)
dh = M.parse_division_hours_shares(paths.DIVOPH)
sh = M.split_s_and_t(sh, dh)
hours = M.parse_hours_total_component(paths.OPH_NOV)
ntao = M.parse_ons_timeseries_csv(paths.NTAO)
ngdp = M.parse_ons_timeseries_csv(paths.YBHA)
rgdp = M.parse_ons_timeseries_csv(paths.ABMI)
ngfcf = M.parse_ons_timeseries_csv(paths.NPQS)
TH = M.THETA
yrs = np.arange(M.PIM_START, M.END + 1); idx = {y: i for i, y in enumerate(yrs)}
Yr = np.array([rgdp[y] for y in yrs], float)
P = np.array([ngdp[y] for y in yrs], float) / Yr
K = M.pim(np.array([ngfcf[y] for y in yrs], float) / P, M.DELTA, Yr, len(yrs))
L = np.array([hours.get(y, np.nan) for y in yrs], float)
A = M.tfp(Yr, K, L)
clamp = lambda d, y: d[min(max(y, min(d)), max(d))]
Kt = lambda y: K[idx[y]]; Lt = lambda y: L[idx[y]]
kshare = lambda s, y: nk[s][y] / nk['TOTAL'][y]
def Ki(s, y):
    if s == '64':
        d = clamp(dh, y); return Kt(y) * kshare('K', y) * d['64'] / (d['64'] + d['65'] + d['66'])
    return Kt(y) * kshare(s, y)
def Li(s, y):
    return Lt(y) * (clamp(dh, y)['64'] if s == '64' else clamp(sh, y)[s] / 100.0)
def arith(s, y):
    if s == 'W':
        return (ngdp[y-1] - cp[y-1]['TOT']) / ngdp[y-1] * (ntao[y] / ntao[y-1] - 1)
    return cp[y-1][s] / ngdp[y-1] * (cv[y][s] / cv[y-1][s] - 1)
comps = secs + ['W']
def cY(s, y):
    return np.log(rgdp[y] / rgdp[y-1]) * arith(s, y) / sum(arith(c, y) for c in comps)
def term(s, y):
    if s == 'W': return cY('W', y)
    if s == '64':
        a64 = dcp[y-1]['64'] / ngdp[y-1] * (dcv[y]['64'] / dcv[y-1]['64'] - 1)
        out = cY('K', y) * a64 / arith('K', y); w = dcp[y-1]['64'] / ngdp[y-1]
    else:
        out = cY(s, y); w = cp[y-1][s] / ngdp[y-1]
    dl = lambda a, b: np.log(a / b) if a > 0 and b > 0 else 0.0   # T has no capital stock
    return out - w * (TH * dl(Ki(s, y), Ki(s, y-1)) + (1 - TH) * dl(Li(s, y), Li(s, y-1)))
W = M.WINDOWS
avg = lambda f, a, b: 100 * sum(f(y) for y in range(a + 1, b + 1)) / (b - a)
gA = {w: 100 * np.log(A[idx[w[1]]] / A[idx[w[0]]]) / (w[1] - w[0]) for w in W}
C = {s: {w: avg(lambda y: term(s, y), *w) for w in W} for s in secs + ['64', 'W']}
res = {w: gA[w] - sum(C[s][w] for s in secs + ['W']) for w in W}
for w in W:
    chk = avg(lambda y: sum(cY(c, y) for c in comps), *w)
    print('chain check', w, round(chk, 4), round(100*np.log(rgdp[w[1]]/rgdp[w[0]])/(w[1]-w[0]), 4))
print(f'{"":36}{"97-08":>8}{"09-24":>8}{"chg":>8}')
for s in sorted(secs, key=lambda s: C[s][W[1]] - C[s][W[0]]):
    print(f'{s} {M.NAMES[s]:<34}{C[s][W[0]]:+8.2f}{C[s][W[1]]:+8.2f}{C[s][W[1]]-C[s][W[0]]:+8.2f}')
    if s == 'K':
        print(f'  of which 64{"":<23}{C["64"][W[0]]:+8.2f}{C["64"][W[1]]:+8.2f}{C["64"][W[1]]-C["64"][W[0]]:+8.2f}')
for nm, d in [('wedge', C['W']), ('reallocation resid', res), ('TFP', gA)]:
    print(f'{nm:<36}{d[W[0]]:+8.2f}{d[W[1]]:+8.2f}{d[W[1]]-d[W[0]]:+8.2f}')
with open(os.path.join(paths.TAB, 'tableB2.csv'), 'w', newline='') as fh:
    wr = csv.writer(fh); wr.writerow(['row', 'c_1997_2008', 'c_2009_2024'])
    for s in secs + ['64', 'W']: wr.writerow([s, f'{C[s][W[0]]:.4f}', f'{C[s][W[1]]:.4f}'])
    wr.writerow(['RESID', f'{res[W[0]]:.4f}', f'{res[W[1]]:.4f}'])
    wr.writerow(['TFP', f'{gA[W[0]]:.4f}', f'{gA[W[1]]:.4f}'])

# ---- the table as printed: seven sections and banking; every other section, the
# taxes-less-subsidies wedge and the reallocation of inputs are in the "all other" row
SHOWN = ['C', 'J', 'K', '64', 'L', 'B', 'D', 'Q']
DAG = {'Q', 'P', 'O', 'L'}
other = {w: gA[w] - sum(C[s][w] for s in SHOWN if s != '64') for w in W}
def fmt(x):
    x = round(x, 2)
    return '$0.00$' if x == 0 else f'${x:+.2f}$'
def row(lab, d):
    return f'{lab:<42} & {fmt(d[W[0]])} & {fmt(d[W[1]])} & {fmt(round(d[W[1]], 2) - round(d[W[0]], 2))} \\\\'
def label(s):
    if s == '64':
        return '\\quad of which division 64 (banking)'
    return s + ' \\enspace ' + M.NAMES[s].replace('&', '\\&') + ('$^\\dagger$' if s in DAG else '')
tex = ['\\begin{table}[H]',
       '\\protect\\caption{Domar Decomposition of TFP Growth (pp per Year)\\label{tab:domar}}',
       '\\begin{centering}', '\\begin{tabular}{lccc}', '\\toprule',
       ' & 1997--2008 & 2009--2024 & Change \\\\', '\\midrule']
tex += [row(label(s), C[s]) for s in SHOWN]
tex += [row('All other sections', other), '\\midrule', row('Published TFP growth', gA),
        '\\bottomrule', '\\end{tabular}', '\\par\\end{centering}', '\\vspace{4pt}',
        '\\begin{minipage}{\\textwidth}\\footnotesize\\setstretch{1}',
        'Each entry is the sector\'s size-weighted contribution to aggregate TFP growth. Contributions sum to the '
        'last row up to rounding. ``All other sections\'\' includes the taxes-less-subsidies wedge and the reallocation '
        'of inputs across industries. A negative entry lowers TFP growth, as in Table~\\ref{tab:1}. Daggers denote '
        'non-market output or imputed rents.',
        '\\end{minipage}',
        '\\end{table}']
with open(os.path.join(paths.TAB, 'tableB2.tex'), 'w') as fh:
    fh.write('\n'.join(tex) + '\n')
print('all other sections', {w: round(other[w], 4) for w in W})
print('wrote output/tables/tableB2.tex and tableB2.csv')
