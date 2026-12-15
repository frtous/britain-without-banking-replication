#!/usr/bin/env python3
"""Figure B.2 (online appendix): The Banking Industry and the Banking Product, 2009-2024 --
output of the banking PRODUCT (CPA 64, whoever produces it) and gross
output of the banking INDUSTRY (division 64, whatever it produces), 2009-2024.
Left: current prices, GBP bn. Right: real (chained volume), log points, 2009 = 0.
Source: ONS supply and use of products and industry GVA, Blue Book 2026 (Table 1 P1 CPA_K64; Table 2 P1 K64).

    python code/figureB2.py

Writes output/series/figureB2_product_vs_industry.csv and the figure:
output/figures/figureB2.png (black and white, as in the paper: the colour drawing
converted to greyscale) and figureB2_colour.png."""
import os, sys, csv, math
import numpy as np, openpyxl
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import figstyle
import paths
wb = openpyxl.load_workbook(paths.SUT_SERIES, read_only=True, data_only=True)
def table(name, kc):
    rows = list(wb[name].iter_rows(values_only=True)); h = next(i for i, r in enumerate(rows) if r[0] == 'Price')
    ys = [int(str(c)) for c in rows[h][kc + 1:] if c is not None]; T = {}
    for r in rows[h + 1:]:
        if r[0] is None: continue
        T[tuple(str(x).strip() for x in r[:kc])] = {y: float(v) for y, v in zip(ys, r[kc + 1:]) if v not in (None, '')}
    return T
T1, T2 = table('Table 1', 4), table('Table 2', 3)
xs = list(range(2009, 2025))
pc, pv = T1[('CP', 'P1', 'S1', 'CPA_K64')], T1[('CVM', 'P1', 'S1', 'CPA_K64')]
ic, iv = T2[('CP', 'P1', 'K64')], T2[('CVM', 'P1', 'K64')]
with open(os.path.join(paths.SER, 'figureB2_product_vs_industry.csv'), 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['year', 'product_output_cp', 'industry_output_cp', 'ratio_cp', 'product_output_cvm', 'industry_output_cvm'])
    for y in xs: w.writerow([y, f'{pc[y]:.0f}', f'{ic[y]:.0f}', f'{pc[y]/ic[y]:.3f}', f'{pv[y]:.0f}', f'{iv[y]:.0f}'])
PRODC, INDC = '#2a6f97', '#c1440e'
plt.rcParams.update({'font.size': 11.5})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.4, 5.3))
a1.plot(xs, [ic[y] / 1e3 for y in xs], color=INDC, lw=2.6, label='Division 64 (industry) gross output')
a1.plot(xs, [pc[y] / 1e3 for y in xs], color=PRODC, lw=2.6, ls=(0, (5, 2)), label='Banking product (CPA 64) output')
a1.set_title('Current prices', fontsize=13); a1.set_ylabel('GBP billion'); a1.legend(frameon=False, fontsize=10, loc='upper left')
L = lambda d: [100 * math.log(d[y] / d[2009]) for y in xs]
for d, c, ls in ((iv, INDC, '-'), (pv, PRODC, (0, (5, 2)))):
    y_ = L(d); a2.plot(xs, y_, color=c, lw=2.6, ls=ls)
    a2.annotate(f'{y_[-1]:+.0f}', (xs[-1], y_[-1]), color=c, fontsize=10, xytext=(5, 0), textcoords='offset points', va='center')
a2.set_title('Real (chained volume), 2009 = 0', fontsize=13); a2.set_ylabel('Log points'); a2.axhline(0, color='gray', lw=0.8)
for ax in (a1, a2): ax.grid(alpha=0.22); ax.set_xlim(2009, 2025.2); ax.set_xticks(range(2009, 2025, 3))
plt.tight_layout(); p = os.path.join(paths.FIG, 'figureB2_colour.png'); plt.savefig(p, dpi=200)
figstyle.to_grey(p, os.path.join(paths.FIG, 'figureB2.png')); print('wrote output/figures/figureB2.png and figureB2_colour.png')
for y in xs: print(y, 'product %6.1f  industry %6.1f  ratio %.3f | real: product %+6.1f industry %+6.1f' % (pc[y]/1e3, ic[y]/1e3, pc[y]/ic[y], 100*math.log(pv[y]/pv[2009]), 100*math.log(iv[y]/iv[2009])))
