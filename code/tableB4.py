#!/usr/bin/env python3
"""Table B.4 (online appendix): Net Effect of Each Section on Growth of Output per
Hour -- the net effect of each section, and of division 64, on measured growth of
output per hour. Output per hour is the Table 1 residual with theta = 0, so
capital drops out: e_i = g(Y/L) - g(Y^-i/L^-i). Everything else is the Table 1
construction (lib/removal.py).

    python code/tableB4.py

Writes output/tables/tableB4.tex (the table as printed) and tableB4.csv."""
import csv
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import paths
import removal as M

SHOWN = ['K', 'D', 'Q', 'B', 'C', 'L', 'J']
DAG = {'Q', 'P', 'O', 'L'}


def run():
    theta0 = M.THETA
    try:
        M.THETA = 0.0
        return M.compute()
    finally:
        M.THETA = theta0


def main():
    res, gA = run()
    W = M.WINDOWS
    with open(os.path.join(paths.TAB, 'tableB4.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['row', 'name', 'e_1997_2008', 'e_2009_2024'])
        for s in sorted(res, key=lambda k: res[k][1]):
            w.writerow([s, 'division 64 (banking)' if s == '64' else M.NAMES[s],
                        f'{res[s][0]:.4f}', f'{res[s][1]:.4f}'])
        w.writerow(['AGGREGATE_OUTPUT_PER_HOUR_GROWTH', 'level, not a net effect',
                    f'{gA[W[0]]:.4f}', f'{gA[W[1]]:.4f}'])

    def fmt(x):
        x = round(x, 2)
        return '$0.00$' if x == 0 else f'${x:+.2f}$'

    def label(s):
        if s == '64':
            return '\\quad of which division 64 (banking)'
        return s + ' \\enspace ' + M.NAMES[s].replace('&', '\\&') + ('$^\\dagger$' if s in DAG else '')

    omitted = {s: res[s][1] for s in res if s not in SHOWN and s != '64'}
    lo, hi = min(omitted, key=omitted.get), max(omitted, key=omitted.get)
    words = {13: 'thirteen'}
    tex = ['\\begin{table}[H]',
           '\\protect\\caption{Net Effect of Each Section on Growth of Output per Hour (pp per Year)\\label{tab:oph}}',
           '\\begin{centering}', '\\begin{tabular}{lccc}', '\\toprule',
           ' & 1997--2008 & 2009--2024 & Change \\\\', '\\midrule']
    for s in ['K', '64', None, 'D', 'Q', 'B', None, 'C', 'L', 'J']:
        if s is None:
            tex.append('\\addlinespace')
        else:
            tex.append(f'{label(s):<42} & {fmt(res[s][0])} & {fmt(res[s][1])} & '
                       f'{fmt(round(res[s][1], 2) - round(res[s][0], 2))} \\\\')
    tex += ['\\bottomrule', '\\end{tabular}', '\\par\\end{centering}', '\\vspace{4pt}',
            '\\begin{minipage}{\\textwidth}\\footnotesize\\setstretch{1}',
            'As Table~\\ref{tab:1}, with output per hour (real GDP per hour worked) in place of TFP. No capital '
            'enters, so the division 64 row does not depend on how section K\'s capital stock is allocated. '
            f'Aggregate output per hour grew by {gA[W[0]]:.2f} percent per year over 1997--2008 and by '
            f'{gA[W[1]]:.2f} over 2009--2024. '
            f'The {words.get(len(omitted), len(omitted))} sections not shown range from ${omitted[lo]:+.2f}$ to '
            f'${omitted[hi]:+.2f}$ after 2009. Daggers denote non-market output or imputed rents.',
            '\\end{minipage}', '\\end{table}']
    with open(os.path.join(paths.TAB, 'tableB4.tex'), 'w') as fh:
        fh.write('\n'.join(tex) + '\n')
    for s in ['K', '64', 'D', 'Q', 'B', 'C', 'L', 'J']:
        print(f'{s:<4}{res[s][0]:+7.2f}{res[s][1]:+7.2f}')
    print(f'aggregate output per hour: {gA[W[0]]:+.2f} then {gA[W[1]]:+.2f}; omitted sections '
          f'{omitted[lo]:+.2f} ({lo}) to {omitted[hi]:+.2f} ({hi})')
    print('wrote output/tables/tableB4.tex and tableB4.csv')


if __name__ == '__main__':
    main()
