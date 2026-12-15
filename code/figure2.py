#!/usr/bin/env python3
"""
Figure 2: Measured TFP in the United Kingdom and Europe, 2009-2024 --
cumulative measured TFP, Britain against seventeen European peers: as
published, and with division 64 (banking) removed from every economy.

    python code/figure2.py

Step 1 extracts from Eurostat's bulk nama_10_nfa_st file the sliver the figure
needs: net fixed assets (asset N11N) at current replacement cost in national
currency (CRC_MNAC), for the total economy and for section K, for the seventeen
peers. Current replacement cost is additive across industries, so K/TOTAL is a
clean share; a ratio of two chained-volume series would not be. It writes
output/series/eurostat_net_fixed_assets_section_k.csv.

Step 2 writes output/series/figure2_europe_paths.csv (every path drawn,
2009 = 0, four decimals; the figure is drawn from this file),
output/series/figure2_europe_statistics.csv (every number Section 3.2 quotes,
plus the allocator shares and imputation flags for every economy) and the
figure: output/figures/figure2.png (black and white, as in the paper: the
colour drawing converted to greyscale) and figure2_colour.png.

TWO PANELS, ONE CONSTRUCTION. Both panels plot 100 * log(A_t / A_2009) for
each economy: the peer group as 10th-90th and 25th-75th percentile ribbons
with its median, and the United Kingdom as a line. The left panel uses the
published economy; the right panel removes division 64 from every economy,
the peers and Britain alike, so that the comparison cannot be driven by
banking being a common European drag.

AGGREGATE TFP, every economy. Cobb-Douglas with a capital share of one
third,

    A_t = Y_t / (K_t^(1/3) L_t^(2/3)),

Y = GDP in chained volumes, L = total hours worked, and K built by the
permanent inventory method on real gross fixed capital formation (nominal
GFCF deflated by the GDP deflator), depreciation 0.05, Kehoe-Prescott
initial condition (K/Y in the first year equals the mean K/Y over the
following ten years). For the peers the PIM starts at the first year of a
country's contiguous Eurostat record and must have at least twelve years of
investment before 2008; for Britain it starts in 1948, as in Table 1. The
aggregate capital stock is this PIM stock for every economy including the
UK; the industry capital data below supply SHARES of it, never levels.

REMOVING DIVISION 64 replaces all three arguments, with ONE allocator for the
two inputs:

    r_t   = division 64 hours / section K hours        (the within-K ratio)
    l_64  = r_t x (section K hours   / total hours)
    s_64  = r_t x (section K capital / total capital)

  OUTPUT   the exact chained complement. The volume growth of "GVA less
           division 64" is backed out of total GVA and division 64 with
           previous-year current-price weights, then chained with the
           taxes-less-subsidies wedge (GDP less GVA) to give GDP net of
           banking. Never a chained volume subtracted from a chained volume.
           Division 64's value added is used here and only here.
  HOURS    L x (1 - l_64). Peers: hours by industry from nama_10_a64_e.
           Britain: division 64 from the ONS division-level productivity
           release (Table_11), section K and the total from the ONS output
           per hour release (Table_10) -- measured, not extrapolated.
  CAPITAL  K x (1 - s_64). Peers: section K's share of net fixed assets at
           current replacement cost (nama_10_nfa_st, CRC_MNAC, N11N), which
           is additive across industries. Britain: section K's share of the
           ONS published net capital stock (table 2.2.2), K over TOTAL.

IMPUTATION, where a country does not publish a piece of this:
  - Belgium, Germany and France publish no division 64 hours. Their within-K
    ratio r_t is the panel median in year t over the countries that publish
    it; it multiplies each country's OWN section K hours share and OWN
    section K capital share. One borrowed number, two uses.
  - Portugal publishes division 64 hours from 2010. Its own 2010 ratio is
    carried back to 2009 and applied to its own 2009 shares.
  - Norway's net fixed assets end in 2022; its 2022 capital share is carried
    to 2023.
  - Switzerland publishes no fixed assets by industry. Its section K capital
    share is R times its section K hours share, where R is the panel median
    across the sixteen countries that publish both of (section K capital
    share / section K hours share), computed here from the data (about 0.53:
    finance holds about half as much of the economy's fixed capital as of
    its hours).
  Every imputation is flagged in figure2_europe_statistics.csv.

PEER GROUP. The EU15 plus Switzerland, Iceland and Norway: seventeen
economies. A country is in the panel if its aggregate record is contiguous
through 2023 and reaches back twelve years before 2008.

WINDOW 2009-2023, base 2009: division 64 industry detail ends in 2023 for
part of the panel, and both panels must share one window.

Written for the UK productivity / banking drag project. Python 3.9+,
numpy, openpyxl and matplotlib.
"""
import csv
import gzip
import hashlib
import math
import os
import re
import sys
import warnings

import numpy as np
import openpyxl

warnings.filterwarnings('ignore')

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import figstyle
import paths

