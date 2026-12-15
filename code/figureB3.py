#!/usr/bin/env python3
"""Figure B.3 (online appendix): UK TFP under Alternative Measures of Bank Output,
2009-2024 -- the TFP level (2009 = 100) in the national accounts, in the economy
without banking, and under the twelve alternative measures of bank output of
Table 2 (computed in lib/alternatives.py, as for Table 2).

    python code/figureB3.py

Writes output/series/figureB3_alternatives_paths.csv (TFP level by year, 2009 = 100,
one column per row of Table 2) and figureB3_alternatives_growth.csv (average growth,
2009-2024, of each), from which the figure is drawn: output/figures/figureB3.png
(black and white, as in the paper: the colour drawing converted to greyscale) and
figureB3_colour.png."""
import os, sys, csv
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import alternatives as AL
import figstyle
import paths
# ---- the series: every row of Table 2, as a path and as average growth
with open(os.path.join(paths.SER, 'figureB3_alternatives_paths.csv'), 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['year'] + [f"{x[0]} | {x[1]}".rstrip(' |') for x in AL.ROWS] + [AL.WB])
    for i, y in enumerate(range(2009, 2025)): w.writerow([y] + [round(100 * x[5][i], 3) for x in AL.ROWS] + [round(100 * AL.path_without[i], 3)])
with open(os.path.join(paths.SER, 'figureB3_alternatives_growth.csv'), 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['measure', 'variant', 'UK TFP growth 2009-24 pct per year'])
    for x in AL.ROWS: w.writerow([x[0], x[1], round(x[4], 4)])
    w.writerow([AL.WB, '', round(AL.growth_without, 4)])
# ---- the figure, drawn from the two files
r = list(csv.reader(open(os.path.join(paths.SER, 'figureB3_alternatives_paths.csv')))); hdr = r[0]; Y = [int(x[0]) for x in r[1:]]
P = {c: [float(x[j]) for x in r[1:]] for j, c in enumerate(hdr) if j}
G = {}
for x in list(csv.reader(open(os.path.join(paths.SER, 'figureB3_alternatives_growth.csv'))))[1:]:
    G[f"{x[0]} | {x[1]}".rstrip(' |')] = float(x[2])
FAM = [('Deflated balances', ['Deflated balances']), ('General-price deflation', ['General-price deflation']),
       ('Customer-weighted balances', ['Customer-weighted balances, stocks', 'Customer-weighted balances, stocks and new lending']), ('Activity counts', ['Activity counts'])]
alt = [c for c in P if c not in ('National accounts', 'Economy without banking')]
assert len(alt) == 12, len(alt)
lo = [min(P[c][i] for c in alt) for i in range(len(Y))]; hi = [max(P[c][i] for c in alt) for i in range(len(Y))]
INK, MUTED, GRID, REST, BAND = '#1f1f1e', '#6b6a64', '#e6e5e0', '#2a78d6', '#8a8983'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.edgecolor': MUTED, 'xtick.color': MUTED, 'ytick.color': MUTED})  # DejaVu Sans is matplotlib's default; set explicitly so the figure matches the others on any machine
# the plot area is 5.3in wide so that the longest family label fits in the right margin
fig = plt.figure(figsize=(9.5, 5.6)); a = fig.add_axes([0.07, 0.09, 5.3 / 9.5, 0.86])
a.grid(axis='y', color=GRID, lw=0.8); a.set_axisbelow(True)
for s in ('top', 'right'): a.spines[s].set_visible(False)
a.fill_between(Y, lo, hi, color=BAND, alpha=0.28, lw=0, label='Range of the alternative measures of bank output')
a.plot(Y, P['Economy without banking'], color=REST, lw=2.2, ls=(0, (5, 2)), label=f"Economy without banking ({G['Economy without banking']:.2f}% a year)")
a.plot(Y, P['National accounts'], color=INK, lw=2.4, label=f"National accounts ({G['National accounts']:.2f}% a year)")
a.set_xlim(2009, 2024); a.set_xticks([2009, 2012, 2015, 2018, 2021, 2024]); a.set_ylim(99, 116); a.set_yticks(range(100, 116, 2))
a.set_ylabel('UK total factor productivity, 2009 = 100', color=MUTED)
h, l = a.get_legend_handles_labels(); o = [2, 1, 0]
a.legend([h[i] for i in o], [l[i] for i in o], loc='upper left', frameon=False, fontsize=9, handlelength=2.6)
# right margin: 2024 range of each family, with the range of average growth
spec = []
for k, (nm, pre) in enumerate(FAM):
    cs = [c for c in alt if c.split(' | ')[0] in pre]; v = [P[c][-1] for c in cs]; g = [G[c] for c in cs]
    spec.append((nm, min(v), max(v), min(g), max(g), len(cs)))
want = sorted(spec, key=lambda s: -(s[1] + s[2]) / 2)
# label heights set by hand so that leaders do not cross marks (the customer-weighted range and the general-price point sit at the same level)
LAB = {'Activity counts': lambda v0, v1: (v0 + v1) / 2, 'Customer-weighted balances': lambda v0, v1: v1 - 0.08,
       'General-price deflation': lambda v0, v1: v0 - 0.50, 'Deflated balances': lambda v0, v1: (v0 + v1) / 2}
for k, s in enumerate(want):
    x = 2024.45 + 0.42 * k; nm, v0, v1, g0, g1, n = s; yl = LAB[nm](v0, v1); ya = min(max(yl, v0), v1)
    if v1 - v0 > 0.05: a.plot([x, x], [v0, v1], color=INK, lw=3.2, solid_capstyle='butt', clip_on=False)
    else: a.plot([x], [(v0 + v1) / 2], marker='o', ms=5, color=INK, clip_on=False)
    a.plot([x + 0.12, 2026.25], [ya, yl], color=MUTED, lw=0.6, clip_on=False)
    rng = f"{g0:.2f}" if round(g1, 2) == round(g0, 2) else f"{g0:.2f}–{g1:.2f}"
    a.annotate(f"{nm}  {rng}", (2026.35, yl), fontsize=9, color=INK, va='center', annotation_clip=False)
a.annotate('Alternative measures, 2024 level\nand average growth, % a year', (2024.35, 115.1), fontsize=9, color=MUTED, va='center', annotation_clip=False)
out = os.path.join(paths.FIG, 'figureB3_colour.png'); fig.savefig(out, dpi=200)
figstyle.to_grey(out, os.path.join(paths.FIG, 'figureB3.png')); print('wrote output/figures/figureB3.png and figureB3_colour.png')
for s in spec: print(s)
print('band 2024:', round(lo[-1], 3), round(hi[-1], 3))
print('lower edge by year:', [(y, min(alt, key=lambda c: P[c][i]).split(' | ')[0]) for i, y in enumerate(Y)][1:])
