#!/usr/bin/env python3
"""Table B.1 (online appendix): Main Estimates under Alternative theta and delta.

    python code/tableB1.py

Measured TFP growth, TFP growth net of division 64 and the banking drag when the
capital share (theta) and the depreciation rate (delta) take other values. Reruns
the Table 1 construction (lib/removal.py) with the two constants changed; nothing
else changes. The alternative values are the calibrations of Section 2.2
(lib/calibration.py): theta = 0.41 (factor income shares, mixed income and net
taxes allocated in proportion), theta = 0.32 (excluding also the surplus imputed
to owner-occupiers and government) and delta = 0.072 (consumption of fixed capital
over the net stock), rounded as printed; delta = 0.03 is added for symmetry.

Writes output/tables/tableB1.tex (the table as printed) and tableB1.csv, and the
calibration itself: output/series/calibration_theta_delta.csv."""
import contextlib
import csv
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import calibration
import paths
import removal as M


def grid():
    cal = calibration.calibrate()
    th_low = round(cal['theta_excluding_imputed_surplus'], 2)          # 0.32
    th_high = round(cal['theta_proportional'], 2)                      # 0.41
    de_cal = round(cal['delta_cfc_over_net_stock_pct'] / 100, 3)       # 0.072
    th0, de0, de_sym = 1 / 3, 0.05, 0.03
    return [(th0, de0), (th_low, de0), (th_high, de0), (th0, de_cal), (th0, de_sym),
            (th_low, de_cal), (th_high, de_cal)]


def run():
    """One row per (theta, delta): theta, delta, TFP growth on the two windows, the same
    net of division 64, division 64's net effect on the two windows, section K's after 2009."""
    rows = []
    theta0, delta0 = M.THETA, M.DELTA
    try:
        for th, de in grid():
            M.THETA, M.DELTA = th, de
            res, gA = M.compute()
            g0, g1 = gA[M.WINDOWS[0]], gA[M.WINDOWS[1]]
            e0, e1 = res['64']
            rows.append((th, de, g0, g1, g0 - e0, g1 - e1, e0, e1, res['K'][1]))
    finally:
        M.THETA, M.DELTA = theta0, delta0
    return rows


def main():
    rows = run()
    for th, de, g0, g1, n0, n1, e0, e1, k1 in rows:
        print(f'theta={th:.3f} delta={de:.3f}  TFP {g0:.2f} {g1:.2f}  net64 {n0:.2f} {n1:.2f}  '
              f'e64 {e0:+.2f} {e1:+.2f}  eK09 {k1:+.2f}')
    with open(os.path.join(paths.TAB, 'tableB1.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['theta', 'delta', 'tfp_97_08', 'tfp_09_24', 'net64_97_08', 'net64_09_24',
                    'e64_97_08', 'e64_09_24', 'eK_09_24'])
        for x in rows:
            w.writerow([f'{v:.4f}' for v in x])
    thl = {1/3: '$1/3$'}
    base, low, high, cal_d, sym = rows[0], rows[1], rows[2], rows[3], rows[4]
    tex = ['\\begin{table}[H]', '\\centering\\small',
           '\\caption{Main Estimates under Alternative $\\theta$ and $\\delta$ (Percent per Year)\\label{tab:params}}',
           '\\begin{tabular}{ccccccc}', '\\toprule',
           '$\\theta$ & $\\delta$ & \\multicolumn{2}{c}{TFP} & \\multicolumn{2}{c}{Net of 64}',
           '& Drag \\\\', '\\cmidrule(lr){3-4}\\cmidrule(lr){5-6}',
           ' & & 97--08 & 09--24 & 97--08 & 09--24 & 09--24 \\\\', '\\midrule']
    tex += [f'{thl.get(a, f"${a:g}$"):<7} & ${b:g}$ & ${c:.2f}$ & ${d:.2f}$ & ${e:.2f}$ & ${f:.2f}$ & ${h:+.2f}$ \\\\'
            for a, b, c, d, e, f, g, h, k in rows]
    tex += ['\\bottomrule', '\\end{tabular}', '',
            '\\vspace{4pt}', '\\begin{minipage}{\\textwidth}\\footnotesize\\setstretch{1}',
            'The first row reports the baseline. The TFP columns are average annual growth of aggregate TFP; '
            'the Net of 64 columns are the same without division 64. Drag is banking\'s net effect over '
            '2009--2024, the difference between the two (percentage points per year). '
            f'The capital shares {low[0]:g} and {high[0]:g} and the depreciation rate {cal_d[1]:g} are those of '
            f'Section~\\ref{{sec:inputs}}; $\\delta = {sym[1]:g}$ is included for symmetry.',
            '\\end{minipage}', '\\end{table}']
    with open(os.path.join(paths.TAB, 'tableB1.tex'), 'w') as fh:
        fh.write('\n'.join(tex) + '\n')
    with contextlib.redirect_stdout(io.StringIO()):
        calibration.write_series()
    print('wrote output/tables/tableB1.tex, tableB1.csv and output/series/calibration_theta_delta.csv')


if __name__ == '__main__':
    main()
