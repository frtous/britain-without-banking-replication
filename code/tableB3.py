#!/usr/bin/env python3
"""
Table B.3 (online appendix): Net Effect of Each Division on TFP Growth -- the net
effect of each SIC division on measured UK TFP growth.

Table 1 removes each SECTION of the industrial classification. This script
applies the identical construction to every DIVISION (or the smallest group of
divisions) for which ONS publishes hours worked, and prints the largest drags
and the largest positive contributions after 2009.

    python code/tableB3.py

Reads the same ONS files as Table 1 and writes output/tables/tableB3.tex (the
table as printed) and output/tables/tableB3.csv (every division, not only those
printed).

The statistic, for row d over the window (a,b), is

    e_d(a,b) = g(A; a,b) - g(A^-d; a,b),        log % per year

NEGATIVE = the division held measured growth down (a drag). Everything below
is as in Table 1 (lib/removal.py), to which the division 64 row here is identical:

  AGGREGATE  A = Y / (K^(1/3) L^(2/3)); Y = ABMI, L = whole-economy hours
             (component approach, as in Table 1), K = PIM from
             1948 on real GFCF (NPQS deflated by YBHA/ABMI), delta 0.05,
             Kehoe-Prescott initial condition.

  ROWS       one per column of the ONS division-level hours release
             (Table_11, 18 August 2026). Most columns are one division
             ('64'); some are a published range ('05 to 08', '97 and 98'),
             removed as a block because hours are not published below it.

  OUTPUT     Y^-d is chained directly: an annually chain-linked Laspeyres
             index with previous-year current-price weights over the surviving
             components -- the nineteen sections other than the parent, the
             parent section's other published divisions (its finest
             non-overlapping columns in the low-level aggregates), and the
             taxes-less-subsidies wedge -- anchored at the CVM reference year.

  CAPITAL    K^-d = K x (1 - (NK_s / NK_TOTAL) x w_d): the parent section's
             share of the ONS published net capital stock (table 2.2.2,
             section row over TOTAL row), allocated within the section by
             w_d = the division's share of the section's hours (Table_11).

  HOURS      L^-d = L x (1 - h_d), h_d the division's measured share of total
             hours (Table_11). Nothing is extrapolated or imputed.

Python 3.9+, numpy and openpyxl.
"""
import csv
import os
import re
import sys

import numpy as np
import openpyxl

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import paths
import removal as T1   # total hours L, as in Table 1

THETA = 1.0 / 3.0        # capital share
DELTA = 0.05             # aggregate depreciation
PIM_START = 1948         # first year of the aggregate PIM
KY_WINDOW = 10           # Kehoe-Prescott initial condition window
REF_YEAR = 2024          # CVM reference year in the low-level aggregates (BB2026)
END = 2024
WINDOWS = [(1997, 2008), (2009, 2024)]
TOP_N = 10               # rows printed at each end of the 2009-2024 ranking
DAGGER = set('LOPQ')     # parents whose output is non-market or imputed rent

# Short labels for the printed rows (ONS names are long). Any row without one
# falls back to the ONS name from Table_11.
SHORT = {
    '62': 'Computer programming and consultancy',
    '47': 'Retail trade',
    '82': 'Office and business support',
    '37 to 39': 'Sewerage, waste and remediation',
    '64': 'Financial services except insurance (banking)',
    '35': 'Electricity, gas, steam and air conditioning',
    '05 to 08': 'Mining and quarrying',
    '85': 'Education',
    '86': 'Human health activities',
    '84': 'Public administration and defence',
    '52': 'Warehousing and transport support',
    '56': 'Food and beverage services',
    '69': 'Legal and accounting',
    '87': 'Residential care',
    '25': 'Fabricated metal products',
    '65': 'Insurance and pension funding',
    '49': 'Land transport and pipelines',
    '41': 'Construction of buildings',
    '01': 'Crop and animal production',
    '72': 'Scientific research and development',
    '43': 'Specialised construction',
    '51': 'Air transport',
    '68': 'Real estate activities',
    '61': 'Telecommunications',
    '10': 'Food products',
    '37 to 39': 'Sewerage and waste management',
}

