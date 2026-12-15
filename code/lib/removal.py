"""
The removal machinery: the net effect of each section, and of division 64
(banking), on measured UK TFP growth. Shared by Table 1 (code/table1.py),
Figure 3, Tables B.1, B.2, B.3 and B.4, the alternative measures of Section 5
(rechain.py) and the numbers in the text. No output.

compute() returns the net effects and aggregate TFP growth; load() returns the
inputs, the aggregates (Y, K, L, A) and the chaining functions as a namespace.
The module constants THETA, DELTA and HOURS_TOTAL are read at each call, so
Tables B.1 and B.4 and the text rerun compute() with other values.

The statistic, for industry i over the window (a,b), is

    e_i(a,b) = g(A; a,b) - g(A^-i; a,b),        log % per year

where A is measured aggregate TFP and A^-i is the TFP of the economy with
industry i removed. A NEGATIVE value means the industry held measured growth
down -- it was a drag.

Aggregate TFP is Cobb-Douglas with a capital share of one third,

    A_t = Y_t / (K_t^(1/3) L_t^(2/3)),

Y = real GDP at market prices (ABMI), L = whole-economy hours worked on the
ONS component approach (Output per hour, UK, 17 November 2026, Table_4), and
K built by the permanent inventory method from 1948 on real gross fixed
capital formation (NPQS deflated by the GDP deflator YBHA/ABMI), with
depreciation 0.05 and the Kehoe-Prescott initial condition (K/Y in the first
year equals the mean K/Y over the following ten years).

The counterfactual economy A^-i replaces each of the three arguments:

  OUTPUT   Y^-i is chained directly, never obtained by subtracting a chained
           volume. It is an annually chain-linked Laspeyres index over the
           remaining components, with previous-year current-price weights,

               g_t = sum_j CP_{j,t-1} (V_{j,t}/V_{j,t-1}) / sum_j CP_{j,t-1},

           where j runs over the sections other than i plus the taxes-less-
           subsidies wedge (current prices: YBHA - total GVA; volume growth:
           ONS series NTAO), carried as one extra component because the
           aggregate being matched is GDP at market prices, not GVA at basic
           prices. The index is anchored at the CVM reference year 2024,
           where chained volumes equal current prices identically.
           For the division 64 row, section K is replaced in that sum by its
           two remaining divisions, 65 and 66.

  CAPITAL  K^-i = K x (1 - NK_i / NK_TOTAL): the PIM aggregate scaled down by
           the industry's share of the ONS published net capital stock
           (capital stocks table 2.2.2, chained volume, section row over the
           TOTAL row). The ONS stock enters only as a ratio to itself: the PIM
           sets the size of the capital stock, ONS only its distribution
           across industries, so no level built on one basis is subtracted
           from a level built on another. For division 64 the share is section
           K's times division 64's share of section K's hours -- there is no
           published capital below the section, and the hours share is used
           rather than the value-added share because the latter is endogenous
           to the series under study.

  HOURS    L^-i = L x (1 - the industry's measured share of total hours). For
           sections the share comes from the ONS output-per-hour release of
           18 August 2026 (Table_10), which publishes S and T as one column;
           that column is split into S (divisions 94-96) and T (97 and 98) on
           the division-level release (Table_11). For division 64, measured
           directly from Table_11. Neither is extrapolated. The November 2026
           release revised the whole-economy total only, so the shares are on
           the August 2026 measure (see the paper's footnote on hours).

Python 3.9+, numpy and openpyxl.
"""
import csv
import re
import sys
import types

import numpy as np
import openpyxl

import paths

THETA = 1.0 / 3.0        # capital share
DELTA = 0.05             # aggregate depreciation
PIM_START = 1948         # first year of the aggregate PIM
KY_WINDOW = 10           # Kehoe-Prescott initial condition window
REF_YEAR = 2024          # CVM reference year in the low-level aggregates
END = 2024
WINDOWS = [(1997, 2008), (2009, 2024)]
HOURS_TOTAL = 'component'   # 'component' (the paper) or 'lfs' (previous total; footnote on hours)

