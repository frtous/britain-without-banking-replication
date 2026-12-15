"""Real intermediate consumption and real gross output of banking (division 64) and
of the rest of the economy, 2009-2024, cumulative log points (2009 = 0).

Supply and use tables, Blue Book 2026, Table 2: P1 (output) and P2 (intermediate
consumption) by industry in current prices and previous-year prices. An aggregate
of industries is chained with previous-year current-price weights: its volume
growth in year t is the sum of the industries' values at previous-year prices in
t over the sum of their current-price values in t-1. Imported by code/figure3.py
and code/text_numbers.py; no output."""
import math

import sut_tables as m

T2 = m.T2
Y = list(range(2009, 2025))
inds_ic = sorted({k[2] for k in T2 if k[1] == 'P2' and k[0] == 'CP' and k[2] not in ('_T', 'None')})
inds_go = sorted({k[2] for k in T2 if k[1] == 'P1' and k[0] == 'CP' and k[2] not in ('_T', 'None')})


def path(key, il):
    v = [0.0]
    for y in Y[1:]:
        c0 = sum(T2[('CP', key, i)][y - 1] for i in il); p = sum(T2[('PYP', key, i)][y] for i in il); v.append(v[-1] + 100 * math.log(p / c0))
    return v


# banking against all other industries together
icB, icR = path('P2', ['K64']), path('P2', [i for i in inds_ic if i != 'K64'])
goB, goR = path('P1', ['K64']), path('P1', [i for i in inds_go if i != 'K64'])
# every industry: (code, real IC 2009-24, real gross output 2009-24, gross output in 2009 at current prices)
pts = []
for i in inds_ic:
    try: pts.append((i, path('P2', [i])[-1], path('P1', [i])[-1], T2[('CP', 'P1', i)][2009]))
    except Exception: pass
