#!/usr/bin/env python3
"""
Figure 1: Measured TFP in the United Kingdom and the United States, 2009-2024
(with and without banking), and the US figures quoted in Section 3.2.

    python code/figure1.py

Writes output/series/uk_us_tfp_growth.csv (growth rates on each window, with
the net effects), output/series/figure1_uk_us_paths.csv (cumulative log TFP,
1997-2024) and, drawn from that file, output/figures/figure1.png (black and
white, as in the paper) and figure1_colour.png.

Four rows, three windows. For each country the first row is measured aggregate
TFP growth and the second is the TFP growth of the same economy with banking
removed -- division 64 (SIC 2007) for the United Kingdom, "Federal Reserve
banks, credit intermediation, and related activities" (NAICS 521-522) for the
United States -- in log per cent per year over 1997-2008, 2009-2019 and
2009-2024. The slowdowns the text quotes (the 1997-2008 rate less each later
rate) are in uk_us_tfp_growth.csv, unrounded.

UNITED KINGDOM. The two rows are the aggregate TFP and the division-64
counterfactual of Table 1, computed by the same code on the same ONS files
(the parsers and the removal mechanics below are copied from
lib/removal.py), with the 2009-2019 window added:

    A_t = Y_t / (K_t^(1/3) L_t^(2/3)),

Y = real GDP at market prices (ABMI), L = whole-economy hours worked (ONS
component approach, as in Table 1), K from the permanent inventory method from 1948 on real GFCF (NPQS
deflated by YBHA/ABMI), depreciation 0.05, Kehoe-Prescott initial condition.
Removing division 64: output is the annually chain-linked Laspeyres complement
over the other nineteen sections, divisions 65 and 66, and the taxes-less-
subsidies wedge, anchored at the CVM reference year; capital is K times one
minus section K's share of the ONS published net capital stock (table 2.2.2,
chained volume) times division 64's share of section K's hours; hours are L
times one minus division 64's measured share of total hours (Table_11).
The UK rows of this table therefore agree with Table 1 to the last decimal:
row 2 minus row 1 is Table 1's division-64 entry on each shared window.

UNITED STATES. The same construction on BEA sources, each step the US
counterpart of the UK step:

  AGGREGATE  Y = real GDP (NIPA 1.1.6), K from the PIM from 1948 on nominal
             private fixed investment (NIPA 1.1.5) plus government gross
             investment (NIPA 3.9.5) deflated by the GDP deflator, delta 0.05,
             Kehoe-Prescott initial condition; L = hours worked by all
             workers in the total economy (BLS productivity programme,
             annual means of the quarterly series).

  OUTPUT     The complement is chained directly, with BEA's own formula: a
             Fisher index over the eighteen remaining components of the
             GDP-by-industry accounts (fourteen other top-level industries,
             government, and the three other finance sub-industries), with
             nominal value added (TVA105) as weights and the chain-type
             quantity indexes (TVA103) as volumes. The eighteen plus banking
             sum to GDP in current prices in every year (checked), so no
             wedge is needed. The chain of all nineteen components does not
             reproduce NIPA real GDP exactly (it falls short by 0.00 to 0.03
             points a year on the three windows), so the complement is
             anchored to NIPA GDP: its growth is NIPA real GDP growth plus
             the growth of the complement chain less that of the full chain.
             For the UK the corresponding gap is 0.001 and Table 1 needs no
             such step.

  CAPITAL    K^-b = K x (1 - s_t), with s_t the share of NAICS 521-522 in the
             net stock of all fixed assets, private and government, in
             chained 2017 dollars: fixed assets tables 3.2ESI (quantity
             index) times 3.1ESI (2017 current cost) over table 1.2 times
             table 1.1. As in Table 1 the published stock enters only as a
             ratio to itself; the PIM sets the size of the capital stock and
             BEA only its distribution.

  HOURS      L^-b = L x (1 - f_t), with f_t the hours worked in NAICS 521
             (monetary authorities) and 522 (credit intermediation), from the
             BLS productivity programme, over total-economy hours.

Python 3.9+, numpy and openpyxl.
"""
import csv
import os
import re
import sys

import numpy as np
import openpyxl

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import paths as pkg    # (main() has a local variable called paths)
import figstyle
import removal         # Table 1: the UK rows here must agree with it

