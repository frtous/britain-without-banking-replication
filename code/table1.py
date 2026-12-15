#!/usr/bin/env python3
"""Table 1: Net Effect of Each Section on Measured TFP Growth (Percentage Points per Year).

    python code/table1.py

The net effect of section i over the window (a, b) is

    e_i(a, b) = g(A; a, b) - g(A^-i; a, b),        percent per year,

where A is measured aggregate TFP and A^-i the TFP of the economy without
section i. A negative value means the section held measured growth down.
The removal itself (inputs, chaining, capital and hours) is in lib/removal.py,
whose docstring sets out each step; this script only reports it.

Writes output/tables/table1.tex (the table as printed) and table1.csv (unrounded)."""
import csv
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import paths
import removal as M

NAMES, WINDOWS = M.NAMES, M.WINDOWS
DAG = {'Q', 'P', 'O', 'L'}          # non-market output or imputed rents
LONG = dict(NAMES, M='Professional & scientific', T='Households as employers')


def fmt(x):
    x = round(x, 2)
    return '$0.00$' if x == 0 else f'${x:+.2f}$'


def main():
    res, gA = M.compute()
    order = sorted([s for s in res if s != '64'], key=lambda s: res[s][1])
    rest = [s for s in order if s != 'K']
    print('Net effect on measured TFP growth, percentage points per year (negative = a drag)')
    print(f'  {"":<34}{"1997-2008":>11}{"2009-2024":>11}{"change":>9}')
    for s in ['K', '64'] + rest:
        nm = 'of which division 64 (banking)' if s == '64' else f'{s}  {NAMES[s]}'
        a, b = res[s]
        print(f'  {nm:<34}{a:>+11.2f}{b:>+11.2f}{round(b, 2) - round(a, 2):>+9.2f}')
    print(f'  aggregate TFP growth: {gA[WINDOWS[0]]:+.2f} then {gA[WINDOWS[1]]:+.2f}')

    with open(os.path.join(paths.TAB, 'table1.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['row', 'name', 'e_1997_2008', 'e_2009_2024'])
        for s in sorted(res, key=lambda k: res[k][1]):
            w.writerow([s, 'division 64 (banking)' if s == '64' else NAMES[s],
                        f'{res[s][0]:.4f}', f'{res[s][1]:.4f}'])
        w.writerow(['AGGREGATE_TFP_GROWTH', 'level, not a net effect',
                    f'{gA[WINDOWS[0]]:.4f}', f'{gA[WINDOWS[1]]:.4f}'])

    # the table as printed: finance and banking first, then the drags and then the
    # positive effects, each ordered by the 2009-2024 net effect; the change column
    # is the difference of the rounded cells
    def chg(s):
        return fmt(round(res[s][1], 2) - round(res[s][0], 2))

    def label(s):
        if s == '64':
            return '\\quad of which division 64 (banking)'
        name = LONG[s].replace('&', '\\&')
        return s + ' \\enspace ' + name + ('$^\\dagger$' if s in DAG else '')

    a, b = gA[WINDOWS[0]], gA[WINDOWS[1]]
    tex = ['\\begin{table}[!t]',
           '\\protect\\caption{Net Effect of Each Section on Measured TFP Growth '
           '(Percentage Points per Year)\\label{tab:1}}',
           '\\begin{centering}', '\\small\\renewcommand{\\arraystretch}{0.92}',
           '\\begin{tabular}{lccc}', '\\toprule',
           ' & 1997--2008 & 2009--2024 & Change \\\\', '\\midrule']
    for s in (['K', '64', None] + [s for s in rest if res[s][1] < 0] + [None]
              + [s for s in rest if res[s][1] >= 0]):
        if s is None:
            tex.append('\\addlinespace')
        else:
            tex.append(f'{label(s):<46} & {fmt(res[s][0])} & {fmt(res[s][1])} & {chg(s)} \\\\')
    tex += ['\\midrule',
            f'{"Aggregate TFP growth":<46} & ${a:.2f}$ & ${b:.2f}$ & '
            f'${round(b, 2) - round(a, 2):+.2f}$ \\\\',
            '\\bottomrule', '\\end{tabular}', '\\par\\end{centering}', '\\vspace{4pt}',
            '\\begin{minipage}{\\textwidth}\\footnotesize\\setstretch{1}',
            'Sections are ordered by their net effect over 2009--2024. The last row is measured '
            'TFP growth (percent per year). Daggers denote non-market output or imputed rents.',
            '\\end{minipage}', '\\end{table}']
    with open(os.path.join(paths.TAB, 'table1.tex'), 'w') as fh:
        fh.write('\n'.join(tex) + '\n')
    print('wrote output/tables/table1.tex and table1.csv')


if __name__ == '__main__':
    main()
