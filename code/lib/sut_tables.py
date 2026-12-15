"""ONS supply and use tables, Blue Book 2026 (1997-2024), and nominal and real GDP.

T1[(price basis, transaction, sector, product)] and T2[(price basis, transaction,
industry)] map to {year: value in GBP million}; price bases are CP (current
prices), PYP (previous-year prices) and CVM (chained volume). P1 is output, P2
intermediate consumption, P3 final consumption, P6 exports. Yn and Yr are GDP at
market prices in current prices (YBHA) and chained volume (ABMI), from the Blue
Book 2026 dataset. Imported by the scripts of Sections 4 and 5; no output."""
import math
import warnings

import openpyxl

import paths

warnings.filterwarnings('ignore')
wbS = openpyxl.load_workbook(paths.SUT_SERIES, read_only=True, data_only=True)


def tab(n, kc):
    rows = list(wbS[n].iter_rows(values_only=True)); h = next(i for i, r in enumerate(rows) if r[0] == 'Price')
    ys = [int(str(c)) for c in rows[h][kc + 1:] if c is not None]; T = {}
    for r in rows[h + 1:]:
        if r[0]: T[tuple(str(x).strip() for x in r[:kc])] = {y: float(v) for y, v in zip(ys, r[kc + 1:]) if v not in (None, '')}
    return T


T1 = tab('Table 1', 4); T2 = tab('Table 2', 3)
bw = openpyxl.load_workbook(paths.BB, read_only=True)['data']; bw.reset_dimensions()
R = list(bw.iter_rows(values_only=True)); hdr = R[1]


def bb(k):
    """Annual values of series k (four-character ONS identifier) in the Blue Book 2026 dataset."""
    j = hdr.index(k); return {int(r[0]): float(r[j]) for r in R if r[0] and str(r[0]).isdigit() and len(str(r[0])) == 4 and r[j] not in ('', None)}


Yn, Yr = bb('YBHA'), bb('ABMI'); gdpdef = lambda a, b: 100 * math.log((Yn[b] / Yr[b]) / (Yn[a] / Yr[a]))