THETA = 1.0 / 3.0        # capital share
DELTA = 0.05             # depreciation, every economy
PIM_START = 1948         # first year of the UK PIM
KY_WINDOW = 10           # Kehoe-Prescott initial condition window
REF_YEAR = 2024          # CVM reference year in the ONS low-level aggregates (BB2026)
MIN_HISTORY = 12         # years of investment a peer needs before SCREEN_YEAR

SCREEN_YEAR = 2008       # the data screen sits here ...
BASE_YEAR = 2009         # ... the picture here
END = 2024               # last year of the window
MIN_END = 2023           # a peer whose record ends here (Norway) stays in, through MIN_END
WINDOW = range(BASE_YEAR, END + 1)

PEERS = set('AT BE CH DE DK ES FI FR EL IE IS IT LU NL NO PT SE'.split())
NAMES = {'AT': 'Austria', 'BE': 'Belgium', 'CH': 'Switzerland',
         'DE': 'Germany', 'DK': 'Denmark', 'EL': 'Greece', 'ES': 'Spain',
         'FI': 'Finland', 'FR': 'France', 'IE': 'Ireland', 'IS': 'Iceland',
         'IT': 'Italy', 'LU': 'Luxembourg', 'NL': 'Netherlands',
         'NO': 'Norway', 'PT': 'Portugal', 'SE': 'Sweden',
         'UK': 'United Kingdom'}

UKC, BANKC = '#c1440e', '#a8790a'
INK, BAND = '#14213d', '#8d99ae'

FILES = dict(
    # Eurostat, bulk download of 6 November 2026
    gdp=os.path.join(paths.EUROSTAT, 'estat_nama_10_gdp.tsv.gz'),
    a64=os.path.join(paths.EUROSTAT, 'estat_nama_10_a64.tsv.gz'),
    a64_e=os.path.join(paths.EUROSTAT, 'estat_nama_10_a64_e.tsv.gz'),
    # extract of estat_nama_10_nfa_st, written by extract_fixed_assets() below
    nfa=os.path.join(paths.SER, 'eurostat_net_fixed_assets_section_k.csv'),
    # ONS
    lla=paths.LLA, stocks=paths.STOCKS,
    oph=paths.OPH_AUG,                          # Table_10, hours by section
    divoph=paths.DIVOPH,                        # Table_11, hours by division
    oph_total=paths.OPH_NOV,                    # Table_4, whole-economy hours (component approach)
    ybha=paths.YBHA, abmi=paths.ABMI, npqs=paths.NPQS, ntao=paths.NTAO)


# ------------------------------------------- step 1: the Eurostat extract ---
SRC = os.path.join(paths.EUROSTAT, 'estat_nama_10_nfa_st.tsv.gz')
OUT = os.path.join(paths.SER, 'eurostat_net_fixed_assets_section_k.csv')
UNIT, ASSET, NACE = 'CRC_MNAC', 'N11N', ('TOTAL', 'K')


def extract_fixed_assets(path=SRC):
    """Step 1: the section K and total net fixed assets of the peers, from the bulk file."""
    rows = []
    with gzip.open(path, 'rt', encoding='utf-8') as fh:
        head = fh.readline().rstrip('\n').split('\t')
        dims = head[0].split('\\')[0].split(',')          # freq,unit,nace_r2,asset10,geo
        years = [c.strip() for c in head[1:]]
        for line in fh:
            key, _, rest = line.rstrip('\n').partition('\t')
            k = dict(zip(dims, key.split(',')))
            if (k['freq'], k['unit'], k['asset10']) != ('A', UNIT, ASSET):
                continue
            if k['nace_r2'] not in NACE or k['geo'] not in PEERS:
                continue
            for y, v in zip(years, rest.split('\t')):
                v = v.strip().split(' ')[0]               # drop observation flags
                if v and v != ':':
                    rows.append((k['geo'], k['nace_r2'], int(y), float(v)))
    rows.sort()
    with open(OUT, 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['geo', 'nace_r2', 'year', 'net_fixed_assets_crc_mnac'])
        for r in rows:
            w.writerow([r[0], r[1], r[2], f'{r[3]:.1f}'])
    sha = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    geos = sorted({r[0] for r in rows})
    print(f'source {os.path.basename(path)}: {os.path.getsize(path)} bytes, sha256 {sha}')
    print(f'wrote {OUT}: {len(rows)} rows, {len(geos)} economies '
          f'({", ".join(geos)}); missing: {", ".join(sorted(PEERS - set(geos))) or "none"}')