K_DIVS = ('64', '65', '66')      # section K in Table_11
S_DIVS = ('94', '95', '96')      # section S in Table_11
T_DIVS = ('97 and 98',)          # section T (Table_11 publishes 97 and 98 together)
NAMES = {'A': 'Agriculture', 'B': 'Mining & quarrying', 'C': 'Manufacturing',
         'D': 'Electricity & gas', 'E': 'Water & waste', 'F': 'Construction',
         'G': 'Wholesale & retail', 'H': 'Transport & storage',
         'I': 'Accommodation & food', 'J': 'Information & communication',
         'K': 'Finance & insurance', 'L': 'Real estate',
         'M': 'Professional, scientific', 'N': 'Administrative & support',
         'O': 'Public administration', 'P': 'Education',
         'Q': 'Health & social work', 'R': 'Arts & recreation',
         'S': 'Other services', 'T': 'Households'}


# --------------------------------------------------------------- parsers ---
def parse_ons_timeseries_csv(path):
    """ONS 'generator' CSV. Keep rows whose first field is a bare 4-digit year."""
    out = {}
    with open(path, newline='', encoding='utf-8-sig') as fh:
        for row in csv.reader(fh):
            if len(row) >= 2 and re.fullmatch(r'\d{4}', row[0].strip()):
                try:
                    out[int(row[0])] = float(row[1])
                except ValueError:
                    pass
    if not out:
        raise ValueError(f'no annual rows in {path}')
    return out


def parse_hours_total_component(path):
    """Output per hour, UK (17 November 2026), Table_4: whole-economy hours
    worked on the ONS component approach, weekly, millions. This is L."""
    rows = list(openpyxl.load_workbook(path, read_only=True, data_only=True)['Table_4']
                .iter_rows(values_only=True))
    out = {}
    for r in rows[7:]:
        try:
            out[int(str(r[0]).strip())] = float(r[1])
        except (TypeError, ValueError):
            continue
    return out


def parse_hours_total_table10(path):
    """Output per hour worked, UK (18 August 2026), Table_10, column 1:
    whole-economy hours on the previous (Labour Force Survey) measure, the
    total of the section columns. Not used for L; kept for the figures the
    paper quotes on the previous total (footnote on hours)."""
    rows = list(openpyxl.load_workbook(path, read_only=True, data_only=True)['Table_10']
                .iter_rows(values_only=True))
    out = {}
    for r in rows[7:]:
        try:
            out[int(str(r[0]).strip())] = float(r[1])
        except (TypeError, ValueError):
            continue
    return out


