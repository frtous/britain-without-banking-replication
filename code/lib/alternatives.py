"""UK TFP growth, 2009-2024, under the alternative measures of bank output of
Section 5: the rows of Table 2 and the paths of Figure B.3.

Rows: the national accounts; nominal gross output deflated by the GDP deflator;
deflated balances (credit and deposits of the four counterparty groups,
unweighted; balances_by_counterparty.py); customer-weighted balances, stocks and
stocks plus new lending (customer_weighted.py); activity counts
(activity_counts.py). Rule for every alternative: division 64's gross-output
volume follows the measure from 2009, with intermediate consumption and
current-price weights as in the accounts (rechain.py).

ROWS[k] = (family, row label as printed, real bank gross output 2009-24 in log
points, real bank value added 2009-24 in log points, UK TFP growth 2009-24 in
percent per year, TFP level 2009-2024 with 2009 = 1). INDEX lists the gross-output
volume index of every row after the first two. Imported by code/table2.py,
code/figureB3.py, repricing.py and code/text_numbers.py; no output."""
import math

import activity_counts as ac
import balances_by_counterparty as bal
import customer_weighted as cw
import rechain as rc

NA, GP, DB = 'National accounts', 'General-price deflation', 'Deflated balances'
CWS, CWF, AC = 'Customer-weighted balances, stocks', 'Customer-weighted balances, stocks and new lending', 'Activity counts'
WB = 'Economy without banking'
# (family, row label as printed, index of the gross-output volume)
INDEX = [(DB, 'Credit and deposits over the GDP deflator', bal.RT),
         (CWS, 'Non-residents: non-banks only', cw.I['STOCK | non-banks only']),
         (CWS, 'plus unrelated foreign banks, net', cw.I['STOCK | plus other foreign banks, net']),
         (CWS, 'plus unrelated foreign banks, gross', cw.I['STOCK | plus other foreign banks, gross']),
         (CWS, "plus banks' own foreign offices", cw.I['STOCK | plus own offices']),
         (CWF, 'Non-residents: non-banks only', cw.I['FLOW phil | non-banks only']),
         (CWF, 'Non-residents: all', cw.I['FLOW phil | plus own offices']),
         (AC, 'All payments', ac.I['counts, main specification']),
         (AC, 'Payments other than debit-card payments', ac.I['counts, payments without card payments']),
         (AC, 'Interest-bearing sight deposits as savings', ac.I["counts, households' interest-bearing sight deposits as savings accounts"]),
         (AC, 'All payments; all non-residents', ac.I['counts, non-residents incl. own offices'])]

a, va, path = rc.summary(rc.pub_g)
ROWS = [(NA, '', rc.go_published, va, a, path)]
a, va, path = rc.summary(rc.va_growth_general_price())
ROWS.append((GP, 'Nominal gross output over the GDP deflator', rc.go_general_price, va, a, path))
for fam, lab, s in INDEX:
    a, va, path = rc.under_index(s)
    ROWS.append((fam, lab, 100 * math.log(s[2024] / s[2009]), va, a, path))
growth_without, path_without = rc.growth_without, rc.path_without      # the economy without banking