# --------------------------------------------------------------- parsers ---
def bulk_cube(path, want):
    """Eurostat bulk-download TSV (gzip) -> {(dims..., time): value},
    restricted to the (unit, nace_r2, na_item) triples in `want` (nace_r2
    None for a dataset without that dimension). The first column holds the
    comma-separated dimension values, the others one year each; observation
    flags (p, e, b, ...) are dropped and ':' is missing."""
    out = {}
    with gzip.open(path, 'rt', encoding='utf-8') as fh:
        head = fh.readline().rstrip('\n').split('\t')
        dims = head[0].split('\\')[0].split(',')
        years = [c.strip() for c in head[1:]]
        iu, ii = dims.index('unit'), dims.index('na_item')
        inace = dims.index('nace_r2') if 'nace_r2' in dims else None
        for line in fh:
            key, _, rest = line.rstrip('\n').partition('\t')
            k = key.split(',')
            if (k[iu], k[inace] if inace is not None else None, k[ii]) not in want:
                continue
            for y, v in zip(years, rest.split('\t')):
                v = v.strip().split(' ')[0]
                if v and v != ':':
                    out[tuple(k) + (y,)] = float(v)
    return out


def pick(c, geo, unit, item, nace=None):
    """One annual series {year: value} out of a cube."""
    out = {}
    for k in c:
        d = (dict(zip(('freq', 'unit', 'nace_r2', 'na_item', 'geo', 'time'), k))
             if len(k) == 6 else
             dict(zip(('freq', 'unit', 'na_item', 'geo', 'time'), k)))
        if d['unit'] != unit or d['na_item'] != item or d['geo'] != geo:
            continue
        if nace is not None and d.get('nace_r2') != nace:
            continue
        out[int(d['time'])] = c[k]
    return out


def read_nfa_extract(path):
    """eurostat_net_fixed_assets_section_k.csv (made by eurostat_extract_fixed_assets.py) ->
    {(geo, nace): {year: net fixed assets, CRC, national currency}}."""
    out = {}
    with open(path, newline='') as fh:
        for r in csv.DictReader(fh):
            out.setdefault((r['geo'], r['nace_r2']), {})[int(r['year'])] = \
                float(r['net_fixed_assets_crc_mnac'])
    return out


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
    volume, GBP bn, plus the TOTAL row. Returns {section: {year: value}}."""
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
        raise ValueError('TOTAL row not found in capital stocks table 2.2.2')
    return out


def parse_section_hours_shares(path):
    """ONS output per hour worked, Table_10: annual hours worked by section.
    Row 5 carries the section letters, column 1 the whole-economy total.
    Returns {year: {section: share of total hours}} (fractions)."""
    rows = list(openpyxl.load_workbook(path, read_only=True, data_only=True)['Table_10']
                .iter_rows(values_only=True))
    cols = {str(c).strip(): j for j, c in enumerate(rows[4])
            if c is not None and len(str(c).strip()) == 1 and str(c).strip().isalpha()}
    out = {}
    for r in rows[7:]:
        try:
            y = int(str(r[0]).strip())
        except (TypeError, ValueError):
            continue
        tot = float(r[1])
        out[y] = {s: float(r[j]) / tot for s, j in cols.items()}
    return out


def parse_division_hours(path, sheet='Table_11'):
    """Measured hours worked by SIC division, from the ONS division-level
    productivity dataset (Table_11 of the 18 August 2026 release: annual hours worked,
    levels). Row 5 carries the SIC division coverage of each column.
    Returns ({year: {column_key: hours share of the whole economy}},
    {column_key: [division codes covered]})."""
    def _expand(code):
        code = re.sub(r'\s*\([^)]*\)', '', str(code)).strip()
        m = re.fullmatch(r'(\d{2})\s+to\s+(\d{2})', code)
        if m:
            return [f"{i:02d}" for i in range(int(m.group(1)), int(m.group(2)) + 1)]
        m = re.fullmatch(r'(\d{2})\s+and\s+(\d{2})', code)
        if m:
            return [m.group(1), m.group(2)]
        if re.fullmatch(r'\d{2}', code):
            return [code]
        return []

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = list(wb[sheet].iter_rows(values_only=True))
    wb.close()
    div_row = next(r for r in rows[:9]
                   if r[0] and str(r[0]).strip().lower().endswith('division'))
    name_row = next(r for r in rows[:9]
                    if r[0] and str(r[0]).strip().lower() == 'year')
    groups, total_col = {}, None
    for j, c in enumerate(div_row):
        if c is None or j == 0:
            continue
        s = str(c).strip()
        nm = str(name_row[j]) if j < len(name_row) and name_row[j] else ''
        if 'whole economy' in nm.lower():
            total_col = j
            continue
        ds = _expand(s)
        if ds:
            groups[s] = (j, ds)
    data = {}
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
        rec = {}
        for key, (j, _ds) in groups.items():
            try:
                rec[key] = float(r[j]) / tot
            except (TypeError, ValueError):
                pass
        data[y] = rec
    return data, {k: v[1] for k, v in groups.items()}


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


def contiguous(*dicts):
    """The last contiguous run of years, ending no later than END, in which
    every series is present."""
    ys = sorted(set.intersection(*[set(d) for d in dicts]))
    ys = [y for y in ys if y <= END]
    run = [ys[0]] if ys else []
    for y in ys[1:]:
        run = run + [y] if y == run[-1] + 1 else [y]
    return run


def net_of_64(y_cl, g_cp, g_cl, v_cp, v_cl, t_cp, t_cl, run):
    """GDP volume net of division 64, anchored to published GDP. Two chains
    with previous-year current-price weights: the full economy (GVA less 64,
    division 64, and taxes less subsidies on products) and the same without
    division 64. The wedge enters with its published value and volume
    (nama_10_gdp D21X31). The complement's growth is published GDP growth
    times (complement chain / full chain): where GDP = GVA + D21X31, as in
    sixteen of the seventeen peers, the full chain equals GDP to 0.0005
    points a year and the anchor changes nothing; for Ireland it absorbs the
    statistical discrepancy (YA1) into the rest of the economy, as the US
    complement of figure1.py absorbs BEA's."""
    lvl = {run[0]: y_cl[run[0]]}
    for y in run[1:]:
        w64 = v_cp[y - 1]
        wrest = g_cp[y - 1] - w64
        wwedge = t_cp[y - 1]
        if wrest <= 0:
            return None
        grest = ((g_cp[y - 1] * (g_cl[y] / g_cl[y - 1]))
                 - (w64 * (v_cl[y] / v_cl[y - 1]))) / wrest
        gwedge = t_cl[y] / t_cl[y - 1]
        g64 = v_cl[y] / v_cl[y - 1]
        if grest <= 0:
            return None
        comp = (wrest * grest + wwedge * gwedge) / (wrest + wwedge)
        full = (wrest * grest + w64 * g64 + wwedge * gwedge) / (wrest + w64 + wwedge)
        lvl[y] = lvl[y - 1] * (y_cl[y] / y_cl[y - 1]) * comp / full
    return lvl