THETA = 1.0 / 3.0        # capital share
DELTA = 0.05             # aggregate depreciation
PIM_START = 1948         # first year of the aggregate PIM, both countries
KY_WINDOW = 10           # Kehoe-Prescott initial condition window
REF_YEAR = 2024          # CVM reference year in the ONS low-level aggregates
BASE = 2009              # the paths file is cumulative log TFP with BASE = 0
END = 2024
WINDOWS = [(1997, 2008), (2009, 2019), (2009, 2024)]

# ------------------------------------------------------------- UK (Table 1) ---
K_DIVS = ('64', '65', '66')      # section K in Table_11
S_DIVS = ('94', '95', '96')      # section S in Table_11
T_DIVS = ('97 and 98',)          # section T (Table_11 publishes 97 and 98 together)

# ------------------------------------------------------------------- US ---
BANK = 'Federal Reserve banks, credit intermediation, and related activities'
# the partition of GDP in the GDP-by-industry accounts: fourteen top-level
# private industries, the four sub-industries of finance and insurance, and
# government -- nineteen components that sum to GDP in current prices
US_PARTITION = [
    'Agriculture, forestry, fishing, and hunting', 'Mining', 'Utilities',
    'Construction', 'Manufacturing', 'Wholesale trade', 'Retail trade',
    'Transportation and warehousing', 'Information',
    BANK, 'Securities, commodity contracts, and investments',
    'Insurance carriers and related activities',
    'Funds, trusts, and other financial vehicles',
    'Real estate and rental and leasing', 'Professional and business services',
    'Educational services, health care, and social assistance',
    'Arts, entertainment, recreation, accommodation, and food services',
    'Other services, except government', 'Government']
FA_BANK = ('Federal Reserve banks', 'Credit intermediation and related activities')
FA_REF_YEAR = 2017               # chain-type quantity indexes are 2017 = 100


# ------------------------------------------------ UK parsers (Table 1) ---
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


