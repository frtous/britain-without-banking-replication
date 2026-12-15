"""The calibration of the capital share (theta) and the depreciation rate (delta)
quoted in Section 2.2 and used in Table B.1 (code/tableB1.py) and in the text.

Income side of the UK accounts (quarterly national accounts of 30 September 2026,
Blue Book 2026), 1997-2024: compensation of employees DTWM, mixed income QWLT,
taxes less subsidies on production and imports CMVL, and the operating surplus
imputed to owner-occupiers and general government CGBX, as shares of GDP (YBHA).
  theta, mixed income and net taxes allocated in proportion to the unambiguous
         factor payments:      GOS / (GDP - mixed income - net taxes)
  theta, excluding in addition the surplus of owner-occupiers and government
         (Loertscher and Pujolas 2024):
                               (GDP - CoE - CGBX - net taxes) / (GDP - CGBX - net taxes)
  delta  consumption of fixed capital (capital stocks table 3.2.1, NQAE) over the
         net capital stock (table 2.2.1, MJI2), current prices, mean 1997-2024.
Also the share of section K in the net capital stock (table 2.2.2), mean 2009-2024.
write_series() writes output/series/calibration_theta_delta.csv (called by code/tableB1.py)."""
import csv
import os

import openpyxl

import paths


def ts(p):
    out = {}
    for r in csv.reader(open(p, encoding='utf-8-sig')):
        if len(r) >= 2 and r[0].isdigit() and len(r[0]) == 4:
            out[int(r[0])] = float(r[1])
    return out


def row(wb, sheet, cdid):
    rows = list(wb[sheet].iter_rows(values_only=True))
    hdr = next(r for r in rows if r and any(str(c).strip() == 'CDID' for c in r if c))
    ci = [j for j, c in enumerate(hdr) if c and str(c).strip() == 'CDID'][0]
    ys = {j: int(str(c).strip()) for j, c in enumerate(hdr) if j > ci and c and str(c).strip().isdigit()}
    for r in rows:
        if r[ci] and str(r[ci]).strip() == cdid:
            return {ys[j]: float(r[j]) for j in ys if r[j] not in (None, '')}


def calibrate():
    m = lambda v: sum(v) / len(v)
    ngdp = ts(paths.YBHA)
    coe, mi, tls, oth = (ts(paths.INCOME[c]) for c in ('dtwm', 'qwlt', 'cmvl', 'cgbx'))
    yrs = [y for y in range(1997, 2025) if all(y in d for d in (ngdp, coe, mi, tls, oth))]
    out = {'first_year': yrs[0], 'last_year': yrs[-1]}
    for k, d in (('share_compensation_of_employees', coe), ('share_mixed_income', mi), ('share_taxes_less_subsidies', tls)):
        out[k] = 100 * m([d[y] / ngdp[y] for y in yrs])
    out['share_gross_operating_surplus'] = 100 * m([(ngdp[y] - coe[y] - mi[y] - tls[y]) / ngdp[y] for y in yrs])
    out['theta_proportional'] = m([(ngdp[y] - coe[y] - mi[y] - tls[y]) / (ngdp[y] - mi[y] - tls[y]) for y in yrs])
    out['theta_excluding_imputed_surplus'] = m([(ngdp[y] - coe[y] - oth[y] - tls[y]) / (ngdp[y] - coe[y] - oth[y] - tls[y] + coe[y]) for y in yrs])
    wb = openpyxl.load_workbook(paths.STOCKS, read_only=True, data_only=True)
    nk = row(wb, '2.2.1', 'MJI2'); cfc = row(wb, '3.2.1', 'NQAE')
    out['delta_cfc_over_net_stock_pct'] = 100 * m([cfc[y] / (nk[y] * 1000) for y in range(1997, 2025) if y in nk and y in cfc])
    rows = list(wb['2.2.2'].iter_rows(values_only=True))
    hdr = next(r for r in rows if len(r) > 3 and r[3] == 'CDID')
    ys = [int(str(c)) if str(c).strip().isdigit() else None for c in hdr[4:]]
    sec = {}
    for r in rows:
        s = str(r[0]).strip() if r[0] else ''
        if s in ('K', 'TOTAL') and s not in sec:
            sec[s] = {y: float(v) for y, v in zip(ys, r[4:]) if y and v not in (None, '')}
    out['section_K_share_of_net_stock_2009_2024_pct'] = 100 * m([sec['K'][y] / sec['TOTAL'][y] for y in range(2009, 2025)])
    wb.close()
    return out


def write_series():
    c = calibrate()
    with open(os.path.join(paths.SER, 'calibration_theta_delta.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['statistic', 'value'])
        for k, v in c.items():
            w.writerow([k, v if isinstance(v, int) else f'{v:.4f}'])
            print(f'{k:<46}{v if isinstance(v, int) else round(v, 4)}')
    print('wrote output/series/calibration_theta_delta.csv')