def fill_window(series, window):
    """Carry the nearest published value into the years of `window` the
    series lacks. Returns (filled {year: value}, [years filled])."""
    pub = sorted(y for y in series if y in window)
    if not pub:
        return {}, []
    out, filled = {}, []
    for y in window:
        if y in series:
            out[y] = series[y]
        else:
            out[y] = series[min(pub, key=lambda p: (abs(p - y), p))]
            filled.append(y)
    return out, filled


def allocators(hrs, nfa):
    """Division 64's share of hours (l_64) and of capital (s_64), every peer,
    every year of the window, on the one within-K ratio. Returns
    (l64, s64, flags, diagnostics)."""
    ratio, hs, ks = {}, {}, {}
    for g in sorted(PEERS):
        ht = pick(hrs, g, 'THS_HW', 'EMP_DC', nace='TOTAL')
        hk = pick(hrs, g, 'THS_HW', 'EMP_DC', nace='K')
        h64 = pick(hrs, g, 'THS_HW', 'EMP_DC', nace='K64')
        ratio[g] = {y: h64[y] / hk[y] for y in WINDOW if y in h64 and y in hk and hk[y]}
        hs[g] = {y: hk[y] / ht[y] for y in WINDOW if y in hk and y in ht and ht[y]}
        kt, kk = nfa.get((g, 'TOTAL'), {}), nfa.get((g, 'K'), {})
        ks[g] = {y: kk[y] / kt[y] for y in WINDOW if y in kk and y in kt and kt[y]}

    # panel median within-K ratio, year by year, over the countries that
    # publish it in that year
    rmed = {y: float(np.median([ratio[g][y] for g in PEERS if y in ratio[g]]))
            for y in WINDOW}
    # capital-intensity ratio R: per country, the mean over the window of
    # (section K capital share / section K hours share); R is the panel median
    ci = {g: float(np.mean([ks[g][y] / hs[g][y] for y in WINDOW
                            if y in ks[g] and y in hs[g]]))
          for g in PEERS if ks[g] and hs[g]}
    R = float(np.median(list(ci.values())))

    l64, s64, flags = {}, {}, {}
    for g in sorted(PEERS):
        notes = []
        if ratio[g]:
            r, filled = fill_window(ratio[g], WINDOW)
            if filled:
                src = min(ratio[g], key=lambda p: abs(p - filled[0]))
                notes.append(f'within-K hours ratio of {src} carried to '
                             f'{", ".join(map(str, filled))}')
        else:
            r = dict(rmed)
            notes.append('within-K hours ratio borrowed: panel median by year')
        if ks[g]:
            k, filled = fill_window(ks[g], WINDOW)
            if filled:
                src = min(ks[g], key=lambda p: abs(p - filled[0]))
                notes.append(f'section K capital share of {src} carried to '
                             f'{", ".join(map(str, filled))}')
        else:
            k = {y: R * hs[g][y] for y in WINDOW if y in hs[g]}
            notes.append(f'section K capital share imputed as R x hours share, R = {R:.3f}')
        h, filled = fill_window(hs[g], WINDOW)
        if filled:
            notes.append(f'section K hours share carried to {", ".join(map(str, filled))}')
        l64[g] = {y: r[y] * h[y] for y in WINDOW if y in r and y in h}
        s64[g] = {y: r[y] * k[y] for y in WINDOW if y in r and y in k}
        flags[g] = '; '.join(notes)
    diag = dict(rmed=rmed, R=R, ci=ci, ratio=ratio, hs=hs, ks=ks)
    return l64, s64, flags, diag