def parse_low_level_aggregates(path):
    """GDP(O) low-level aggregates. Sheet '1' current prices, '2a' chained
    volumes. Returns (sections, cp, cv, dcp, dcv): section-level dicts keyed
    {year: {section: value, 'TOT': total GVA}} and division-level dicts for
    64, 65 and 66."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    sec_out, div_out, seccols = {}, {}, {}
    dpat = {d: re.compile(r'^' + re.escape(d) + r'\s') for d in ('64', '65', '66')}
    for sh in ('1', '2a'):
        rows = list(wb[sh].iter_rows(values_only=True))
        hdr = next(r for r in rows if r[1] and 'total gva' in str(r[1]).lower())
        labels = [str(c).replace('\n', ' ').strip() if c else '' for c in hdr]
        scol, dcol = {}, {}
        for j, lab in enumerate(labels):
            m = re.match(r'^([A-U])\s+(?!-)', lab)
            if m:
                scol[m.group(1)] = j
            for d, pat in dpat.items():
                if pat.match(lab) and d not in dcol:
                    dcol[d] = j
        sdata, ddata = {}, {}
        for r in rows:
            if r[0] and re.fullmatch(r'\d{4}', str(r[0]).strip()) and r[1] is not None:
                y = int(str(r[0]).strip())
                sdata[y] = {'TOT': float(r[1])}
                for s, j in scol.items():
                    sdata[y][s] = float(r[j]) if r[j] not in (None, '') else np.nan
                ddata[y] = {}
                for d, j in dcol.items():
                    ddata[y][d] = float(r[j]) if r[j] not in (None, '') else np.nan
        sec_out[sh], div_out[sh], seccols[sh] = sdata, ddata, scol
    wb.close()
    assert set(seccols['1']) == set(seccols['2a']), 'CP and CVM section sets differ'
    return sorted(seccols['1']), sec_out['1'], sec_out['2a'], div_out['1'], div_out['2a']


def parse_net_capital_stock(path):
    """Capital stocks table 2.2.2: net capital stock by industry, chained
    volume, GBP bn. Returns {section: {year: value}} for the twenty sections
    plus the published whole-economy row under the key 'TOTAL'."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = list(wb['2.2.2'].iter_rows(values_only=True))
    wb.close()
    hdr = next(r for r in rows if len(r) > 3 and r[3] == 'CDID')
    ys = []
    for c in hdr[4:]:
        try:
            ys.append(int(str(c).strip()))
        except (TypeError, ValueError):
            ys.append(None)
    out = {}
    for r in rows:
        s = str(r[0]).strip() if r[0] else ''
        if (re.fullmatch(r'[A-T]', s) or s == 'TOTAL') and r[1] and s not in out:
            out[s] = {y: float(v) for y, v in zip(ys, r[4:4 + len(ys)])
                      if y is not None and v is not None}
    if 'TOTAL' not in out:
        raise ValueError('table 2.2.2: no TOTAL row')
    return out


def parse_section_hours_shares(path):
    """ONS output per hour worked, Table_10: annual hours worked by section.
    Row 5 carries the section letters, column 1 the whole-economy total.
    Sections S and T are published as a single column labelled 'S and T'; it
    is kept under that key and split by split_s_and_t().
    Returns {year: {section: share of total hours, per cent}}."""
    rows = list(openpyxl.load_workbook(path, read_only=True, data_only=True)['Table_10']
                .iter_rows(values_only=True))
    cols = {}
    for j, c in enumerate(rows[4]):
        lab = str(c).strip() if c is not None else ''
        if re.fullmatch(r'[A-T]', lab) or lab == 'S and T':
            cols[lab] = j
    out = {}
    for r in rows[7:]:
        try:
            y = int(str(r[0]).strip())
        except (TypeError, ValueError):
            continue
        tot = float(r[1])
        out[y] = {s: 100.0 * float(r[j]) / tot for s, j in cols.items()}
    return out


def parse_division_hours_shares(path, divisions=K_DIVS + S_DIVS + T_DIVS):
    """ONS output per hour worked by division, Table_11: annual hours worked.
    The SIC-division row labels each column; the whole-economy column is named
    in the row above. Returns {year: {division: share of total hours, fraction}}
    for the requested divisions (by default those of sections K, S and T)."""
    rows = list(openpyxl.load_workbook(path, read_only=True, data_only=True)['Table_11']
                .iter_rows(values_only=True))
    div_row = next(r for r in rows[:9]
                   if r[0] and str(r[0]).strip().lower().endswith('division'))
    name_row = next(r for r in rows[:9]
                    if r[0] and str(r[0]).strip().lower() == 'year')
    cols, total_col = {}, None
    for j, c in enumerate(div_row):
        if c is None or j == 0:
            continue
        nm = str(name_row[j]) if j < len(name_row) and name_row[j] else ''
        if 'whole economy' in nm.lower():
            total_col = j
            continue
        code = re.sub(r'\s*\([^)]*\)', '', str(c)).strip()
        if code in divisions:
            cols[code] = j
    missing = [d for d in divisions if d not in cols]
    if missing:
        raise ValueError(f'Table_11: no column for division(s) {missing}')
    out = {}
    for r in rows:
        try:
            y = int(str(r[0]).strip())
        except (TypeError, ValueError):
            continue
        if not 1900 < y < 2100:
            continue
        try:
            tot = float(r[total_col])
        except (TypeError, ValueError):
            continue
        out[y] = {d: float(r[j]) / tot for d, j in cols.items()}
    return out