# ------------------------------------------------------------ US parsers ---
def parse_bea_table(path, sheet):
    """One table of a BEA 'all tables' workbook (NIPA, Fixed Assets or GDP by
    industry). The row whose first cell is 'Line' carries the years from the
    fourth column; data rows carry the line number, the label, the series
    code (blank in the industry tables) and the values. Footnote markers
    such as \\1\\ are stripped from labels.
    Returns {line: (label, code, {year: value})} and the 'Data published'
    or 'File created' date printed in the header, for the log."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = list(wb[sheet].iter_rows(values_only=True))
    wb.close()
    stamp = ''
    for r in rows[:8]:
        if r and r[0] and re.match(r'(Data published|File created)', str(r[0])):
            stamp = str(r[0]).strip()
            break
    hdr = next(r for r in rows if r and str(r[0]).strip() == 'Line')
    ycol = {}
    for j, c in enumerate(hdr):
        if j < 3:
            continue
        try:
            ycol[j] = int(str(c).strip())
        except (TypeError, ValueError):
            pass
    out = {}
    for r in rows:
        try:
            ln = int(str(r[0]).strip())
        except (TypeError, ValueError):
            continue
        lab = re.sub(r'\\\d+\\', '', str(r[1])).strip() if r[1] else ''
        code = str(r[2]).strip() if r[2] else ''
        vals = {}
        for j, y in ycol.items():
            try:
                vals[y] = float(r[j])
            except (TypeError, ValueError):
                pass
        out[ln] = (lab, code, vals)
    return out, stamp


def bea_line(table, label=None, code=None):
    """The one line of a BEA table with this label (exact, footnotes
    stripped) or this series code. Stops if there is none or several."""
    hits = [ln for ln, (lab, cd, _) in table.items()
            if (label is None or lab == label) and (code is None or cd == code)]
    if len(hits) != 1:
        raise ValueError(f'BEA table: {len(hits)} lines match label={label!r} '
                         f'code={code!r}: {hits}')
    return table[hits[0]][2]


def parse_fred_annual(path):
    """A FRED CSV of an annual series: observation_date,value."""
    out = {}
    with open(path, newline='', encoding='utf-8-sig') as fh:
        for row in csv.reader(fh):
            if row and re.fullmatch(r'\d{4}-\d{2}-\d{2}', row[0].strip()):
                try:
                    out[int(row[0][:4])] = float(row[1])
                except ValueError:
                    pass
    if not out:
        raise ValueError(f'no observations in {path}')
    return out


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


def clamp(d, y):
    return d[min(max(y, min(d)), max(d))]


YRS = np.arange(PIM_START, END + 1)
N = len(YRS)
IDX = {y: i for i, y in enumerate(YRS)}


# ---------------------------------------------------------- United Kingdom ---
def united_kingdom():
    """Aggregate TFP and TFP net of division 64, exactly as in Table 1.
    Returns (A, A_net, notes)."""
    secs, cp, cv, dcp, dcv = parse_low_level_aggregates(
        pkg.LLA)
    nk = parse_net_capital_stock(pkg.STOCKS)
    sh = parse_section_hours_shares(pkg.OPH_AUG)
    dh = parse_division_hours_shares(pkg.DIVOPH)
    check_division_sums(sh, dh)
    sh = split_s_and_t(sh, dh)
    hours_tot = parse_hours_total_component(pkg.OPH_NOV)
    ntao = parse_ons_timeseries_csv(pkg.NTAO)
    ngdp = parse_ons_timeseries_csv(pkg.YBHA)
    rgdp = parse_ons_timeseries_csv(pkg.ABMI)
    ngfcf = parse_ons_timeseries_csv(pkg.NPQS)

    years = [y for y in sorted(cp) if 1997 <= y <= END]
    yrs = YRS
    Yr = np.array([rgdp[y] for y in yrs], float)
    P = np.array([ngdp[y] for y in yrs], float) / Yr          # GDP deflator
    Inv = np.array([ngfcf[y] for y in yrs], float) / P        # real GFCF
    L = np.array([hours_tot.get(y, np.nan) for y in yrs], float)
    K = pim(Inv, DELTA, Yr, N)
    A = tfp(Yr, K, L)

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

    # division 64: measured hours, capital allocated within section K on hours
    h64 = np.array([clamp(dh, y)['64'] for y in yrs])
    wK = np.array([clamp(dh, y)['64'] / sum(clamp(dh, y)[d] for d in ('64', '65', '66'))
                   for y in yrs])
    A_net = tfp(chained_complement('K', split_K=True),
                K * (1.0 - section_capital_share('K') * wK), L - h64 * L)

    # the no-removal complement must reproduce ABMI growth: the check that
    # lets Table 1 and this table chain the complement without anchoring it
    full = chained_complement(None)
    gap = max(abs(growth(full, *w, IDX) - growth(Yr, *w, IDX)) for w in WINDOWS)
    notes = {'uk_full_chain_vs_abmi_max_gap': gap,
             'uk_h64': {y: float(h64[IDX[y]]) for y in (1997, 2009, 2019, 2024)},
             'uk_s64': {y: float(section_capital_share('K')[IDX[y]] * wK[IDX[y]])
                        for y in (1997, 2009, 2019, 2024)}}
    return A, A_net, notes


# ----------------------------------------------------------- United States ---
def united_states():
    """Aggregate TFP and TFP net of NAICS 521-522. Returns (A, A_net, notes)."""
    yrs = YRS
    nipa1 = os.path.join(pkg.BEA, 'nipa_Section1All_xls.xlsx')
    T10105, stamp = parse_bea_table(nipa1, 'T10105-A')     # GDP, current dollars
    T10106, _ = parse_bea_table(nipa1, 'T10106-A')         # GDP, chained 2017 dollars
    T30905, _ = parse_bea_table(os.path.join(pkg.BEA, 'nipa_Section3All_xls.xlsx'), 'T30905-A')
    va_path = os.path.join(pkg.BEA, 'GDPbyInd_ValueAdded.xlsx')
    TVA105, stamp_ind = parse_bea_table(va_path, 'TVA105-A')   # value added, $m
    TVA103, _ = parse_bea_table(va_path, 'TVA103-A')           # quantity indexes
    fa1 = os.path.join(pkg.BEA, 'fa_Section1All_xls.xlsx')
    fa3 = os.path.join(pkg.BEA, 'fa_Section3All_xls.xlsx')
    FA101, stamp_fa = parse_bea_table(fa1, 'FAAt101-A')    # net stock, current cost
    FA102, _ = parse_bea_table(fa1, 'FAAt102-A')           # net stock, quantity index
    FA301, _ = parse_bea_table(fa3, 'FAAt301ESI-A')        # private, by industry, CC
    FA302, _ = parse_bea_table(fa3, 'FAAt302ESI-A')        # private, by industry, QI

    ngdp = bea_line(T10105, 'Gross domestic product', 'A191RC')
    rgdp = bea_line(T10106, 'Gross domestic product', 'A191RX')
    pfi = bea_line(T10105, 'Fixed investment', 'A007RC')           # private
    gov = bea_line(T30905, 'Gross investment', 'A782RC')           # government
    # hours: BLS, hours worked by all workers in the total economy, billions
    hours = {}
    with open(os.path.join(pkg.BLS, 'bls_total_economy_hours_all_workers.csv')) as fh:
        for r in csv.reader(fh):
            if r and re.fullmatch(r'\d{4}', r[0]):
                hours[int(r[0])] = float(r[1])
    Yr = np.array([rgdp[y] for y in yrs], float)
    P = np.array([ngdp[y] for y in yrs], float) / Yr          # GDP deflator
    Inv = np.array([pfi[y] + gov[y] for y in yrs], float) / P  # real investment
    L = np.array([hours[y] for y in yrs], float)
    K = pim(Inv, DELTA, Yr, N)
    A = tfp(Yr, K, L)

    # ---- output: Fisher chain of the GDP-by-industry partition ----------
    cp = {lab: bea_line(TVA105, lab) for lab in US_PARTITION}
    qi = {lab: bea_line(TVA103, lab) for lab in US_PARTITION}
    gdp_cp = bea_line(TVA105, 'Gross domestic product')
    gdp_qi = bea_line(TVA103, 'Gross domestic product')
    years = [y for y in sorted(gdp_cp) if y <= END]
    for y in years:
        s = sum(cp[lab][y] for lab in cp)
        if abs(s / gdp_cp[y] - 1.0) > 1e-5:
            raise ValueError(f'{y}: the {len(cp)} components sum to {s:.0f}, '
                             f'GDP is {gdp_cp[y]:.0f}')
        if abs(gdp_cp[y] / ngdp[y] - 1.0) > 1e-6:
            raise ValueError(f'{y}: GDP differs between the industry and NIPA workbooks')
        # the GDP quantity index is printed to three decimals, hence 1e-4
        if y > years[0] and abs((gdp_qi[y] / gdp_qi[y - 1]) / (rgdp[y] / rgdp[y - 1]) - 1) > 1e-4:
            raise ValueError(f'{y}: real GDP growth differs between the industry '
                             f'and NIPA workbooks -- mixed vintages?')

    def fisher(keep):
        """Year-on-year Fisher quantity relatives of the aggregate of the
        components in `keep`: nominal value added as weights, chain-type
        quantity indexes as volumes -- BEA's own aggregation."""
        out = {}
        for y in years[1:]:
            lasp = (sum(cp[k][y - 1] * qi[k][y] / qi[k][y - 1] for k in keep)
                    / sum(cp[k][y - 1] for k in keep))
            paas = (sum(cp[k][y] for k in keep)
                    / sum(cp[k][y] * qi[k][y - 1] / qi[k][y] for k in keep))
            out[y] = np.sqrt(lasp * paas)
        return out

    full = fisher(list(cp))
    comp = fisher([k for k in cp if k != BANK])
    # the full chain against NIPA real GDP, on each window
    gaps = {}
    for a, b in WINDOWS:
        chain = 100.0 * sum(np.log(full[y]) for y in range(a + 1, b + 1)) / (b - a)
        gaps[(a, b)] = chain - growth(Yr, a, b, IDX)
    # complement anchored to NIPA GDP: level set at the first year by the
    # nominal share, growth = NIPA growth + (complement chain - full chain)
    Yc = {years[0]: rgdp[years[0]] * sum(cp[k][years[0]] for k in cp if k != BANK)
          / gdp_cp[years[0]]}
    for y in years[1:]:
        Yc[y] = Yc[y - 1] * (rgdp[y] / rgdp[y - 1]) * comp[y] / full[y]
    Y_net = np.array([Yc.get(y, np.nan) for y in yrs], float)
    # check: backing banking straight out of the published GDP index with
    # Fisher weights (two components, GDP and banking) must give the same
    # complement to within 0.005 points a year on every window; it does, to
    # 0.001. The bottom-up chain is kept because it is the paper's procedure.
    back = {}
    for y in years[1:]:
        lasp = ((gdp_cp[y - 1] * gdp_qi[y] / gdp_qi[y - 1] - cp[BANK][y - 1] * qi[BANK][y] / qi[BANK][y - 1])
                / (gdp_cp[y - 1] - cp[BANK][y - 1]))
        paas = ((gdp_cp[y] - cp[BANK][y])
                / (gdp_cp[y] * gdp_qi[y - 1] / gdp_qi[y] - cp[BANK][y] * qi[BANK][y - 1] / qi[BANK][y]))
        back[y] = np.sqrt(lasp * paas)
    for a, b in WINDOWS:
        g_back = 100.0 * sum(np.log(back[y]) for y in range(a + 1, b + 1)) / (b - a)
        if abs(g_back - growth(Y_net, a, b, IDX)) > 5e-3:
            raise ValueError(f'{a}-{b}: anchored complement {growth(Y_net, a, b, IDX):+.4f} '
                             f'vs banking backed out of GDP {g_back:+.4f}')

    # ---- capital: share of the net stock of all fixed assets, chained $ --
    tot_cc = bea_line(FA101, 'Fixed assets')          # private and government
    tot_qi = bea_line(FA102, 'Fixed assets')
    if any(abs(bea_line(FA301, 'Private fixed assets')[y] / bea_line(FA101, 'Private')[y] - 1)
           > 1e-6 for y in tot_cc if y in bea_line(FA301, 'Private fixed assets')):
        raise ValueError('private fixed assets differ between FA tables 1.1 and 3.1ESI')
    bank_cc = [bea_line(FA301, lab) for lab in FA_BANK]
    bank_qi = [bea_line(FA302, lab) for lab in FA_BANK]
    s = {}
    for y in tot_cc:
        if all(y in c and y in q for c, q in zip(bank_cc, bank_qi)):
            num = sum(q[y] / 100.0 * c[FA_REF_YEAR] for c, q in zip(bank_cc, bank_qi))
            s[y] = num / (tot_qi[y] / 100.0 * tot_cc[FA_REF_YEAR])
    s_cc = {y: sum(c[y] for c in bank_cc) / tot_cc[y] for y in s}      # for the log only
    S = np.array([clamp(s, y) for y in yrs])

    # ---- hours: BLS hours worked in NAICS 521 and 522 (millions) over
    # total-economy hours (billions)
    h521 = parse_fred_annual(os.path.join(pkg.BLS, 'fred_IPUKN521L200000000.csv'))
    h522 = parse_fred_annual(os.path.join(pkg.BLS, 'fred_IPUKN522L200000000.csv'))
    f = {y: (h521[y] + h522[y]) / 1000.0 / hours[y] for y in h522 if y in h521 and y in hours}
    F = np.array([clamp(f, y) for y in yrs])
    notes_f = {y: clamp(f, y) for y in (1997, 2009, 2019, 2024)}

    A_net = tfp(Y_net, K * (1.0 - S), L * (1.0 - F))
    notes = {'stamps': {'nipa': stamp, 'industry': stamp_ind, 'fixed assets': stamp_fa},
             'us_full_chain_minus_nipa': gaps,
             'us_bank_va': {w: (100.0 * np.log(qi[BANK][w[1]] / qi[BANK][w[0]]) / (w[1] - w[0]),
                                100.0 * cp[BANK][w[0]] / gdp_cp[w[0]],
                                100.0 * cp[BANK][w[1]] / gdp_cp[w[1]]) for w in WINDOWS},
             'us_s': {y: s[y] for y in (1997, 2009, 2019, 2024)},
             'us_s_current_cost': {y: s_cc[y] for y in (1997, 2009, 2019, 2024)},
             'us_f': {y: clamp(f, y) for y in (1997, 2009, 2019, 2024)}}
    return A, A_net, notes