def peer_paths(y_cp, y_cl, inv, h_tot, g_cp, g_cl, v_cp, v_cl, t_cp, t_cl, l64, s64):
    """(published TFP, TFP net of 64) as {year: A} for one peer, or None if
    the country fails the data screen. The shares l64, s64 apply in the years
    they cover; elsewhere the net path is undefined."""
    run = contiguous(y_cp, y_cl, inv, h_tot, g_cp, g_cl, v_cp, v_cl, t_cp, t_cl)
    if (len(run) < MIN_HISTORY + 5 or run[-1] < MIN_END
            or run[0] > SCREEN_YEAR - MIN_HISTORY):
        return None
    Yn = np.array([y_cp[y] for y in run], float)
    Yr = np.array([y_cl[y] for y in run], float)
    Inv = np.array([inv[y] for y in run], float) / (Yn / Yr)
    L = np.array([h_tot[y] for y in run], float)
    K = pim(Inv, DELTA, Yr, len(run))
    A = tfp(Yr, K, L)
    comp = net_of_64(y_cl, g_cp, g_cl, v_cp, v_cl, t_cp, t_cl, run)
    if comp is None:
        return None
    Yc = np.array([comp[y] for y in run], float)
    Yc = Yc * (Yr[0] / Yc[0])
    l = np.array([l64.get(y, np.nan) for y in run], float)
    s = np.array([s64.get(y, np.nan) for y in run], float)
    Ac = tfp(Yc, K * (1 - s), L * (1 - l))
    return ({y: float(a) for y, a in zip(run, A) if np.isfinite(a)},
            {y: float(a) for y, a in zip(run, Ac) if np.isfinite(a)})


def uk_paths():
    """Britain on the paper's own objects: published TFP, and TFP net of
    division 64 from the exact chained complement, with the one allocator
    built from ONS measured hours and the ONS published capital stocks.
    Returns (A_uk, A_net64, diagnostics)."""
    ngdp = parse_ons_timeseries_csv(FILES['ybha'])
    rgdp = parse_ons_timeseries_csv(FILES['abmi'])
    ngfcf = parse_ons_timeseries_csv(FILES['npqs'])
    secs, cp, cv, dcp, dcv = parse_low_level_aggregates(FILES['lla'])
    nk = parse_net_capital_stock(FILES['stocks'])
    t10 = parse_section_hours_shares(FILES['oph'])
    t11, _groups = parse_division_hours(FILES['divoph'])
    hours_tot = parse_hours_total_component(FILES['oph_total'])
    ntao = parse_ons_timeseries_csv(FILES['ntao'])
    years = [y for y in sorted(cp) if 1997 <= y <= END]

    yrs = np.arange(PIM_START, END + 1)
    Yr = np.array([rgdp[y] for y in yrs], float)
    Yn = np.array([ngdp[y] for y in yrs], float)
    Inv = np.array([ngfcf[y] for y in yrs], float) / (Yn / Yr)
    L = np.array([hours_tot.get(y, np.nan) for y in yrs], float)
    K = pim(Inv, DELTA, Yr, len(yrs))
    A_uk = tfp(Yr, K, L)

    # the one allocator: within-K hours ratio x section K's shares
    ratio = {y: t11[y]['64'] / t10[y]['K'] for y in t11 if y in t10 and '64' in t11[y]}
    hs = {y: t10[y]['K'] for y in t10}
    ks = {y: nk['K'][y] / nk['TOTAL'][y] for y in nk['K'] if y in nk['TOTAL']}
    l64 = {y: ratio[y] * hs[y] for y in ratio if y in hs}
    s64 = {y: ratio[y] * ks[y] for y in ratio if y in ks}
    missing = [y for y in WINDOW if y not in l64 or y not in s64]
    if missing:
        raise ValueError(f'UK allocator shares missing for {missing}')

    keep = [s for s in secs if s != 'K']

    def cw(y):   # previous-year current-price weights
        v = {s: cp[y][s] for s in keep}
        for d in ('65', '66'):
            v['d' + d] = dcp[y][d]
        v['WEDGE'] = ngdp[y] - cp[y]['TOT']
        return v

    def vg(y):   # volume growth ratios y-1 -> y
        g = {s: cv[y][s] / cv[y - 1][s] for s in keep}
        for d in ('65', '66'):
            g['d' + d] = dcv[y][d] / dcv[y - 1][d]
        g['WEDGE'] = ntao[y] / ntao[y - 1]
        return g

    lvl = {years[0]: 1.0}
    for y in years[1:]:
        w, g = cw(y - 1), vg(y)
        lvl[y] = lvl[y - 1] * sum(w[s] * g[s] for s in w) / sum(w.values())
    scale = sum(cw(REF_YEAR).values()) / lvl[REF_YEAR]     # CVM = CP at REF_YEAR
    Yc = np.array([lvl.get(y, np.nan) * scale if y in lvl else np.nan
                   for y in yrs])
    l = np.array([l64.get(int(y), np.nan) for y in yrs], float)
    s = np.array([s64.get(int(y), np.nan) for y in yrs], float)
    A_net64 = tfp(Yc, K * (1 - s), L * (1 - l))
    diag = dict(ratio=ratio, hs=hs, ks=ks, l64=l64, s64=s64)
    return ({int(y): float(a) for y, a in zip(yrs, A_uk) if np.isfinite(a)},
            {int(y): float(a) for y, a in zip(yrs, A_net64) if np.isfinite(a)},
            diag)


