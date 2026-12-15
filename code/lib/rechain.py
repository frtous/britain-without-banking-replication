"""UK TFP when the volume of banking's gross output follows a different measure.

Rule (Section 5.2 of the paper): the gross-output volume of division 64 follows an
alternative index from 2009; its intermediate consumption and all current-price
weights stay as in the accounts; GDP is re-chained with the Table 1 machinery
(removal.load()) and TFP recomputed with the published capital and hours.
Only banking changes.

Banking's real value added under the alternative is obtained by double deflation
in previous-year prices, as in the accounts: value added at previous-year prices
is gross output at previous-year prices less intermediate consumption at
previous-year prices, so with gross-output volume growth s_t / s_{t-1}

    g64_t = (GO_cp_{t-1} * s_t / s_{t-1} - IC_pyp_t) / VA_cp_{t-1}.

Imported by alternatives.py, repricing.py and code/text_numbers.py; no output."""
import math

import numpy as np

import sut_tables as sut
import removal as T1

E = T1.load()                       # Table 1 inputs, aggregates and chaining functions
T2 = sut.T2
GOc, GOp = T2[('CP', 'P1', 'K64')], T2[('PYP', 'P1', 'K64')]    # division 64 gross output
ICp = T2[('PYP', 'P2', 'K64')]                                  # division 64 intermediate consumption
years, yrs, idx = E.years, E.yrs, E.idx
keep = [x for x in E.secs if x != 'K']; divs = ['65', '66']
Pg = {y: E.ngdp[y] / E.rgdp[y] for y in years}                  # GDP deflator
W = (2009, 2024)
pub_cp = {y: E.dcp[y]['64'] for y in years}                     # division 64 value added, current prices
pub_g = {y: E.dcv[y]['64'] / E.dcv[y - 1]['64'] for y in years[1:]}   # and its published volume growth

# the economy without banking (the division 64 row of Table 1)
wK = np.array([E.clamp(E.dh, y)['64'] / sum(E.clamp(E.dh, y)[d] for d in ('64', '65', '66')) for y in yrs])
h64 = np.array([E.clamp(E.dh, y)['64'] for y in yrs])
A_without = T1.tfp(E.chained_complement('K', split_K=True), E.K * (1.0 - E.section_capital_share('K') * wK), E.L - h64 * E.L)


def tfp_given_va_growth(g64):
    """TFP (array over yrs) when division 64's real value added grows by g64[y]:
    GDP is re-chained over the nineteen other sections, divisions 65 and 66, the
    taxes-less-subsidies wedge and banking; capital and hours as published."""
    lvl = {years[0]: 1.0}
    for y in years[1:]:
        w = {('S', x): E.cp[y - 1][x] for x in keep}; w.update({('D', d): E.dcp[y - 1][d] for d in divs})
        w[('W', '')] = E.ngdp[y - 1] - E.cp[y - 1]['TOT']; w[('B', '')] = pub_cp[y - 1]
        g = {('S', x): E.cv[y][x] / E.cv[y - 1][x] for x in keep}; g.update({('D', d): E.dcv[y][d] / E.dcv[y - 1][d] for d in divs})
        g[('W', '')] = E.ntao[y] / E.ntao[y - 1]; g[('B', '')] = g64[y]
        lvl[y] = lvl[y - 1] * sum(w[k] * g[k] for k in w) / sum(w.values())
    return T1.tfp(np.array([lvl.get(y, np.nan) for y in yrs]), E.K, E.L)


def va_growth_from_index(s):
    """Division 64 real value-added growth when its gross-output volume follows
    the index s (a dict by year) from 2009; published growth up to 2009."""
    return {y: (pub_g[y] if y <= 2009 else (GOc[y - 1] * s[y] / s[y - 1] - ICp[y]) / pub_cp[y - 1]) for y in years[1:]}


def va_growth_general_price():
    """Division 64 real value-added growth when its nominal gross output is
    deflated by the GDP deflator."""
    return {y: (pub_g[y] if y <= 2009 else (GOc[y] / (Pg[y] / Pg[y - 1]) - ICp[y]) / pub_cp[y - 1]) for y in years[1:]}


def summary(g64):
    """(TFP growth 2009-24 in % a year, real value added of banking 2009-24 in log
    points, TFP level 2009-2024 with 2009 = 1) under value-added growth g64."""
    A = tfp_given_va_growth(g64)
    return (T1.growth(A, *W, idx), 100 * sum(math.log(g64[y]) for y in range(2010, 2025)),
            [float(A[idx[y]] / A[idx[2009]]) for y in range(2009, 2025)])


def under_index(s):
    return summary(va_growth_from_index(s))


growth_without = T1.growth(A_without, *W, idx)
path_without = [float(A_without[idx[y]] / A_without[idx[2009]]) for y in range(2009, 2025)]
go_published = 100 * sum(math.log(GOp[y] / GOc[y - 1]) for y in range(2010, 2025))   # real gross output, log points 2009-24
go_general_price = 100 * math.log((GOc[2024] / Pg[2024]) / (GOc[2009] / Pg[2009]))
