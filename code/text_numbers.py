#!/usr/bin/env python3
"""Every number quoted in the text of the paper and of its online appendix (outside
the tables and figures, whose notes are written by the exhibit scripts), recomputed.

    python code/text_numbers.py       (after all the table and figure scripts)

Each row of output/text_numbers.csv gives where the number is in the paper, the
sentence it appears in, the number as printed and the value computed here (four
decimals; for a statement such as "about a quarter", the value behind it). Reads the
series the exhibit scripts write to output/ and reruns lib/ where a number needs
more. Also writes output/series/repricing_alternatives.csv (the footnote of
Section 5.2)."""
import csv
import math
import os
import re
import statistics

import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import activity_counts as ac
import alternatives as t2
import balances_by_counterparty as bal
import calibration as calibrate_theta_delta
import customer_weighted as cw
import paths
import rechain as rc
import removal as T1
import repricing
import sut_banking_vs_rest as sbr
import sut_tables as sut

ENTRIES = []          # (where, statement, printed, computed, rule, agrees, note)


def _norm(s):
    return re.sub(r'\s+', ' ', s).strip()


def add(where, statement, *checks, note=''):
    for printed, computed, rule, ok in checks:
        ENTRIES.append((where, _norm(statement), printed, computed, rule, bool(ok), note))


def r(printed, value, d=None):
    """printed figure against a computed value, at the printed number of decimals"""
    p = str(printed)
    if d is None:
        d = len(p.split('.')[1]) if '.' in p else 0
    ok = round(float(value), d) == round(float(p), d)
    return p, f'{float(value):.4f}', f'rounds to {d} decimal{"s" if d != 1 else ""}', ok


def approx(text, value, lo, hi):
    return text, f'{float(value):.4f}', f'between {lo:g} and {hi:g}', lo <= value <= hi


def lt(text, value, bound):
    return text, f'{float(value):.4f}', f'less than {bound:g}', value < bound


def gt(text, value, bound):
    return text, f'{float(value):.4f}', f'more than {bound:g}', value > bound


def true(text, cond, shown=''):
    return text, str(shown), 'holds', bool(cond)