# ------------------------------------------------------------------ main ---
def main():
    gdp = bulk_cube(FILES['gdp'],
                    {('CP_MNAC', None, 'B1GQ'), ('CLV20_MNAC', None, 'B1GQ'),
                     ('CP_MNAC', None, 'P51G'),
                     ('CP_MNAC', None, 'D21X31'), ('CLV20_MNAC', None, 'D21X31')})
    hrs = bulk_cube(FILES['a64_e'],
                    {('THS_HW', nace, 'EMP_DC') for nace in ('TOTAL', 'K', 'K64')})
    a64 = bulk_cube(FILES['a64'],
                    {(u, nace, 'B1G') for u in ('CP_MNAC', 'CLV20_MNAC')
                     for nace in ('TOTAL', 'K64')})
    tot = {k: v for k, v in a64.items() if k[2] == 'TOTAL'}
    k64 = {k: v for k, v in a64.items() if k[2] == 'K64'}
    nfa = read_nfa_extract(FILES['nfa'])

    l64, s64, flags, diag = allocators(hrs, nfa)

    pub, net = {}, {}
    for g in sorted(PEERS):
        p = peer_paths(pick(gdp, g, 'CP_MNAC', 'B1GQ'),
                       pick(gdp, g, 'CLV20_MNAC', 'B1GQ'),
                       pick(gdp, g, 'CP_MNAC', 'P51G'),
                       pick(hrs, g, 'THS_HW', 'EMP_DC', nace='TOTAL'),
                       pick(tot, g, 'CP_MNAC', 'B1G'),
                       pick(tot, g, 'CLV20_MNAC', 'B1G'),
                       pick(k64, g, 'CP_MNAC', 'B1G'),
                       pick(k64, g, 'CLV20_MNAC', 'B1G'),
                       pick(gdp, g, 'CP_MNAC', 'D21X31'),
                       pick(gdp, g, 'CLV20_MNAC', 'D21X31'), l64[g], s64[g])
        if p:
            pub[g], net[g] = p

    A_uk, A_net, ukd = uk_paths()

    # ---- the paths file: every economy on the window, BASE_YEAR = 0 -------
    # Stored as 100 * log(A_y / A_2009) to four decimals. The figure is drawn
    # FROM THIS FILE, so the picture and the file cannot disagree and anyone
    # can redraw the figure from the csv alone.
    xs = list(WINDOW)
    core = range(BASE_YEAR, MIN_END + 1)
    keep = [g for g in sorted(PEERS)
            if g in pub and all(y in pub[g] and y in net[g] for y in core)]
    dropped = {g: ('fails the data screen' if g not in pub else
                   'net path incomplete: ' + ', '.join(str(y) for y in core if y not in net[g]))
               for g in sorted(PEERS) if g not in keep}
    # peers whose record stops before END (Norway: division 64 output ends in
    # 2023) stay in the distribution for the years they cover and leave it after
    short = {g: max(y for y in xs if y in pub[g] and y in net[g]) for g in keep
             if not all(y in pub[g] and y in net[g] for y in xs)}
    n = len(keep)
    W0, W1 = BASE_YEAR, END
    paths_csv = os.path.join(paths.SER, 'figure2_europe_paths.csv')
    with open(paths_csv, 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['geo', 'country', 'year', 'cum_tfp_published', 'cum_tfp_net_of_64'])
        for g in keep:
            for y in [y for y in xs if y in pub[g] and y in net[g]]:
                w.writerow([g, NAMES.get(g, g), y,
                            f'{100 * math.log(pub[g][y] / pub[g][W0]):.4f}',
                            f'{100 * math.log(net[g][y] / net[g][W0]):.4f}'])
        for y in xs:
            w.writerow(['UK', 'United Kingdom', y,
                        f'{100 * math.log(A_uk[y] / A_uk[W0]):.4f}',
                        f'{100 * math.log(A_net[y] / A_net[W0]):.4f}'])

    cum_p, cum_n = {}, {}
    with open(paths_csv, newline='') as fh:
        for r in csv.DictReader(fh):
            cum_p.setdefault(r['geo'], {})[int(r['year'])] = float(r['cum_tfp_published'])
            cum_n.setdefault(r['geo'], {})[int(r['year'])] = float(r['cum_tfp_net_of_64'])
    assert all(cum_p[g][W0] == 0.0 and cum_n[g][W0] == 0.0 for g in cum_p), \
        f'{W0} is not zero in every path'

    P = np.array([[cum_p[g].get(y, np.nan) for y in xs] for g in keep])
    N = np.array([[cum_n[g].get(y, np.nan) for y in xs] for g in keep])
    full = [g for g in keep if g not in short]      # peers covering the whole window
    uk_p = np.array([cum_p['UK'][y] for y in xs])
    uk_n = np.array([cum_n['UK'][y] for y in xs])

    span = W1 - W0
    gp = {g: (cum_p[g][W1] - cum_p[g][W0]) / span for g in full}   # log % per year
    gn = {g: (cum_n[g][W1] - cum_n[g][W0]) / span for g in full}
    ukgp = (cum_p['UK'][W1] - cum_p['UK'][W0]) / span
    ukgn = (cum_n['UK'][W1] - cum_n['UK'][W0]) / span
    mp, mn = np.median(list(gp.values())), np.median(list(gn.values()))
    rp = sum(1 for v in gp.values() if v > ukgp) + 1
    rn = sum(1 for v in gn.values() if v > ukgn) + 1
    drag = {g: gn[g] - gp[g] for g in full}

    # ------------------------------------------------------------ report ---
    mean = lambda d: 100 * float(np.mean([d[y] for y in WINDOW if y in d]))
    print(f'Cumulative measured TFP, {W0} = 0, window {W0}-{W1}, '
          f'peers n = {n} ({", ".join(keep)})')
    for g, last in short.items():
        a = (cum_p[g][last] - cum_p[g][W0]) / (last - W0)
        b = (cum_n[g][last] - cum_n[g][W0]) / (last - W0)
        print(f'  {g} ends in {last}: in the distribution to {last}, not in the {W0}-{W1} '
              f'statistics (its {W0}-{last} growth {a:.3f}, net of 64 {b:.3f}, drag {b - a:+.3f})')
    for g, why in dropped.items():
        print(f'  DROPPED {g}: {why}')
    print('  Eurostat bulk download of 6 November 2026; ONS files as in Table 1 (Blue Book 2026)')
    print(f'  allocator: within-K hours ratio x section K share. Panel-median ratio '
          f'{100 * np.mean(list(diag["rmed"].values())):.1f}% ({W0}-{W1} mean); '
          f'R = {diag["R"]:.3f} over {len(diag["ci"])} countries')
    for g in keep:
        if flags[g]:
            print(f'    {g}: {flags[g]}')
    print(f'  UK: section K capital share {mean(ukd["ks"]):.2f}%, hours share '
          f'{mean(ukd["hs"]):.2f}%; l_64 {100 * ukd["l64"][W0]:.2f}% -> '
          f'{100 * ukd["l64"][W1]:.2f}%, s_64 {100 * ukd["s64"][W0]:.2f}% -> '
          f'{100 * ukd["s64"][W1]:.2f}%\n')
    print(f'  {"":<24}{"published":>12}{"net of 64":>12}{"move":>9}')
    print(f'  {"UNITED KINGDOM":<24}{ukgp:>12.3f}{ukgn:>12.3f}{ukgn - ukgp:>+9.3f}')
    print(f'  {"peer median":<24}{mp:>12.3f}{mn:>12.3f}{mn - mp:>+9.3f}')
    print(f'  {"  gap to median":<24}{ukgp - mp:>12.3f}{ukgn - mn:>12.3f}')
    print(f'  {"  rank":<24}{f"{rp} of {len(full) + 1}":>12}{f"{rn} of {len(full) + 1}":>12}')
    print(f'\n  median banking drag across peers {np.median(list(drag.values())):+.3f}; '
          f'{sum(1 for v in drag.values() if v > 0)} of {len(full)} positive (net of 64 above published); '
          f'Ireland {drag.get("IE", float("nan")):+.2f}')
    print(f'  cumulative gap at {W1}, net of 64 less published: UK '
          f'{uk_n[-1] - uk_p[-1]:+.2f}, peer median {np.nanmedian(N[:, -1] - P[:, -1]):+.2f} log points')

    stats_csv = os.path.join(paths.SER, 'figure2_europe_statistics.csv')
    with open(stats_csv, 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['geo', 'country', 'imputation',
                    'div64_share_of_hours_pct', 'div64_share_of_capital_pct',
                    f'tfp_growth_{W0}_{W1}', f'tfp_growth_net_of_64_{W0}_{W1}',
                    'banking_drag', 'rank_published', 'rank_net_of_64'])
        rows = [(g, NAMES.get(g, g), flags[g], mean(l64[g]), mean(s64[g]), gp[g], gn[g], drag[g])
                for g in full]
        rows.append(('UK', 'United Kingdom', '', mean(ukd['l64']), mean(ukd['s64']),
                     ukgp, ukgn, ukgn - ukgp))
        for g, nm, fl, ls, ss, a, b, d in rows:
            w.writerow([g, nm, fl, f'{ls:.3f}', f'{ss:.3f}', f'{a:.4f}', f'{b:.4f}', f'{d:.4f}',
                        sum(1 for r in rows if r[5] > a) + 1,
                        sum(1 for r in rows if r[6] > b) + 1])
        w.writerow(['PEER_MEDIAN', f'median of {len(full)} peers', '', '', '', f'{mp:.4f}', f'{mn:.4f}',
                    f'{np.median(list(drag.values())):.4f}', '', ''])
        w.writerow(['PEER_P25', '25th percentile of peers', '', '', '',
                    f'{np.percentile(list(gp.values()), 25):.4f}',
                    f'{np.percentile(list(gn.values()), 25):.4f}', '', '', ''])
        w.writerow(['PEER_P75', '75th percentile of peers', '', '', '',
                    f'{np.percentile(list(gp.values()), 75):.4f}',
                    f'{np.percentile(list(gn.values()), 75):.4f}', '', '', ''])
    print(f'\nwrote {paths_csv}')
    print(f'wrote {stats_csv}')
    figure(xs, P, N, uk_p, uk_n, n)