def _num(v):
    """Cell to float; blanks, whitespace and ONS suppression markers -> NaN."""
    try:
        return float(v)
    except (TypeError, ValueError):
        return np.nan


SEC_RE = re.compile(r'^([A-U])\s+(?!-)')
DIV_RE = re.compile(r'^(\d{2}(?:\.\d+)?(?:-\d+(?:\.\d+)?)?)\s+(.*)$')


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


def parse_low_level_aggregates(path):
    """GDP(O) low-level aggregates, sheets '1' (current prices) and '2a'
    (chained volumes). Returns
        secs            sorted section letters
        cp, cv          {year: {section: value, 'TOT': total GVA}}
        cols            {column_key: (parent_section, two_digit_code, name)}
                        for the finest non-overlapping division columns
        fcp, fcv        {year: {column_key: value}} for those columns
    A division column belongs to the nearest section column to its left. Where
    a bare two-digit column exists it is used; otherwise the sub-columns with
    that prefix are (e.g. 11.01-6 and 11.07 for division 11)."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    sec_out, fine_out, layout = {}, {}, {}
    for sh in ('1', '2a'):
        rows = list(wb[sh].iter_rows(values_only=True))
        hdr = next(r for r in rows if r[1] and 'total gva' in str(r[1]).lower())
        labels = [str(c).replace('\n', ' ').strip() if c else '' for c in hdr]
        # BB2026 publishes divisions 05 and 06 as one column, 'B05_06'; keep it as one
        # column under code 05 (both sit in the hours group '05 to 08')
        labels = [re.sub(r'^B05_06\s+', '05 ', lab) for lab in labels]
        scol, sec_at = {}, {}
        for j, lab in enumerate(labels):
            m = SEC_RE.match(lab)
            if m:
                scol[m.group(1)] = j
                sec_at[j] = m.group(1)
        sec_cols = sorted(sec_at)
        # all division-like columns with their parent
        allcols = {}
        for j, lab in enumerate(labels):
            m = DIV_RE.match(lab)
            if not m:
                continue
            prior = [c for c in sec_cols if c < j]
            if not prior:
                continue
            allcols[m.group(1)] = (j, sec_at[prior[-1]], m.group(2).strip())
        # finest non-overlapping: bare two-digit column if present, else subs
        bytwo = {}
        for d, (j, s, nm) in allcols.items():
            bytwo.setdefault(d.split('.')[0], []).append(d)
        chosen = {}
        for two, ds in bytwo.items():
            keep = [two] if two in ds else [d for d in ds if d != two]
            for d in keep:
                j, s, nm = allcols[d]
                chosen[d] = (j, s, two, nm)
        sdata, fdata = {}, {}
        for r in rows:
            if r[0] and re.fullmatch(r'\d{4}', str(r[0]).strip()) and r[1] is not None:
                y = int(str(r[0]).strip())
                sdata[y] = {'TOT': float(r[1])}
                for s, j in scol.items():
                    sdata[y][s] = _num(r[j])
                fdata[y] = {}
                for d, (j, s, two, nm) in chosen.items():
                    fdata[y][d] = _num(r[j])
        sec_out[sh], fine_out[sh] = sdata, fdata
        layout[sh] = {d: (s, two, nm) for d, (j, s, two, nm) in chosen.items()}
    wb.close()
    assert layout['1'] == layout['2a'], 'CP and CVM division layouts differ'
    secs = sorted({s for s, _, _ in layout['1'].values()} | set(k for k in sec_out['1'][REF_YEAR] if k != 'TOT'))
    return secs, sec_out['1'], sec_out['2a'], layout['1'], fine_out['1'], fine_out['2a']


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
    """Output per hour worked, Table_10: annual hours by section, as a share
    of the whole-economy total, per cent. S and T come as one column 'S and T'."""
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


def _expand(code):
    """'05 to 08' -> ['05',...,'08'];  '11 and 12' -> ['11','12'];  '64' -> ['64']."""
    code = re.sub(r'\s*\([^)]*\)', '', str(code)).strip()
    m = re.fullmatch(r'(\d{2})\s+to\s+(\d{2})', code)
    if m:
        return [f'{i:02d}' for i in range(int(m.group(1)), int(m.group(2)) + 1)]
    m = re.fullmatch(r'(\d{2})\s+and\s+(\d{2})', code)
    if m:
        return [m.group(1), m.group(2)]
    if re.fullmatch(r'\d{2}', code):
        return [code]
    return []


def parse_division_hours(path):
    """Output per hour worked by division, Table_11: annual hours worked.
    Returns shares {year: {group_key: share of total hours, fraction}},
    groups {group_key: [two-digit codes]}, names {group_key: ONS name}."""
    rows = list(openpyxl.load_workbook(path, read_only=True, data_only=True)['Table_11']
                .iter_rows(values_only=True))
    div_row = next(r for r in rows[:9]
                   if r[0] and str(r[0]).strip().lower().endswith('division'))
    name_row = next(r for r in rows[:9]
                    if r[0] and str(r[0]).strip().lower() == 'year')
    groups, names, cols, total_col = {}, {}, {}, None
    for j, c in enumerate(div_row):
        if c is None or j == 0:
            continue
        nm = str(name_row[j]).strip() if j < len(name_row) and name_row[j] else ''
        if 'whole economy' in nm.lower():
            total_col = j
            continue
        key = re.sub(r'\s*\([^)]*\)', '', str(c)).strip()
        ds = _expand(key)
        if ds:
            groups[key], names[key], cols[key] = ds, nm, j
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
        out[y] = {k: float(r[j]) / tot for k, j in cols.items()}
    return out, groups, names


# ------------------------------------------------------------- mechanics ---
def pim(inv, delta, yref, n):
    """Permanent inventory method with the Kehoe-Prescott initial condition."""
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


def main():
    secs, cp, cv, cols, fcp, fcv = parse_low_level_aggregates(
        paths.LLA)
    nk = parse_net_capital_stock(paths.STOCKS)
    sh = parse_section_hours_shares(paths.OPH_AUG)
    dh, groups, gnames = parse_division_hours(paths.DIVOPH)
    hours_tot = T1.parse_hours_total_component(paths.OPH_NOV)
    ntao = parse_ons_timeseries_csv(paths.NTAO)
    ngdp = parse_ons_timeseries_csv(paths.YBHA)
    rgdp = parse_ons_timeseries_csv(paths.ABMI)
    ngfcf = parse_ons_timeseries_csv(paths.NPQS)

    years = [y for y in sorted(cp) if 1997 <= y <= END]
    yrs = np.arange(PIM_START, END + 1)
    n = len(yrs)
    idx = {y: i for i, y in enumerate(yrs)}

    Yr = np.array([rgdp[y] for y in yrs], float)
    P = np.array([ngdp[y] for y in yrs], float) / Yr
    Inv = np.array([ngfcf[y] for y in yrs], float) / P
    L = np.array([hours_tot.get(y, np.nan) for y in yrs], float)
    K = pim(Inv, DELTA, Yr, n)
    A = tfp(Yr, K, L)
    gA = {w: growth(A, *w, idx) for w in WINDOWS}

    # ---- checks on the division layout -----------------------------------
    print('Division layout checks (current prices, %d):' % REF_YEAR)
    for s in secs:
        ds = [d for d, (ps, two, nm) in cols.items() if ps == s]
        tot = float(np.nansum([fcp[REF_YEAR][d] for d in ds]))
        gap = 100.0 * (tot / cp[REF_YEAR][s] - 1.0)
        flag = '' if abs(gap) < 0.5 else '   <-- divisions do not sum to the section'
        print(f'  {s}: {len(ds):2d} columns, sum/section = {1 + gap / 100:.4f}{flag}')

    # map each hours group to its low-level-aggregate columns and parent
    rows_def = {}
    unmatched = []
    for key, codes in groups.items():
        members = [d for d, (ps, two, nm) in cols.items() if two in codes]
        parents = {cols[d][0] for d in members}
        if not members:
            unmatched.append(key)
            continue
        assert len(parents) == 1, f'group {key} spans sections {parents}'
        rows_def[key] = (parents.pop(), members)
    if unmatched:
        print('  hours columns with no low-level-aggregate column (skipped):', unmatched)
    never_removed = sorted(two for d, (ps, two, nm) in cols.items()
                           if not any(two in codes for codes in groups.values()))
    if never_removed:
        print('  divisions with output but no published hours (never removed):', never_removed)

    # hours consistency: Table_11 groups of a section vs Table_10's section share
    def sec_hours_from_divisions(s, y):
        return 100.0 * sum(dh[y][k] for k, (ps, m) in rows_def.items() if ps == s)
    worst = 0.0
    for y in years:
        for s in secs:
            t10 = sh[y].get(s)
            if t10 is None:            # S and T are one column in Table_10
                continue
            worst = max(worst, abs(sec_hours_from_divisions(s, y) - t10))
        worst = max(worst, abs(sec_hours_from_divisions('S', y) + sec_hours_from_divisions('T', y)
                               - sh[y]['S and T']))
    print(f'  Table_11 groups vs Table_10 section shares: largest gap {worst:.4f} pp')
    if worst > 1e-3:
        raise ValueError('Table_11 division hours do not reproduce Table_10 section shares')

    zeros = sorted({d for y in years for d in cols
                    if not (np.isfinite(fcv[y][d]) and fcv[y][d] > 0 and np.isfinite(fcp[y][d]))})
    if zeros:
        print('  columns with a zero or missing value in some year (dropped from the complement '
              'in that year only):', zeros)

    def clamp(d, y):
        return d[min(max(y, min(d)), max(d))]

    def chained_complement(parent, removed):
        """Annually chain-linked Laspeyres volume of the economy without the
        removed columns of section `parent`."""
        keep_secs = [s for s in secs if s != parent]
        keep_divs = [d for d, (ps, two, nm) in cols.items() if ps == parent and d not in removed]

        def wts(y):
            v = {('S', s): cp[y][s] for s in keep_secs}
            v.update({('D', d): fcp[y][d] for d in keep_divs})
            v[('W', '')] = ngdp[y] - cp[y]['TOT']
            return v

        lvl = {years[0]: 1.0}
        for y in years[1:]:
            w = wts(y - 1)
            g = {('S', s): cv[y][s] / cv[y - 1][s] for s in keep_secs}
            g.update({('D', d): (fcv[y][d] / fcv[y - 1][d]) if fcv[y - 1][d] else np.nan
                      for d in keep_divs})
            g[('W', '')] = ntao[y] / ntao[y - 1]
            num = sum(w[k] * g[k] for k in w if np.isfinite(g[k]) and np.isfinite(w[k]))
            den = sum(w[k] for k in w if np.isfinite(g[k]) and np.isfinite(w[k]))
            lvl[y] = lvl[y - 1] * num / den
        scale = sum(v for v in wts(REF_YEAR).values() if np.isfinite(v)) / lvl[REF_YEAR]
        return np.array([lvl[y] * scale if y in lvl else np.nan for y in yrs])

    def section_capital_share(s):
        return np.nan_to_num(np.array([nk[s].get(y, np.nan) / nk['TOTAL'][y]
                                       if y in nk['TOTAL'] else np.nan for y in yrs]))

    def effect(Yc, Kc, Lc):
        Ac = tfp(Yc, Kc, Lc)
        return [gA[w] - growth(Ac, *w, idx) for w in WINDOWS]

    res, info = {}, {}
    for key, (parent, members) in rows_def.items():
        h = np.array([clamp(dh, y)[key] for y in yrs])
        w_in = np.array([clamp(dh, y)[key] / sum(clamp(dh, y)[k] for k, (ps, m) in rows_def.items() if ps == parent)
                         for y in yrs])
        Yc = chained_complement(parent, set(members))
        Kc = K * (1.0 - section_capital_share(parent) * w_in)
        Lc = L - h * L
        res[key] = effect(Yc, Kc, Lc)
        info[key] = (parent, 100.0 * h[idx[2024]], 100.0 * section_capital_share(parent)[idx[2024]] * w_in[idx[2024]])

    # ------------------------------------------------------------- report ---
    order = sorted(res, key=lambda k: res[k][1])
    drags = order[:TOP_N]
    tops = order[-TOP_N:]
    shown = set(drags) | set(tops)
    omitted = [k for k in order if k not in shown]
    lo, hi = omitted[0], omitted[-1]

    def label(key):
        base = SHORT.get(key, gnames[key])
        dag = '$^\\dagger$' if info[key][0] in DAGGER else ''
        return f'{key} \\enspace {base}{dag}'

    print(f'\nNet effect on measured TFP growth, log %/yr (negative = a drag); {len(res)} rows')
    print(f'  {"":<58}{"1997-2008":>11}{"2009-2024":>11}{"change":>9}')
    for k in drags + ['...'] + tops:
        if k == '...':
            print('  ...')
            continue
        a, b = res[k]
        print(f'  {k + "  " + gnames[k][:52]:<58}{a:>+11.2f}{b:>+11.2f}{round(b, 2) - round(a, 2):>+9.2f}')
    print(f'\n  {len(omitted)} rows not shown: {res[lo][1]:+.2f} ({gnames[lo]}) to {res[hi][1]:+.2f} ({gnames[hi]}) after 2009')
    print(f'  aggregate TFP growth: {gA[WINDOWS[0]]:+.2f} then {gA[WINDOWS[1]]:+.2f}')
    print(f'  division 64 row: {res["64"][0]:+.4f}  {res["64"][1]:+.4f}  (must equal Table 1)')

    with open(os.path.join(paths.TAB, 'tableB3.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['row', 'name', 'section', 'hours_share_2024_pct', 'capital_share_2024_pct',
                    'e_1997_2008', 'e_2009_2024'])
        for k in order:
            w.writerow([k, gnames[k], info[k][0], f'{info[k][1]:.3f}', f'{info[k][2]:.3f}',
                        f'{res[k][0]:.4f}', f'{res[k][1]:.4f}'])
        w.writerow(['AGGREGATE_TFP_GROWTH', 'level, not a net effect', '', '', '',
                    f'{gA[WINDOWS[0]]:.4f}', f'{gA[WINDOWS[1]]:.4f}'])

    def cell(k, i):
        return f'${res[k][i]:+.2f}$'

    def chg(k):
        x = round(round(res[k][1], 2) - round(res[k][0], 2), 2)
        return '$0.00$' if x == 0 else f'${x:+.2f}$'

    words = {5: 'five', 8: 'eight', 10: 'ten', 12: 'twelve', 15: 'fifteen', 20: 'twenty'}
    n_word = words.get(TOP_N, str(TOP_N))

    tex = ['\\begin{table}[H]',
           '\\protect\\caption{Net Effect of Each Division on TFP Growth (pp per Year)\\label{tab:divisions}}',
           '\\begin{centering}', '\\small', '\\begin{tabular}{lccc}', '\\toprule',
           ' & 1997--2008 & 2009--2024 & Change \\\\', '\\midrule']
    for k in drags:
        tex.append(f'{label(k):<62} & {cell(k, 0)} & {cell(k, 1)} & {chg(k)} \\\\')
    tex.append('\\addlinespace')
    for k in tops:
        tex.append(f'{label(k):<62} & {cell(k, 0)} & {cell(k, 1)} & {chg(k)} \\\\')
    tex += ['\\bottomrule', '\\end{tabular}', '\\par\\end{centering}', '\\vspace{4pt}',
            '\\begin{minipage}{\\textwidth}\\footnotesize\\setstretch{1}',
            f'The {n_word} largest drags and the {n_word} largest positive net effects over 2009--2024 among the '
            f'{len(res)} divisions. Each row removes one division, or the smallest group of divisions for which the '
            'ONS publishes hours worked, as Table~\\ref{tab:1} removes a section. Its capital is its section\'s '
            'capital stock allocated by hours, as for division 64. '
            f'The {len(omitted)} divisions not shown range from ${res[lo][1]:+.2f}$ to ${res[hi][1]:+.2f}$ after '
            f'2009; auxiliary financial services (division 66) is ${res["66"][1]:+.2f}$. '
            'Daggers denote non-market output or imputed rents.',
            '\\end{minipage}', '\\end{table}']
    with open(os.path.join(paths.TAB, 'tableB3.tex'), 'w') as fh:
        fh.write('\n'.join(tex) + '\n')
    print('\nwrote output/tables/tableB3.tex and tableB3.csv')


if __name__ == '__main__':
    main()