def build():
    E, idx = rc.E, rc.E.idx
    W0, W1 = T1.WINDOWS
    lg = lambda a, b: 100 * math.log(b / a)

    # ------------------------------------------------------------ the United Kingdom, Table 1 machinery
    res, gA = T1.compute()
    g0, g1 = gA[W0], gA[W1]
    e64, eK = res['64'], res['K']
    net0, net1 = g0 - e64[0], g1 - e64[1]
    others = {s: v for s, v in res.items() if s not in ('K', '64')}
    nxt = min(others, key=lambda s: others[s][1])                       # largest drag after finance
    trend_gap = 100 * (math.exp((g1 - g0) * 15 / 100) - 1)              # 2024 level against the 1997-2008 trend from 2009
    T1.HOURS_TOTAL = 'lfs'
    try:
        _, gA_lfs = T1.compute()                                        # total hours on the previous (August 2026) measure
    finally:
        T1.HOURS_TOTAL = 'component'
    va64 = {y: E.dcv[y]['64'] for y in (2009, 2024)}
    share64 = {y: 100 * E.dcp[y]['64'] / E.ngdp[y] for y in (2009, 2024)}
    rK = [E.clamp(E.dh, y)['64'] / sum(E.clamp(E.dh, y)[d] for d in ('64', '65', '66')) for y in range(2009, 2025)]
    sK = E.section_capital_share('K')
    cap64 = {y: 100 * sK[idx[y]] * rc.wK[idx[y]] for y in (2009, 2024)}
    hrs64 = {y: 100 * rc.h64[idx[y]] for y in (2009, 2024)}
    # the division 64 row under other allocations of section K's capital
    Yc = E.chained_complement('K', split_K=True)

    def e64_with(Kc):
        Ac = T1.tfp(Yc, Kc, E.L - rc.h64 * E.L)
        return [gA[w] - T1.growth(Ac, *w, idx) for w in T1.WINDOWS]
    clampy = lambda y: min(max(y, 1997), 2024)
    va_alloc = np.array([E.dcp[clampy(y)]['64'] / sum(E.dcp[clampy(y)][d] for d in ('64', '65', '66')) for y in E.yrs])
    d_va = max(abs(a - b) for a, b in zip(e64_with(E.K * (1 - sK * va_alloc)), e64))
    d_nocap = max(abs(a - b) for a, b in zip(e64_with(E.K), e64))
    cal = calibrate_theta_delta.calibrate()
    rd = lambda f, key='row': {x[key]: x for x in csv.DictReader(open(f))}
    dom = rd(os.path.join(paths.TAB, 'tableB2.csv'))
    div = rd(os.path.join(paths.TAB, 'tableB3.csv'))
    ch = list(csv.DictReader(open(os.path.join(paths.SER, 'figure3_channels.csv'))))[-1]

    # ------------------------------------------------------------ United States and Europe
    us = rd(os.path.join(paths.SER, 'uk_us_tfp_growth.csv'))
    usp0, usp1 = float(us['us_published']['g_1997_2008']), float(us['us_published']['g_2009_2024'])
    usn1 = float(us['us_net_521_22']['g_2009_2024'])
    ukp0, ukp1 = float(us['uk_published']['g_1997_2008']), float(us['uk_published']['g_2009_2024'])
    ukn1 = float(us['uk_net_64']['g_2009_2024'])
    gap, gap_net = usp1 - ukp1, usn1 - ukn1
    eu = rd(os.path.join(paths.SER, 'figure2_europe_statistics.csv'), 'geo')
    peers = [k for k in eu if len(k) == 2 and k != 'UK']
    npaths = {x['geo'] for x in csv.DictReader(open(os.path.join(paths.SER, 'figure2_europe_paths.csv')))} - {'UK'}
    larger = sorted(k for k in peers if float(eu[k]['banking_drag']) > float(eu['UK']['banking_drag']))
    imputed = {x['geo']: x['imputation'] for x in csv.DictReader(open(os.path.join(paths.SER, 'figure2_europe_statistics.csv'))) if len(x['geo']) == 2 and x['imputation']}
    # Norway leaves the 2009-2024 statistics (its record ends in 2023) but is one of the seventeen peers and has imputed values
    n_imputed = len(set(imputed) | ({'NO'} if 'NO' in npaths else set()))
    R_ch = float(re.search(r'R = ([0-9.]+)', eu['CH']['imputation']).group(1))

    # ------------------------------------------------------------ supply and use tables
    T2 = sut.T2
    GOc, ICc = T2[('CP', 'P1', 'K64')], T2[('CP', 'P2', 'K64')]
    m_avg = statistics.mean(ICc[y] / GOc[y] for y in range(2009, 2025))
    go_nom = lg(GOc[2009], GOc[2024]); defl = sut.gdpdef(2009, 2024)
    ics = sorted((p[1] for p in sbr.pts), reverse=True)
    ic_bank = next(p[1] for p in sbr.pts if p[0] == 'K64')
    fisim = sut.bb('D8NH')                                               # total FISIM output, current prices
    fs = {y: 100 * fisim[y] / GOc[y] for y in (2009, 2024)}

    def use_of_banking(y):                                               # purchases of the banking product by industry
        rr = list(cw.wbU[f'Table 2 - Int Con {y}'].iter_rows(values_only=True)); hd = [str(x).strip() if x is not None else '' for x in rr[3]]
        row = next(x for x in rr if x[0] and str(x[0]).strip() == 'CPA_K64')
        return {hd[j]: float(row[j] or 0) for j in range(2, len(hd)) if hd[j]}
    use = {y: use_of_banking(y) for y in range(2009, 2025)}
    other_purch = statistics.mean(100 * (sum(use[y].values()) - use[y]['K64'] - use[y]['L68A']) / sut.Yn[y] for y in use)

    # ------------------------------------------------------------ alternative measures
    ROWS = t2.ROWS; g = [x[4] for x in ROWS]; lev = [100 * (x[5][-1] - 1) for x in ROWS]
    row = {(x[0], x[1]): x for x in ROWS}
    alt_no_db = [x for x in ROWS[1:] if x[0] != t2.DB]                   # every alternative but deflated balances
    cws = [x for x in ROWS if x[0] in (t2.CWS, t2.CWF)]
    newlend = [row[(t2.CWS, 'Non-residents: non-banks only')][4] - row[(t2.CWF, 'Non-residents: non-banks only')][4],
               row[(t2.CWS, "plus banks' own foreign offices")][4] - row[(t2.CWF, 'Non-residents: all')][4]]
    Qs = {**cw.Q, 'Non-resident non-banks': cw.NRDEF['non-banks only']}
    d_avgw = abs(rc.under_index(cw.index(Qs, cw.wavg))[0] - row[(t2.CWS, 'Non-residents: non-banks only')][4])
    w09 = {k: 100 * cw.w09[k] / sum(cw.w09[x] for x in cw.G) for k in cw.G}
    counted = ('mortgages', 'credit cards', 'sight deposits, non-interest', 'sight deposits, interest-bearing')
    cshare = 0.0                                                         # weight of the cells measured by a count
    for grp in ('Households', 'Non-financial firms'):
        cs = [c for c in ac.CELLS if c[0] == grp]; tot = sum(c[2][2009] for c in cs)
        cshare += sum(100 * ac.w09[grp] / ac.WS * c[2][2009] / tot for c in cs
                      if c[1] in counted or (grp == 'Households' and c[1] == 'time deposits'))
    R_, RT = bal.R, bal.RT
    wf = {y: R_['Financial firms'][y] + R_['Non-residents'][y] for y in bal.Y}
    nom = {y: sum(bal.N[(k, s)][y] for k in bal.G for s in ('credit', 'deposits')) for y in bal.Y}
    real, lp = cw.real, cw.lp
    paths_alt = [x[5] for x in ROWS[1:]]
    lower = [min(ROWS[1:], key=lambda x: x[5][i])[0] for i in range(16)]  # family at the lower edge of the band, by year

    # ============================================================ the statements
    S = 'Abstract'
    add(S, 'has grown at less than half its pre-crisis rate', lt('less than half', g1 / g0, 0.5))
    add(S, 'removing banking raises post-crisis TFP growth from $0.65$ to $0.86$ percent per year', r('0.65', g1), r('0.86', net1))
    add(S, 'narrowing the measured gap with US TFP growth by more than half', gt('more than half', 1 - gap_net / gap, 0.5))

    S = 'Introduction'
    ma = {int(x['year']): float(x['ma15_pct']) for x in csv.DictReader(open(os.path.join(paths.SER, 'figureB1_long_run_tfp.csv'))) if x['ma15_pct']}
    post = [ma[y] for y in ma if y >= 2009]
    add(S, 'Since the crisis, the average has stayed close to zero', approx('close to zero', max(post), -0.5, 0.5), approx('close to zero', min(post), -0.5, 0.5),
        note='largest and smallest value of the fifteen-year moving average for 2009-2024, percent per year')
    add(S, 'grew by 1.43 percent per year; since 2009, it has grown by 0.65 percent per year, so that by 2024 productivity was 11 percent below',
        r('1.43', g0), r('0.65', g1), r('11', -trend_gap), note='trend: 1997-2008 growth continued from 2009')
    add(S, 'lowering productivity growth by twice as much as the next sector', approx('twice', eK[1] / others[nxt][1], 1.8, 2.2),
        note=f'finance {eK[1]:+.3f}, next section ({nxt}) {others[nxt][1]:+.3f}')
    add(S, 'Removing banking alone raises post-crisis TFP growth from 0.65 to 0.86 percent per year; by 2024, productivity would have grown 3 percentage points more',
        r('0.65', g1), r('0.86', net1), r('3', -float(ch['drag'])),
        note=f'cumulative effect in log points; cumulative growth is {lev[0]:.1f} percent against {100 * (rc.path_without[-1] - 1):.1f} without banking')
    chg = {s: v[1] - v[0] for s, v in res.items() if s != '64'}
    add(S, 'Manufacturing is the sector that contributes the most to the post-crisis decline in productivity growth: its net effect falls from 0.67 to 0.03 percentage points per year',
        true('largest fall of any section', min(chg, key=chg.get) == 'C', f"C {chg['C']:+.3f}, K {chg['K']:+.3f}"), r('0.67', res['C'][0]), r('0.03', res['C'][1]))
    add(S, 'barely changes its productivity growth (0.05 percentage points per year)', r('0.05', usn1 - usp1))
    add(S, '(seventeen countries: the other members of the EU-15 plus Iceland, Norway and Switzerland)', r('17', len(npaths)))
    add(S, "banking's real value added has fallen by 43 percent; its share of UK GDP has also fallen, from 5.2 to 3.5 percent",
        r('43', 100 * (1 - va64[2024] / va64[2009])), r('5.2', share64[2009]), r('3.5', share64[2024]))
    add(S, 'rose by around 20 log points, in line with the rest of the economy', r('20', sbr.icB[-1]),
        note=f'rest of the economy {sbr.icR[-1]:+.1f}')
    add(S, 'fell by almost 20 log points, while that of the rest of the economy rose by around 26 points',
        approx('almost 20', -sbr.goB[-1], 18.5, 20), r('26', sbr.goR[-1]))
    add(S, 'TFP grows by between 0.72 and 0.84 percent per year, against 0.65 in the national accounts',
        r('0.72', min(x[4] for x in alt_no_db)), r('0.84', max(x[4] for x in alt_no_db)), r('0.65', g[0]),
        note='revenue deflated by a general price index, customer-weighted balances and activity counts')

    S = 'Section 2'
    add(S, 'which averages 48 percent over 2009--2024', r('48', 100 * statistics.mean(rK)))
    add(S, 'gives a capital share of 0.41', r('0.41', cal['theta_proportional']))
    add(S, 'gives 0.32', r('0.32', cal['theta_excluding_imputed_surplus']))
    add(S, 'These treatments bracket our baseline $\\theta = 1/3$',
        true('0.32 < 1/3 < 0.41', cal['theta_excluding_imputed_surplus'] < 1 / 3 < cal['theta_proportional']))
    add(S, 'Consumption of fixed capital in the capital-stock tables averages 7.2 percent of the net stock', r('7.2', cal['delta_cfc_over_net_stock_pct']))
    add(S + ', footnote on hours', 'measured TFP growth is 1.37 percent per year over 1997--2008 and 0.38 over 2009--2024',
        r('1.37', gA_lfs[W0]), r('0.38', gA_lfs[W1]))

    S = 'Section 3.1'
    add(S, 'removing it raises post-crisis growth by 0.18 percentage points, and no other section lowers growth by more than 0.09',
        r('0.18', -eK[1]), r('0.09', -others[nxt][1]))
    add(S, 'from 0.65 to 0.86 percent per year, an increase of about a third', r('0.65', g1), r('0.86', net1),
        approx('about a third', -e64[1] / g1, 0.28, 0.38))
    add(S, 'larger than that from removing finance as a whole, because the rest of finance contributes slightly to growth',
        true('division 64 larger than section K', -e64[1] > -eK[1], f'64 {e64[1]:+.4f}, K {eK[1]:+.4f}'))
    add(S, 'Finance is also the only section that switches from supporting measured growth to holding it down, and the switch comes from banking, whose net effect was $+0.17$ before the crisis',
        true('only section that switches', [s for s in res if s != '64' and res[s][0] > 0 > res[s][1]] == ['K'],
             ', '.join(s for s in res if s != '64' and res[s][0] > 0 > res[s][1])), r('0.17', e64[0]))
    add(S + ', footnote', 'Insurance and auxiliary financial services have small positive net effects after 2009',
        true('both positive', float(div['65']['e_2009_2024']) > 0 and float(div['66']['e_2009_2024']) > 0, f"65 {div['65']['e_2009_2024']}, 66 {div['66']['e_2009_2024']}"))
    falls = sorted((s for s in chg if s != 'K'), key=chg.get)[:2]
    add(S, 'Outside finance, the largest falls are in manufacturing and information and communication, but both still raise measured growth after 2009',
        true('C and J; both positive after 2009', sorted(falls) == ['C', 'J'] and res['C'][1] > 0 and res['J'][1] > 0, ', '.join(f'{s} {chg[s]:+.3f}' for s in falls)))
    add(S, 'Electricity and gas lowers growth by 0.09 points, and the non-market sections and mining by no more than 0.07 each; all of them were drags before the crisis as well',
        r('0.09', -res['D'][1]), r('0.07', max(-res[s][1] for s in 'QPOB')),
        true('drags before the crisis', all(res[s][0] < 0 for s in 'DQPOB')))
    add(S, "banking's contribution is $-0.13$ percentage points per year, more negative than that of any section, against $+0.20$ before the crisis",
        r('-0.13', dom['64']['c_2009_2024']), r('0.20', dom['64']['c_1997_2008']),
        true('more negative than any section', float(dom['64']['c_2009_2024']) < min(float(v['c_2009_2024']) for k, v in dom.items() if len(k) == 1 and k != 'W')))

    S = 'Section 3.2'
    add(S, '1.43 against 1.25 percent per year; since 2009, it has grown by 0.65 against 0.96',
        r('1.43', ukp0), r('1.25', usp0), r('0.65', ukp1), r('0.96', usp1))
    add(S, 'its net effect over 2009--2024 is $-0.05$ percentage points per year, about a quarter of its effect in the United Kingdom',
        r('-0.05', usp1 - usn1), approx('about a quarter', (usp1 - usn1) / e64[1], 0.2, 0.3),
        note=f'unrounded: US {usp1 - usn1:+.3f}, UK {e64[1]:+.3f}')
    add(S, 'UK productivity growth rises to 0.86 percent per year and the gap with the United States narrows from 0.31 to 0.15 points, so banking accounts for about half',
        r('0.86', ukn1), r('0.31', gap), r('0.15', gap_net), approx('about half', 1 - gap_net / gap, 0.45, 0.55))
    add(S, 'Removing banking leaves productivity growth in the median economy essentially unchanged, at 0.35 percent per year',
        r('0.35', eu['PEER_MEDIAN']['tfp_growth_2009_2024']),
        note=f"median of the peers: {float(eu['PEER_MEDIAN']['tfp_growth_2009_2024']):.3f} as published, {float(eu['PEER_MEDIAN']['tfp_growth_net_of_64_2009_2024']):.3f} without banking")
    add(S, 'Only Luxembourg and Ireland, both international banking centres, have larger banking drags than the United Kingdom',
        true('only LU and IE', larger == ['IE', 'LU'], ', '.join(larger)))
    add(S, 'applies the removal to seventeen European economies: the other members of the EU-15, Iceland, Norway and Switzerland', r('17', len(npaths)))

    S = 'Section 4'
    add(S, 'the value-added term reaches $-3.5$ log points, against a total productivity drag of $-3.1$. Capital and hours work slightly the other way, $+0.1$ and $+0.3$ log points',
        r('-3.5', ch['value_added']), r('-3.1', ch['drag']), r('0.1', ch['capital']), r('0.3', ch['hours']))
    add(S, "banking's share of capital fell from 1.1 to 0.9 percent of the total and its share of hours from 2.1 to 1.7 percent",
        r('1.1', cap64[2009]), r('0.9', cap64[2024]), r('2.1', hrs64[2009]), r('1.7', hrs64[2024]))
    add(S, 'For banking, $m$ averages 0.48 over 2009--2024', r('0.48', m_avg))
    add(S, 'Real intermediate consumption grew around 20 log points during this period', r('20', sbr.icB[-1]))
    add(S, 'for which it grew 22 log points', r('22', sbr.icR[-1]))
    add(S + ', footnote', "The median industry's rose by 19.5, and banking ranks 51st of 102 industries",
        r('19.5', statistics.median(ics)), r('51', ics.index(ic_bank) + 1), r('102', len(ics)),
        note='median of the 102 industries: mean of the 51st (banking) and the 52nd')
    add(S, "Banks' real gross output, on the other hand, fell by 19 log points over the period", r('19', -sbr.goB[-1]))
    add(S, 'a real gross output increase of 26 log points instead', r('26', sbr.goR[-1]))
    add(S, 'their nominal gross output rose by 34 log points, so the implied price of bank output rose by 53, against 38 for the GDP deflator',
        r('34', go_nom), r('53', go_nom - sbr.goB[-1]), r('38', defl))

    S = 'Section 5.1'
    add(S, 'which are about three fifths of their gross output for the UK', approx('about three fifths', 1 - fs[2009] / 100, 0.55, 0.65),
        approx('about three fifths', 1 - fs[2024] / 100, 0.55, 0.65), note='one minus the share of FISIM, 2009 and 2024')
    add(S + ', footnote', "This term represents 38.8 percent of banks' gross output in 2009 and 38.5 percent in 2024", r('38.8', fs[2009]), r('38.5', fs[2024]),
        note='FISIM output (D8NH) over the gross output of division 64, current prices')
    add(S, r'(from \pounds 17.3 billion in 2021 to $-$\pounds 20.8 billion in 2023)', r('17.3', use[2021]['L68A'] / 1e3), r('-20.8', use[2023]['L68A'] / 1e3))

    S = 'Section 5.2'
    rp = repricing.results()
    with open(os.path.join(paths.SER, 'repricing_alternatives.csv'), 'w', newline='') as fh:
        wr = csv.writer(fh); wr.writerow(['measure', 'variant', 'TFP growth 2009-24, as in Table 2', 'TFP growth 2009-24, purchasers repriced'])
        for x in rp: wr.writerow([x[0], x[1], round(x[2], 4), round(x[3], 4)])
    add(S + ', footnote', 'Repricing them does not change the fact that each alternative measure gives higher TFP growth than the national accounts',
        true('every alternative above the national accounts', all(x[3] > rp[0][3] for x in rp[1:]),
             f'national accounts {rp[0][3]:.4f}; alternatives repriced {min(x[3] for x in rp[1:]):.4f} to {max(x[3] for x in rp[1:]):.4f}'),
        note='lowest: ' + min(rp[1:], key=lambda x: x[3])[1] + '; output/series/repricing_alternatives.csv')
    add(S + ', footnote', 'those purchases are about 3 percent of GDP', approx('about 3', other_purch, 2.5, 3.5),
        note='intermediate use of the banking product by industries other than banking and owner-occupied dwellings, mean 2009-2024')
    add(S, 'the price of bank output rose by 53 log points over 2009--2024, against 38 for the GDP deflator', r('53', go_nom - sbr.goB[-1]), r('38', defl))
    add(S, '(35 percent for households, 35 for non-financial firms and 30 for non-residents)',
        r('35', w09['Households']), r('35', w09['Non-financial firms']), r('30', w09['Non-resident non-banks']))
    add(S, 'households carry a third of the weight once customers are weighted by what they pay', approx('a third', w09['Households'], 30, 37))
    add(S + ', footnote', 'With the average weights of 2009--2024, TFP growth changes by less than 0.01 points', lt('less than 0.01', d_avgw, 0.01))
    add(S, 'so counts carry about 40 percent of the weight', approx('about 40', cshare, 37, 43))

    S = 'Section 5.3'
    gp, db = row[(t2.GP, 'Nominal gross output over the GDP deflator')], row[(t2.DB, 'Credit and deposits over the GDP deflator')]
    add(S, 'bank output falls by 3 log points instead of 19, and UK TFP grows by 0.74 percent per year instead of 0.65',
        r('3', -gp[2]), r('19', -ROWS[0][2]), r('0.74', gp[4]), r('0.65', g[0]))
    add(S, 'the sum of credit and deposits fell by 18 log points in real terms, and TFP grows by 0.66 percent per year', r('18', -db[2]), r('0.66', db[4]))
    add(S, "banks' credit and deposits rose by 20 log points while nominal GDP rose by 62", r('20', bal.lp(nom)), r('62', lg(sut.Yn[2009], sut.Yn[2024])))
    add(S, 'Bank output moves by between $+1$ and $-7$ log points, depending on the non-residents counted, and TFP grows by between 0.72 and 0.76 percent per year',
        r('1', max(x[2] for x in cws)), r('-7', min(x[2] for x in cws)), r('0.72', min(x[4] for x in cws)), r('0.76', max(x[4] for x in cws)))
    add(S, "were 74 percent of the unweighted sum in 2009, and they fell by 28 log points in real terms. Households' balances rose by 10 log points",
        r('74', 100 * wf[2009] / RT[2009]), r('28', -bal.lp(wf)), r('10', bal.lp(R_['Households'])))
    add(S, "the balances of non-banks fell by 4 log points, those of unrelated foreign banks by 47 and those of banks' own foreign offices by 43",
        r('4', -lp(real(cw.ALT['non-residents, all instruments']))), r('47', -lp(real(cw.ALT['non-resident banks other than own offices, all instruments']))),
        r('43', -lp(real(cw.ALT['own foreign offices, all instruments']))))
    stocks = [x[4] for x in ROWS if x[0] == t2.CWS]
    add(S, 'the wider the definition of non-resident customers, the lower the growth of TFP',
        true('falls row by row', all(a > b for a, b in zip(stocks, stocks[1:])), ', '.join(f'{x:.4f}' for x in stocks)))
    add(S, 'Adding new lending lowers it by a further 0.01 points', r('0.01', newlend[0]), r('0.01', newlend[1]))
    fam = {}
    for x in ROWS[1:]: fam.setdefault(x[0].split(',')[0], []).append(x[4])
    add(S, 'Activity counts give the highest productivity growth and the widest range',
        true('highest and widest', max(fam, key=lambda k: max(fam[k])) == t2.AC and max(fam, key=lambda k: max(fam[k]) - min(fam[k])) == t2.AC,
             '; '.join(f'{k} {min(v):.3f}-{max(v):.3f}' for k, v in fam.items())))
    ap = row[(t2.AC, 'All payments')]
    add(S, 'bank output rises by 18 log points and TFP grows by 0.84 percent per year, almost as fast as in the economy without banking',
        r('18', ap[2]), r('0.84', ap[4]), true('below the economy without banking', ap[4] < rc.growth_without, f'{rc.growth_without:.4f}'))
    add(S, 'The number of mortgages fell from 11.6 million to 10.7 million, while the number of payments rose from 15.9 billion to 42.3 billion, of which debit-card payments rose from 6.0 billion to 28.5 billion',
        r('11.6', ac.NMORT[2009] / 1e3), r('10.7', ac.NMORT[2024] / 1e3), r('15.9', ac.NPAY[2009] / 1e3), r('42.3', ac.NPAY[2024] / 1e3),
        r('6.0', ac.PAY['debit_card'][2009] / 1e3), r('28.5', ac.PAY['debit_card'][2024] / 1e3))
    nd = row[(t2.AC, 'Payments other than debit-card payments')]
    add(S, 'Without debit-card payments, bank output falls by 3 log points and TFP grows by 0.73 percent per year', r('3', -nd[2]), r('0.73', nd[4]))
    add(S, 'treated as savings accounts, TFP grows by 0.78 percent per year', r('0.78', row[(t2.AC, 'Interest-bearing sight deposits as savings')][4]))
    add(S, 'Every other measure gives higher productivity growth, between 0.72 and 0.84 percent per year, and all of them give lower growth than the economy without banking',
        r('0.72', min(x[4] for x in alt_no_db)), r('0.84', max(x[4] for x in alt_no_db)),
        true('all below the economy without banking', max(g) < rc.growth_without, f'{rc.growth_without:.4f}'))
    add(S, 'TFP is 10.3 percent above its 2009 level in the accounts, between 10.4 and 13.5 percent above under the alternative measures, and 13.8 percent above in the economy without banking',
        r('10.3', lev[0]), r('10.4', min(lev[1:])), r('13.5', max(lev[1:])), r('13.8', 100 * (rc.path_without[-1] - 1)))
    add('Figure B.3, note', 'From 2012 the lower edge of the band is the sum of deflated balances',
        true('from 2012', all(f == t2.DB for f in lower[3:]) and t2.DB not in lower[1:3], 'lower edge 2010, 2011: ' + '; '.join(lower[1:3])))

    S = 'Conclusion'
    add(S, 'a drag more than twice that of the next industry, electricity and gas', gt('more than twice', e64[1] / res['D'][1], 2))
    add(S, 'their real gross output fell by 19 log points while that of the rest of the economy rose by 26', r('19', -sbr.goB[-1]), r('26', sbr.goR[-1]))
    add(S, 'deflated by the GDP deflator, fell by 18 log points', r('18', -db[2]))
    add(S, '0.66 against 0.65 percent per year; the other measures we consider give between 0.72 and 0.84, and the economy without banking grows by 0.86',
        r('0.66', db[4]), r('0.65', g[0]), r('0.72', min(x[4] for x in alt_no_db)), r('0.84', max(x[4] for x in alt_no_db)), r('0.86', rc.growth_without))
    add(S, 'one industry, about 5 percent of GDP in 2009, lowers aggregate productivity growth by a fifth of a percentage point a year',
        approx('about 5', share64[2009], 4.5, 5.5), approx('a fifth', -e64[1], 0.18, 0.22))
    add(S, "closes about half of the UK's shortfall relative to the United States", approx('about half', 1 - gap_net / gap, 0.45, 0.55))
    add(S, 'Removing it raises measured TFP growth over 2009--2024 from 0.65 to 0.86 percent per year', r('0.65', g1), r('0.86', net1))
    add(S, 'Without banking, UK productivity growth since 2009 would have been well above that of the median European economy',
        gt('well above', net1 - float(eu['PEER_MEDIAN']['tfp_growth_net_of_64_2009_2024']), 0.25),
        note=f"UK without banking {net1:.3f}; median peer {float(eu['PEER_MEDIAN']['tfp_growth_2009_2024']):.3f} as published, {float(eu['PEER_MEDIAN']['tfp_growth_net_of_64_2009_2024']):.3f} without banking; UK as published {g1:.3f}")

    S = 'Appendix A, measuring the inputs removed'
    add(S, 'section K averages $2.1$ percent of the stock over 2009--2024', r('2.1', cal['section_K_share_of_net_stock_2009_2024_pct']))
    add(S, 'and $r_t$ averages $48$ percent', r('48', 100 * statistics.mean(rK)))
    add(S, r"moves the division 64 entry of Table \ref{tab:1} by less than $0.01$ points, as does removing no capital at all",
        lt('less than 0.01', d_va, 0.01), lt('less than 0.01', d_nocap, 0.01), note="capital allocated by division 64's share of section K's value added; no capital removed")
    add(S, 'Nine countries need something imputed', r('9', n_imputed), note=', '.join(sorted(set(imputed) | {'NO'})))
    add(S, 'its section K capital share is set at $0.54$ times its section K hours share', r('0.54', R_ch))
    borrowed = sorted(g for g, f in imputed.items() if 'within-K hours ratio borrowed' in f)
    add(S, 'Belgium, Germany and France publish no division 64 hours', true('BE, DE and FR', borrowed == ['BE', 'DE', 'FR'], ', '.join(borrowed)))
    add(S, 'the panel median of that ratio across the sixteen countries reporting both',
        r('16', len(npaths) - sum('capital share imputed' in f for f in imputed.values())),
        note='the seventeen peers less those with no fixed assets by industry')

    S = 'Appendix C, data sources'
    add(S, 'for 2008--2011 we use net lending plus 43.5 percent of the stock', r('43.5', 100 * cw.RUNOFF))
    return ENTRIES


def main():
    entries = build()
    out = os.path.join(paths.OUT, 'text_numbers.csv')
    with open(out, 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['where', 'statement', 'printed', 'computed', 'note'])
        for where, st, printed, computed, rule, ok, note in entries:
            w.writerow([where, st, printed, computed, note])
    for where, st, printed, computed, rule, ok, note in entries:
        print(f'[{where}] {printed} -> {computed}   "{st[:80]}"')
    print(f'{len(entries)} numbers in {len({e[1] for e in entries})} statements; wrote output/text_numbers.csv')
    return entries


if __name__ == '__main__':
    main()