def check_division_sums(sh, dh, tol=1e-3):
    """Table_10 and Table_11 share a whole-economy total, so Table_11's
    divisions 64-66 must reproduce Table_10's section K share and its
    divisions 94-98 the 'S and T' column -- to the third decimal of a
    percentage point in every year. Stops the run if a vintage breaks this."""
    for y, d in sh.items():
        if y not in dh:
            raise KeyError(f'Table_11 has no year {y}')
        for label, divs in (('K', K_DIVS), ('S and T', S_DIVS + T_DIVS)):
            gap = 100.0 * sum(dh[y][k] for k in divs) - d[label]
            if abs(gap) > tol:
                raise ValueError(f'{y}: Table_11 {divs} vs Table_10 {label!r} '
                                 f'differ by {gap:.4f} pp')


def split_s_and_t(sh, dh):
    """Table_10 publishes sections S and T as one column. Split it with the
    division hours of Table_11 -- 94-96 are S, 97 and 98 are T -- rescaled so
    that the two parts sum exactly to the published combined share."""
    for y, d in sh.items():
        s = sum(dh[y][k] for k in S_DIVS)
        t = sum(dh[y][k] for k in T_DIVS)
        comb = d.pop('S and T')
        d['S'] = comb * s / (s + t)
        d['T'] = comb * t / (s + t)
    return sh


# ------------------------------------------------------------- mechanics ---
def pim(inv, delta, yref, n):
    """Permanent inventory method, K_{t+1} = (1-delta)K_t + I_t, with the
    Kehoe-Prescott initial condition: K0/Y0 equals the mean K/Y over the
    following KY_WINDOW years. Solved by iteration (a contraction)."""
    def path(k0):
        k = np.full(n, np.nan)
        k[0] = k0
        for t in range(1, n):
            k[t] = (1 - delta) * k[t - 1] + inv[t - 1]
        return k
    k0 = inv[0] / delta if inv[0] > 0 else 1.0
    for _ in range(500):
        k = path(k0)
        with np.errstate(invalid='ignore', divide='ignore'):
            ratio = np.nanmean(k[1:1 + KY_WINDOW] / yref[1:1 + KY_WINDOW])
        new = ratio * yref[0]
        if not np.isfinite(new):
            break
        if abs(new - k0) < 1e-10 * max(1.0, abs(k0)):
            k0 = new
            break
        k0 = new
    return path(k0)


def tfp(y, k, l):
    return y / (k ** THETA * l ** (1 - THETA))


def growth(x, y0, y1, idx):
    return 100.0 * np.log(x[idx[y1]] / x[idx[y0]]) / (y1 - y0)


