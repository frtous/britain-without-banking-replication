#!/usr/bin/env python3
"""Figure 3: Decomposing the Banking Drag, 2009-2024.

    python code/figure3.py

Left panel: banking's effect on measured UK TFP split into value added, capital
and hours, cumulative from 2009, on exactly the Table 1 inputs (lib/removal.py).
Exact identity in logs:

    drag = [g(Y) - g(Y^-64)] - theta [g(K) - g(K^-64)] - (1 - theta) [g(L) - g(L^-64)].

Right panel: real gross output and real intermediate consumption of banking
(division 64) and of the rest of the economy, 2009-2024, log points (2009 = 0),
from the supply and use tables (lib/sut_banking_vs_rest.py): an aggregate of
industries is chained with previous-year current-price weights.

Writes output/series/figure3_channels.csv (left panel), figure3_ic_go.csv (right
panel) and ic_go_by_industry.csv (the same two changes, 2009-2024, for each of the
102 industries of the supply and use tables, quoted in Section 4), and the figure,
drawn from the two series files: output/figures/figure3.png (black and white, as
in the paper) and figure3_colour.png."""
import csv
import os
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import figstyle
import paths
import removal as m
import sut_banking_vs_rest as s


def channels():
    """Left panel: the three channels and the total, cumulative from 2009."""
    secs, cp, cv, dcp, dcv = m.parse_low_level_aggregates(paths.LLA)
    nk = m.parse_net_capital_stock(paths.STOCKS)
    dh = m.parse_division_hours_shares(paths.DIVOPH)
    Ltot = m.parse_hours_total_component(paths.OPH_NOV)
    ngdp = m.parse_ons_timeseries_csv(paths.YBHA)
    rgdp = m.parse_ons_timeseries_csv(paths.ABMI)
    ngfcf = m.parse_ons_timeseries_csv(paths.NPQS)
    ntao = m.parse_ons_timeseries_csv(paths.NTAO)
    TH = m.THETA
    yrs = np.arange(m.PIM_START, m.END + 1); idx = {y: i for i, y in enumerate(yrs)}
    Y = np.array([rgdp[y] for y in yrs]); P = np.array([ngdp[y] for y in yrs]) / Y
    K = m.pim(np.array([ngfcf[y] for y in yrs]) / P, m.DELTA, Y, len(yrs))
    L = np.array([Ltot.get(y, np.nan) for y in yrs])
    clamp = lambda d, y: d[min(max(y, min(d)), max(d))]
    # complement output without division 64 (same chain as Table 1)
    keep = [x for x in secs if x != 'K']; years = list(range(1997, m.END + 1)); lvl = {1997: 1.0}
    for y in years[1:]:
        w = {x: cp[y-1][x] for x in keep}; g = {x: cv[y][x] / cv[y-1][x] for x in keep}
        for d in ('65', '66'):
            w[d] = dcp[y-1][d]; g[d] = dcv[y][d] / dcv[y-1][d]
        w['W'] = ngdp[y-1] - cp[y-1]['TOT']; g['W'] = ntao[y] / ntao[y-1]
        lvl[y] = lvl[y-1] * sum(w[k] * g[k] for k in w) / sum(w.values())
    Yc = np.array([lvl.get(y, np.nan) for y in yrs])
    r = np.array([clamp(dh, y)['64'] / sum(clamp(dh, y)[d] for d in ('64', '65', '66')) for y in yrs])
    sK = np.nan_to_num(np.array([nk['K'].get(y, np.nan) / nk['TOTAL'][y] if y in nk['TOTAL'] else np.nan for y in yrs]))
    Kc = K * (1 - sK * r); Lc = L * (1 - np.array([clamp(dh, y)['64'] for y in yrs]))
    xs = list(range(2009, m.END + 1))
    cum = lambda a, b: np.array([100 * (np.log(a[idx[y]] / a[idx[2009]]) - np.log(b[idx[y]] / b[idx[2009]])) for y in xs])
    out_c = cum(Y, Yc); cap_c = -TH * cum(K, Kc); hrs_c = -(1 - TH) * cum(L, Lc); drag = out_c + cap_c + hrs_c
    A = Y / (K ** TH * L ** (1 - TH)); Ac = Yc / (Kc ** TH * Lc ** (1 - TH)); chk = cum(A, Ac)
    assert np.max(np.abs(drag - chk)) < 1e-9
    with open(os.path.join(paths.SER, 'figure3_channels.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['year', 'value_added', 'capital', 'hours', 'drag'])
        for i, y in enumerate(xs): w.writerow([y] + [f'{v[i]:.4f}' for v in (out_c, cap_c, hrs_c, drag)])
    for i, y in enumerate(xs):
        if y in (2010, 2015, 2019, 2020, 2024):
            print(y, 'output %+.2f capital %+.2f hours %+.2f drag %+.2f' % (out_c[i], cap_c[i], hrs_c[i], drag[i]))
    print('per year 2009-24: output %+.3f capital %+.3f hours %+.3f drag %+.3f' % tuple(v[-1] / 15 for v in (out_c, cap_c, hrs_c, drag)))


def ic_go():
    """Right panel: real intermediate consumption and gross output, banking and the rest."""
    with open(os.path.join(paths.SER, 'figure3_ic_go.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['year', 'ic_banking', 'ic_rest', 'go_banking', 'go_rest'])
        for i, y in enumerate(s.Y): w.writerow([y] + [f'{v[i]:.4f}' for v in (s.icB, s.icR, s.goB, s.goR)])
    with open(os.path.join(paths.SER, 'ic_go_by_industry.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['industry', 'real_ic_2009_24', 'real_go_2009_24', 'go_cp_2009'])
        for p in s.pts: w.writerow([p[0], round(p[1], 1), round(p[2], 1), round(p[3])])
    print('IC banking %+.1f rest %+.1f; GO banking %+.1f rest %+.1f' % (s.icB[-1], s.icR[-1], s.goB[-1], s.goR[-1]))


def read(name):
    with open(os.path.join(paths.SER, name), newline='') as f:
        return list(csv.DictReader(f))


def figure(st, out):
    """Both panels, drawn from the two series files; st is figstyle.BW or figstyle.COLOUR."""
    DASH = figstyle.DASH
    ch = read('figure3_channels.csv')
    xs = [int(r['year']) for r in ch]
    col = lambda k: np.array([float(r[k]) for r in ch])
    ig = read('figure3_ic_go.csv')
    g = lambda k: np.array([float(r[k]) for r in ig])
    END = xs[-1]
    assert xs == [int(r['year']) for r in ig] and xs[0] == 2009 and END == 2024
    # the note under the figure says that the three channels sum to the total
    assert np.max(np.abs(col('value_added') + col('capital') + col('hours') - col('drag'))) < 2e-4

    plt.rcdefaults()
    plt.rcParams.update({'font.size': 11.5})
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.4, 5.3))
    ends = []
    for y_, lab, c, lw, ls in ((col('value_added'), 'Value added', st['va'], 2.4, '-'),
                               (col('capital'), 'Capital', st['cap'], 2.4, '-'),
                               (col('hours'), 'Hours', st['hrs'], 2.4, st['hrs_ls']),
                               (col('drag'), 'Total drag', st['drag'], 2.8, DASH)):
        a1.plot(xs, y_, color=c, lw=lw, ls=ls, label=lab)
        a1.annotate(f'{y_[-1]:+.1f}', (xs[-1], y_[-1]), color=c, fontsize=10, xytext=(5, 0),
                    textcoords='offset points', va='center')
        ends.append(f'{y_[-1]:+.1f}')
    a1.set_title("Banking's effect on measured TFP, by channel", fontsize=13)
    a1.set_ylabel('Cumulative effect on measured TFP, log points, 2009 = 0')
    a1.legend(frameon=False, fontsize=10, loc='lower left', handlelength=st['hl4'])
    ends.append('|')
    for k, lab, c, ls in (('go_banking', 'Banking, gross output', st['bank'], '-'),
                          ('ic_banking', 'Banking, intermediate consumption', st['bank'], DASH),
                          ('go_rest', 'Rest of the economy, gross output', st['rest'], '-'),
                          ('ic_rest', 'Rest of the economy, intermediate consumption', st['rest'], DASH)):
        y = g(k)
        a2.plot(xs, y, color=c, lw=2.4, ls=ls, label=lab)
        a2.annotate('%+.0f' % y[-1], (xs[-1], y[-1]), color=c, fontsize=10, xytext=(5, 0),
                    textcoords='offset points', va='center')
        ends.append('%+.0f' % y[-1])
    a2.set_title('Real gross output and intermediate consumption', fontsize=13)
    a2.set_ylabel('Log points, 2009 = 0')
    a2.set_ylim(-25, 42)
    a2.legend(frameon=False, fontsize=10, loc='upper left', handlelength=3.2)
    for ax in (a1, a2):
        ax.axhline(0, color='gray', lw=0.8)
        ax.set_xlim(2009, END + 1.6)
        ax.set_xticks(range(2009, END + 1, 3))
        ax.grid(alpha=0.22)
    plt.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)
    if st['grey']:
        figstyle.to_grey(out, out)
    print('wrote', os.path.relpath(out, paths.ROOT), '| end values:', ' '.join(ends))


if __name__ == '__main__':
    channels()
    ic_go()
    figure(figstyle.BW, os.path.join(paths.FIG, 'figure3.png'))
    figure(figstyle.COLOUR, os.path.join(paths.FIG, 'figure3_colour.png'))