# ----------------------------------------------------------------- main ---
ROWS = [('uk_published', 'United Kingdom, as published'),
        ('uk_net_64', 'net of division 64 (banking)'),
        ('us_published', 'United States, as published'),
        ('us_net_521_22', 'net of banking (521--22)')]


def main():
    A_uk, N_uk, uk = united_kingdom()
    A_us, N_us, us = united_states()
    series = {'uk_published': A_uk, 'uk_net_64': N_uk,
              'us_published': A_us, 'us_net_521_22': N_us}
    g = {k: [growth(v, *w, IDX) for w in WINDOWS] for k, v in series.items()}

    # ---- cumulative log paths, BASE = 0, and the table recomputed from them
    paths = {k: 100.0 * np.log(v / v[IDX[BASE]]) for k, v in series.items()}
    for k in series:
        for (a, b), val in zip(WINDOWS, g[k]):
            assert abs((paths[k][IDX[b]] - paths[k][IDX[a]]) / (b - a) - val) < 1e-9

    # ---- the UK rows against Table 1 (lib/removal.py)
    if True:
        res1, gA1 = removal.compute()
        agg = [gA1[w] for w in removal.WINDOWS]
        e64 = res1['64']
        checks = [('aggregate 1997-2008', agg[0], g['uk_published'][0]),
                  ('aggregate 2009-2024', agg[1], g['uk_published'][2]),
                  ('division 64 1997-2008', e64[0], g['uk_published'][0] - g['uk_net_64'][0]),
                  ('division 64 2009-2024', e64[1], g['uk_published'][2] - g['uk_net_64'][2])]
        bad = [(n, a, b) for n, a, b in checks if abs(a - b) > 5e-5]
        if bad:
            sys.exit('the UK rows do not agree with Table 1: '
                     + '; '.join(f'{n}: Table 1 {a:+.4f}, here {b:+.4f}' for n, a, b in bad))
        print('UK rows agree with Table 1 (aggregate and division 64, both shared windows, to 4 decimals)')

    # ---- report
    print('\nTFP growth with and without banking, log % per year')
    print(f'  {"":<34}{"1997-2008":>11}{"2009-2019":>11}{"2009-2024":>11}')
    for key, lab in ROWS:
        a, b, c = g[key]
        print(f'  {lab:<34}{a:>+11.2f}{b:>+11.2f}{c:>+11.2f}')
    for cty, pub, net in (('UK, division 64', 'uk_published', 'uk_net_64'),
                          ('US, NAICS 521-22', 'us_published', 'us_net_521_22')):
        eff = [g[net][i] - g[pub][i] for i in range(3)]
        print(f'  {cty + ": net less published":<34}'
              + ''.join(f'{e:>+11.3f}' for e in eff))
    print('  slowdowns (1997-2008 less 2009-2019, then less 2009-2024), unrounded: '
          + '; '.join(f'{lab.split(",")[0] if "," in lab else lab} {g[k][0] - g[k][1]:.2f} / '
                      f'{g[k][0] - g[k][2]:.2f}' for k, lab in ROWS))
    print(f'\n  UK: no-removal complement vs ABMI, largest gap on the three windows: '
          f'{uk["uk_full_chain_vs_abmi_max_gap"]:.4f} pp/yr')
    print('  US: full Fisher chain less NIPA real GDP: '
          + ', '.join(f'{a}-{b} {v:+.4f}' for (a, b), v in us['us_full_chain_minus_nipa'].items())
          + ' pp/yr (the complement is anchored to NIPA GDP)')
    print('  US banking (521-22): real value added '
          + ', '.join(f'{a}-{b} {v[0]:+.2f}%/yr (nominal share {v[1]:.2f}% -> {v[2]:.2f}%)'
                      for (a, b), v in us['us_bank_va'].items()))
    print('  UK division 64: hours share ' + ', '.join(f'{y} {100 * v:.2f}%' for y, v in uk['uk_h64'].items()))
    print('                  capital share ' + ', '.join(f'{y} {100 * v:.2f}%' for y, v in uk['uk_s64'].items()))
    print('  US 521-22: hours share ' + ', '.join(f'{y} {100 * v:.2f}%' for y, v in us['us_f'].items()))
    print('             capital share, chained 2017$ '
          + ', '.join(f'{y} {100 * v:.2f}%' for y, v in us['us_s'].items()))
    print('             (current cost, not used: '
          + ', '.join(f'{y} {100 * v:.2f}%' for y, v in us['us_s_current_cost'].items()) + ')')
    print('  BEA workbooks: ' + '; '.join(f'{k}: {v}' for k, v in us['stamps'].items()))

    # ---- files
    with open(os.path.join(pkg.SER, 'uk_us_tfp_growth.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['row', 'label', 'g_1997_2008', 'g_2009_2019', 'g_2009_2024',
                    'slowdown_to_2019', 'slowdown_to_2024'])
        for key, lab in ROWS:
            a, b, c = g[key]
            w.writerow([key, lab.replace('--', '-'), f'{a:.4f}', f'{b:.4f}', f'{c:.4f}',
                        f'{a - b:.4f}', f'{a - c:.4f}'])
        for key, lab, pub, net in (('uk_effect_64', 'UK: net of 64 less published',
                                    'uk_published', 'uk_net_64'),
                                   ('us_effect_521_22', 'US: net of 521-22 less published',
                                    'us_published', 'us_net_521_22')):
            e = [g[net][i] - g[pub][i] for i in range(3)]
            w.writerow([key, lab, f'{e[0]:.4f}', f'{e[1]:.4f}', f'{e[2]:.4f}',
                        f'{e[0] - e[1]:.4f}', f'{e[0] - e[2]:.4f}'])
    with open(os.path.join(pkg.SER, 'figure1_uk_us_paths.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['year'] + [k for k, _ in ROWS])
        for y in range(1997, END + 1):
            w.writerow([y] + [f'{paths[k][IDX[y]]:.4f}' for k, _ in ROWS])

    print('wrote output/series/uk_us_tfp_growth.csv and figure1_uk_us_paths.csv')
    return g, series, uk, us


# ---------------------------------------------------------------- figure ---
def figure(st, out):
    """Measured TFP with and without banking, 2009 = 0, drawn from
    output/series/figure1_uk_us_paths.csv; st is figstyle.BW or figstyle.COLOUR."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    W0, W1 = 2009, 2024
    with open(os.path.join(pkg.SER, 'figure1_uk_us_paths.csv'), newline='') as fh:
        rows = {int(r['year']): r for r in csv.DictReader(fh)}
    xs = list(range(W0, W1 + 1))

    def s(k):
        b = float(rows[W0][k])
        return np.array([float(rows[y][k]) - b for y in xs])

    DASH = figstyle.DASH
    plt.rcdefaults()
    plt.rcParams.update({'font.size': 11.5})
    fig, a1 = plt.subplots(figsize=(8.6, 5.3))
    ends = []
    for k, lab, c, ls in (('uk_published', 'United Kingdom', st['uk'], '-'),
                          ('uk_net_64', 'United Kingdom, without banking', st['uk'], DASH),
                          ('us_published', 'United States', st['us'], '-'),
                          ('us_net_521_22', 'United States, without banking', st['us'], DASH)):
        y = s(k)
        a1.plot(xs, y, color=c, lw=2.6 if ls == '-' else 2.2, ls=ls, label=lab)
        a1.annotate(f'{y[-1]:.1f}', (xs[-1], y[-1]), color=c, fontsize=10, xytext=(5, 0),
                    textcoords='offset points', va='center')
        ends.append(f'{y[-1]:.1f}')
    a1.set_title('Measured TFP, with and without banking', fontsize=13)
    a1.set_ylabel('Log points, 2009 = 0')
    a1.legend(frameon=False, fontsize=10, loc='upper left', handlelength=st['hl2'])
    a1.axhline(0, color='gray', lw=0.8)
    a1.set_xlim(W0, W1 + 1.3)
    a1.set_xticks(range(W0, W1 + 1, 3))
    a1.grid(alpha=0.22)
    plt.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)
    if st['grey']:
        figstyle.to_grey(out, out)
    print('wrote', os.path.relpath(out, pkg.ROOT), '| end values:', ' '.join(ends))


if __name__ == '__main__':
    main()
    figure(figstyle.BW, os.path.join(pkg.FIG, 'figure1.png'))
    figure(figstyle.COLOUR, os.path.join(pkg.FIG, 'figure1_colour.png'))
