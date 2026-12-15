#!/usr/bin/env python3
"""Table 2: UK TFP Growth under Alternative Measures of Bank Output, 2009-2024.

    python code/table2.py

Each row lets the volume of banking's (division 64's) gross output follow one
measure from 2009, keeps its intermediate consumption and all current-price
weights as in the accounts, re-chains GDP with the Table 1 machinery and
recomputes UK TFP with the published capital and hours (lib/rechain.py). The
measures are built in lib/balances_by_counterparty.py (deflated balances),
lib/customer_weighted.py (customer-weighted balances) and lib/activity_counts.py
(activity counts); lib/alternatives.py collects the rows.

Writes output/tables/table2.tex (the table as printed) and table2.csv (unrounded),
and the two indices behind the table: output/series/customer_weighted_index.csv
and output/series/activity_count_index.csv."""
import contextlib
import csv
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import activity_counts as ac
import alternatives as A
import customer_weighted as cw
import paths

NA, GP, DB, CWS, CWF, AC, WB = A.NA, A.GP, A.DB, A.CWS, A.CWF, A.AC, A.WB


def main():
    ROWS = A.ROWS
    print(f"{'measure':52}{'variant':46}{'real GO':>8}{'real VA':>8}{'UK TFP':>8}")
    for r in ROWS:
        print(f"{r[0]:52}{r[1]:46}{r[2]:+8.1f}{r[3]:+8.1f}{r[4]:8.3f}")
    print(f"{WB:98}{'':16}{A.growth_without:8.3f}")
    with open(os.path.join(paths.TAB, 'table2.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['measure', 'variant', 'real bank GO 2009-24 log points', 'real bank VA 2009-24 log points',
                    'UK TFP growth 2009-24 pct per year'])
        for r in ROWS:
            w.writerow([r[0], r[1]] + [round(x, 4) for x in r[2:5]])
        w.writerow([WB, '', '', '', round(A.growth_without, 4)])

    def line(lab, r, width=52):
        go, g = f'${r[2]:+.1f}$', f'${r[4]:.2f}$'
        return f'{lab:<{width}} & {go:<7} & {g} \\\\'

    by = {}
    for r in ROWS:
        by.setdefault(r[0], []).append(r)
    tex = ['\\begin{table}[H]',
           '\\protect\\caption{UK TFP Growth under Alternative Measures of Bank Output, 2009--2024\\label{tab:alt}}',
           '\\begin{centering}', '\\begin{tabular}{lcc}', '\\toprule',
           ' & Bank output & TFP growth \\\\', ' & (log points) & (percent per year) \\\\', '\\midrule',
           line(NA, by[NA][0])]
    for fam in (GP, DB, CWS, CWF, AC):
        tex += ['\\addlinespace', f'\\multicolumn{{3}}{{l}}{{\\emph{{{fam}}}}} \\\\']
        for k, r in enumerate(by[fam]):
            deeper = fam == CWS and k > 0          # the stock rows are cumulative: each adds to the row above
            tex.append(line(('\\quad \\quad ' if deeper else '\\quad ') + r[1], r))
    tex += ['\\midrule', f'{WB:<52} &         & ${A.growth_without:.2f}$ \\\\', '\\bottomrule', '\\end{tabular}',
            '\\par\\end{centering}', '\\vspace{4pt}', '\\begin{minipage}{\\textwidth}\\footnotesize\\setstretch{1}',
            'The first column is the change in the volume of banking\'s gross output over 2009--2024 under each measure. '
            'The second is average annual growth of UK TFP when that volume replaces the one in the national accounts, '
            'with intermediate consumption and current-price weights unchanged. The non-resident rows of the '
            'customer-weighted balances are cumulative: each adds a group of counterparties to the row above. ``All\'\' '
            'non-residents are non-banks, unrelated foreign banks (gross) and banks\' own foreign offices; the other '
            'activity-count rows use non-banks only. \\textit{Sources:} ONS (Blue Book 2026); Bank of England; BIS; UK Finance.',
            '\\end{minipage}', '\\end{table}']
    with open(os.path.join(paths.TAB, 'table2.tex'), 'w') as fh:
        fh.write('\n'.join(tex) + '\n')
    # the two indices behind the table, with the indicators they are built from
    with contextlib.redirect_stdout(io.StringIO()):
        cw.report()
        ac.report()
    print('wrote output/tables/table2.tex, table2.csv, output/series/customer_weighted_index.csv '
          'and activity_count_index.csv')


if __name__ == '__main__':
    main()