def figure(xs, P, N, uk_p, uk_n, n):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    W0, W1 = xs[0], xs[-1]
    # No figure-level title: the LaTeX caption carries it, and at
    # width=\textwidth every point of vertical space belongs to the panels.
    plt.rcParams.update({'font.size': 11.5})
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 5.5), sharey=True)
    # One vertical range for both panels, scaled to the drawn distribution
    # rather than to the extreme countries: Denmark, Greece, Ireland and
    # Luxembourg run off-scale; the caption says so.
    q = (25, 75) if n <= 10 else (10, 90)
    lo = min(np.nanpercentile(P, q[0], axis=0).min(),
             np.nanpercentile(N, q[0], axis=0).min(), uk_p.min(), uk_n.min())
    hi = max(np.nanpercentile(P, q[1], axis=0).max(),
             np.nanpercentile(N, q[1], axis=0).max(), uk_p.max(), uk_n.max())
    n_last = int(np.sum(np.isfinite(P[:, -1])))
    nlab = f'n={n}' if n_last == n else f'n={n}; {n_last} in {W1}'
    pad = (0.30 if n <= 10 else 0.09) * (hi - lo)

    panels = [
        (axes[0], P, uk_p, UKC, 'As published'),
        # the UK line has the same colour in both panels
        (axes[1], N, uk_n, UKC, 'Division 64 (banking) removed from every country'),
    ]
    for ax, M, uk, c, title in panels:
        if n <= 10:
            # With fewer than about ten countries a 10th-90th percentile
            # ribbon is drawing individual countries and calling them a
            # distribution. Show the paths instead and say n out loud.
            for j, row in enumerate(M):
                ax.plot(xs, row, color=BAND, lw=0.9, alpha=0.65, zorder=0,
                        label=f'Peer countries (n={n})' if j == 0 else None)
        else:
            ax.fill_between(xs, np.nanpercentile(M, 10, axis=0),
                            np.nanpercentile(M, 90, axis=0), color=BAND,
                            alpha=0.18, lw=0, zorder=0,
                            label=f'Peer group, 10th–90th percentile ({nlab})')
        ax.fill_between(xs, np.nanpercentile(M, 25, axis=0),
                        np.nanpercentile(M, 75, axis=0), color=BAND, alpha=0.36,
                        lw=0, label='Interquartile range')
        ax.plot(xs, np.nanmedian(M, axis=0), color=INK, lw=2.0, ls=(0, (5, 2)),
                label='Peer-group median')
        ax.plot(xs, uk, color=c, lw=2.8)
        ax.annotate('United Kingdom', (xs[-1], uk[-1]), color=c, fontsize=11,
                    fontweight='bold', xytext=(5, 0),
                    textcoords='offset points', va='center')
        ax.axhline(0, color='gray', lw=0.8)
        ax.set_xlim(W0, W1 + 4.2)
        ax.set_ylim(lo - pad, hi + pad)
        ax.set_xticks(list(range(W0, W1 + 1, 3)))
        ax.set_title(title, fontsize=13)
        ax.grid(alpha=0.22)
        ax.legend(frameon=False, fontsize=10, loc='upper left')
    axes[0].set_ylabel(f'Cumulative TFP, log points, {W0} $=$ 0')
    plt.tight_layout()
    p = os.path.join(paths.FIG, 'figure2_colour.png')
    plt.savefig(p, dpi=200)
    figstyle.to_grey(p, os.path.join(paths.FIG, 'figure2.png'))
    print('wrote output/figures/figure2.png and figure2_colour.png')


if __name__ == '__main__':
    extract_fixed_assets()
    main()
