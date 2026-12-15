"""The footnote of Section 5.2: UK TFP growth under each alternative measure of bank
output when the purchases of banking services by other industries are repriced too.

In Table 2 only banking changes: the alternative volume of division 64's gross output
changes banking's real value added, and nothing else. In fully consistent accounts a
different volume, and so a different price, for banking services would also change
the real value of every other industry's purchases of those services (its
intermediate consumption of the banking product, CPA_K64), and with it that
industry's real value added under double deflation.

Here GDP is re-chained as in Table 2 (rechain.py), with one change: in each year from
2010 the volume growth of every component that buys the banking product is lowered by

    purchases_t / pi_t x (rho_t - 1) / weight_{t-1},

where purchases_t is its purchases of CPA_K64 in current prices (supply and use
tables, Blue Book 2026, Table 2 - Int Con), pi_t the price of division 64's gross
output in the accounts (current over previous-year prices), rho_t the ratio of the
alternative volume of division 64's gross output to the published one, and
weight_{t-1} the component's previous-year current-price value added. The industry
columns of the use table are mapped to the components of the chain: each section by
its letter, divisions 65 and 66 and banking itself; the taxes-less-subsidies wedge
buys nothing. Capital and hours are as published.

results() returns, for the national accounts and each of the twelve alternatives,
(family, row label, TFP growth as in Table 2, TFP growth with purchasers repriced),
2009-2024, percent per year. Imported by code/text_numbers.py; no output."""
import numpy as np
import openpyxl

import alternatives as AL
import paths
import rechain as rc

E = rc.E
years, yrs, idx = E.years, E.yrs, E.idx
keep = [x for x in E.secs if x != 'K']; divs = ['65', '66']
GOc, GOp, ICp, pub_cp, pub_g, Pg = rc.GOc, rc.GOp, rc.ICp, rc.pub_cp, rc.pub_g, rc.Pg
T1, W = rc.T1, rc.W


def _purchases():
    """PUR[year][industry column] = purchases of CPA_K64, current prices, GBP million."""
    wb = openpyxl.load_workbook(paths.SUT_TABLES, read_only=True, data_only=True)
    out = {}
    for y in range(2008, 2025):
        rows = list(wb[f'Table 2 - Int Con {y}'].iter_rows(values_only=True))
        hd = [str(x).strip() if x is not None else '' for x in rows[3]]
        r = next(r for r in rows if r[0] and str(r[0]).strip() == 'CPA_K64')
        out[y] = {hd[j]: float(r[j] or 0) for j in range(2, len(hd)) if hd[j]}
    wb.close()
    return out


PUR = _purchases()
COL = {('D', '65'): ['K65.1-2 & K65.3'], ('D', '66'): ['K66'], ('B', ''): ['K64']}
for _x in keep:
    COL[('S', _x)] = [c for c in PUR[2009] if c[0] == _x]
assert sum(len(v) for v in COL.values()) == len(PUR[2009]), 'an industry column of the use table is not mapped'


def _pur(k, y):
    return sum(PUR[y][c] for c in COL[k])


def _chain(g64, rho):
    """GDP re-chained with banking's value-added growth g64 and, where rho differs
    from one, every purchaser's volume growth adjusted as in the docstring."""
    lvl = {years[0]: 1.0}
    for y in years[1:]:
        w = {('S', x): E.cp[y - 1][x] for x in keep}; w.update({('D', d): E.dcp[y - 1][d] for d in divs})
        w[('W', '')] = E.ngdp[y - 1] - E.cp[y - 1]['TOT']; w[('B', '')] = pub_cp[y - 1]
        g = {('S', x): E.cv[y][x] / E.cv[y - 1][x] for x in keep}; g.update({('D', d): E.dcv[y][d] / E.dcv[y - 1][d] for d in divs})
        g[('W', '')] = E.ntao[y] / E.ntao[y - 1]; g[('B', '')] = g64[y]
        r = rho.get(y, 1.0)
        if r != 1.0:
            pi = GOc[y] / GOp[y]
            for k in w:
                if k in COL:
                    g[k] -= _pur(k, y) / pi * (r - 1.0) / w[k]
        lvl[y] = lvl[y - 1] * sum(w[k] * g[k] for k in w) / sum(w.values())
    return np.array([lvl.get(y, np.nan) for y in yrs])


def _growth(g64, rho):
    return T1.growth(T1.tfp(_chain(g64, rho), E.K, E.L), *W, idx)


def _go_pyp_general_price():
    return {y: GOc[y] / (Pg[y] / Pg[y - 1]) for y in years[1:] if y >= 2010}


def _go_pyp_index(s):
    return {y: GOc[y - 1] * s[y] / s[y - 1] for y in years[1:] if y >= 2010}


def _row(go_pyp):
    rho = {y: go_pyp[y] / GOp[y] for y in go_pyp}
    g64 = {y: (pub_g[y] if y <= 2009 else (go_pyp[y] - ICp[y]) / pub_cp[y - 1]) for y in years[1:]}
    return _growth(g64, {}), _growth(g64, rho)


def results():
    out = [(AL.NA, '', _growth(pub_g, {}), _growth(pub_g, {}))]
    out.append((AL.GP, 'Nominal gross output over the GDP deflator') + _row(_go_pyp_general_price()))
    for fam, lab, s in AL.INDEX:
        out.append((fam, lab) + _row(_go_pyp_index(s)))
    return out


def purchases_share_of_gdp():
    """Purchases of the banking product by industries other than banking and owner-occupied
    dwellings, percent of GDP, mean 2009-2024 (the 'about 3 percent of GDP' of the footnote)."""
    import statistics
    import sut_tables as sut
    return statistics.mean(100 * (sum(PUR[y].values()) - PUR[y]['K64'] - PUR[y]['L68A']) / sut.Yn[y]
                           for y in range(2009, 2025))
