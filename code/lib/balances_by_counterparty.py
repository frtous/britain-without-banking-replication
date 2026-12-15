"""UK banks' credit and deposits by counterparty, 2009-2024, annual averages.

Households, non-financial firms and financial firms: M4 lending and M4, with
reclassification breaks removed (boe_m4.py). Non-residents: loans to and deposits
from non-residents in the consolidated balance sheet of UK monetary financial
institutions (LPMB2UE and LPMB2UH; LPMB2UG and LPMB2UJ), in pounds as reported.
N[(group, 'credit' or 'deposits')] is nominal, GBP million; R[group] is credit
plus deposits deflated by the GDP deflator, GBP billion at 2009 prices; RT is the
sum over the four groups, the 'deflated balances' measure of Section 5.
Imported by code/tableB5.py, alternatives.py, customer_weighted.py and code/text_numbers.py."""
import math

import boe_m4 as f4
import boe_series as fv

m = f4.m; Y = list(range(2009, 2025))
P = {y: (m.Yn[y] / m.Yr[y]) / (m.Yn[2009] / m.Yr[2009]) for y in Y}          # GDP deflator, 2009 = 1
L = fv.monthly('boe_lending_2026-11-07.csv'); D = fv.monthly('boe_deposits_2026-11-07.csv'); A = fv.annual
nrL_st, nrL_fc, nrD_st, nrD_fc = A(L['LPMB2UE']), A(L['LPMB2UH']), A(D['LPMB2UG']), A(D['LPMB2UJ'])
sec = {'Households': 'Households', 'Non-financial firms': 'Non-financial businesses', 'Financial firms': 'Financial businesses'}
N = {}                                                                 # nominal, GBP mn: (group, side) -> {year: value}
for lab, k in sec.items():
    N[(lab, 'credit')] = {y: f4.S[(k, 'lending')][y] for y in Y}; N[(lab, 'deposits')] = {y: f4.S[(k, 'deposits')][y] for y in Y}
N[('Non-residents', 'credit')] = {y: nrL_st[y] + nrL_fc[y] for y in Y}; N[('Non-residents', 'deposits')] = {y: nrD_st[y] + nrD_fc[y] for y in Y}
G = ['Households', 'Non-financial firms', 'Financial firms', 'Non-residents']


def real(Nd, g, side=None):
    sides = [side] if side else ['credit', 'deposits']
    return {y: sum(Nd[(g, s)][y] for s in sides) / P[y] / 1e3 for y in Y}  # GBP bn, 2009 prices


R = {g: real(N, g) for g in G}; RT = {y: sum(R[g][y] for g in G) for y in Y}
lp = lambda s, a=2009, b=2024: 100 * math.log(s[b] / s[a])