def compute(namespace_only=False):
    """Net effects res[section] = (1997-2008, 2009-2024) and aggregate growth gA[window]."""
    secs, cp, cv, dcp, dcv = parse_low_level_aggregates(paths.LLA)
    nk = parse_net_capital_stock(paths.STOCKS)
    sh = parse_section_hours_shares(paths.OPH_AUG)
    dh = parse_division_hours_shares(paths.DIVOPH)
    check_division_sums(sh, dh)
    sh = split_s_and_t(sh, dh)
    hours_tot = (parse_hours_total_component(paths.OPH_NOV) if HOURS_TOTAL == 'component'
                 else parse_hours_total_table10(paths.OPH_AUG))
    ntao = parse_ons_timeseries_csv(paths.NTAO)
    ngdp = parse_ons_timeseries_csv(paths.YBHA)
    rgdp = parse_ons_timeseries_csv(paths.ABMI)
    ngfcf = parse_ons_timeseries_csv(paths.NPQS)

    years = [y for y in sorted(cp) if 1997 <= y <= END]
    missing = sorted({s for s in secs for y in sh if s not in sh[y]})
    if missing:
        raise KeyError(f'no hours share for section(s) {missing}')
    yrs = np.arange(PIM_START, END + 1)
    n = len(yrs)
    idx = {y: i for i, y in enumerate(yrs)}

    Yr = np.array([rgdp[y] for y in yrs], float)
    P = np.array([ngdp[y] for y in yrs], float) / Yr          # GDP deflator
    Inv = np.array([ngfcf[y] for y in yrs], float) / P        # real GFCF
    L = np.array([hours_tot.get(y, np.nan) for y in yrs], float)
    K = pim(Inv, DELTA, Yr, n)
    A = tfp(Yr, K, L)
    gA = {w: growth(A, *w, idx) for w in WINDOWS}

    def clamp(d, y):
        return d[min(max(y, min(d)), max(d))]

    def section_hours(s):
        return np.array([clamp(sh, y)[s] for y in yrs]) / 100.0

    def section_capital_share(s):
        """Industry's share of the ONS published net capital stock: section
        row over TOTAL row of table 2.2.2. Years before the table starts get
        zero, which never reaches a window endpoint."""
        return np.nan_to_num(np.array([nk[s].get(y, np.nan) / nk['TOTAL'][y]
                                       if y in nk['TOTAL'] else np.nan for y in yrs]))

    def chained_complement(remove_section, split_K=False):
        """Annually chain-linked Laspeyres volume of the surviving economy."""
        keep = [s for s in secs if s != remove_section]
        divs = ['65', '66'] if split_K else []

        def wts(y):
            v = {('S', s): cp[y][s] for s in keep}
            v.update({('D', d): dcp[y][d] for d in divs})
            v[('W', '')] = ngdp[y] - cp[y]['TOT']
            return v

        lvl = {years[0]: 1.0}
        for y in years[1:]:
            w = wts(y - 1)
            g = {('S', s): cv[y][s] / cv[y - 1][s] for s in keep}
            g.update({('D', d): dcv[y][d] / dcv[y - 1][d] for d in divs})
            g[('W', '')] = ntao[y] / ntao[y - 1]
            lvl[y] = lvl[y - 1] * sum(w[k] * g[k] for k in w) / sum(w.values())
        scale = sum(wts(REF_YEAR).values()) / lvl[REF_YEAR]   # CVM = CP at REF_YEAR
        return np.array([lvl.get(y, np.nan) * scale if y in lvl else np.nan for y in yrs])

    def effect(Yc, Kc, Lc):
        Ac = tfp(Yc, Kc, Lc)
        return [gA[w] - growth(Ac, *w, idx) for w in WINDOWS]

    res = {}
    for s in secs:
        res[s] = effect(chained_complement(s), K * (1.0 - section_capital_share(s)),
                        L - section_hours(s) * L)

    # division 64: measured hours, capital allocated within section K on hours
    h64 = np.array([clamp(dh, y)['64'] for y in yrs])
    wK = np.array([clamp(dh, y)['64'] / sum(clamp(dh, y)[d] for d in ('64', '65', '66'))
                   for y in yrs])
    res['64'] = effect(chained_complement('K', split_K=True),
                       K * (1.0 - section_capital_share('K') * wK), L - h64 * L)

    if namespace_only:
        return types.SimpleNamespace(**locals())
    return res, gA


def load():
    """Inputs, aggregates (Y, K, L, A) and the chaining functions of compute(),
    as a namespace, for the scripts that re-chain GDP on the same machinery."""
    return compute(namespace_only=True)
