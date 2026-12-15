"""Readers for the Bank of England Bankstats downloads in data/boe (one column per
series code, one row per month-end date)."""
import csv
import datetime as dt
import os

import paths


def monthly(f):
    """{series code: {date: value}} from data/boe/<f>."""
    out = {}
    for r in csv.DictReader(open(os.path.join(paths.BOE, f))):
        d = dt.datetime.strptime(r['DATE'], '%d %b %Y')
        for k, v in r.items():
            if k != 'DATE' and v: out.setdefault(k, {})[d] = float(v)
    return out


def annual(s, full=12):
    """Annual average of a monthly series; years with fewer than `full` observations are dropped."""
    a = {}
    for d, v in s.items(): a.setdefault(d.year, []).append(v)
    return {y: sum(v) / len(v) for y, v in a.items() if len(v) >= full}
