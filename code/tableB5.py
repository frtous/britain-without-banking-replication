#!/usr/bin/env python3
"""Table B.5 (online appendix): UK Banks' Credit and Deposits by Counterparty, 2009 and 2024 (the stocks
behind the deflated-balances measure of Section 5). Domestic: M4 lending and M4 by sector, reclassification breaks removed (boe_m4.py).
Non-resident: consolidated balance sheet in pounds as reported (LPMB2UE/UH loans, LPMB2UG/UJ deposits).
Annual averages of month-end stocks; real = deflated by the GDP deflator (YBHA/ABMI, Blue Book 2026); log points.

    python code/tableB5.py

Writes output/tables/tableB5.tex (the table as printed) and tableB5.csv, and output/series/balances_by_counterparty.csv
(credit plus deposits of each counterparty group, 2009-2024, deflated by the GDP deflator)."""
import csv, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import paths
import boe_m4 as f4, boe_series as fv
import balances_by_counterparty as bal
m=f4.m
P={y:m.Yn[y]/m.Yr[y] for y in (2009,2024)}; dP=100*math.log(P[2024]/P[2009])
L=fv.monthly('boe_lending_2026-11-07.csv'); D=fv.monthly('boe_deposits_2026-11-07.csv'); A=fv.annual
nr={'cs':A(L['LPMB2UE']),'cf':A(L['LPMB2UH']),'ds':A(D['LPMB2UG']),'df':A(D['LPMB2UJ'])}
secs=[('Households','Households'),('Non-financial businesses','Non-financial firms'),('Financial businesses','Financial firms')]
CSV=[]
def row(lab,s,indent=False,bold=False):
    a,b=s[2009],s[2024]; n=100*math.log(b/a); r=n-dP
    CSV.append([lab,f'{a/1e3:.1f}',f'{b/1e3:.1f}',f'{n:.2f}',f'{r:.2f}'])
    l=('\\quad ' if indent else '')+lab
    f=(lambda x:f'\\textbf{{{x}}}') if bold else (lambda x:x)
    return f"{f(l)} & {f(f'{a/1e3:,.0f}')} & {f(f'{b/1e3:,.0f}')} & {f(f'${n:+.0f}$')} & {f(f'${r:+.0f}$')} \\\\"
def tot(*ss): return {y:sum(s[y] for s in ss) for y in (2009,2024)}
lines=[]
dl=[f4.S[(k,'lending')] for k,_ in secs]; dd=[f4.S[(k,'deposits')] for k,_ in secs]
nl={y:nr['cs'][y]+nr['cf'][y] for y in (2009,2024)}; nd={y:nr['ds'][y]+nr['df'][y] for y in (2009,2024)}
lines.append('\\multicolumn{5}{l}{\\emph{Credit}} \\\\'); CSV.append(['CREDIT','','','',''])
lines.append(row('Domestic (M4 lending)',tot(*dl)))
for (k,lab),s in zip(secs,dl): lines.append(row(lab,s,True))
lines.append(row('Non-residents',nl))
lines.append(row('Sterling',nr['cs'],True)); lines.append(row('Foreign currency',nr['cf'],True))
lines.append('\\addlinespace\\multicolumn{5}{l}{\\emph{Deposits}} \\\\'); CSV.append(['DEPOSITS','','','',''])
lines.append(row('Domestic (M4)',tot(*dd)))
for (k,lab),s in zip(secs,dd): lines.append(row(lab,s,True))
lines.append(row('Non-residents',nd))
lines.append(row('Sterling',nr['ds'],True)); lines.append(row('Foreign currency',nr['df'],True))
lines.append('\\midrule')
lines.append(row('All credit and deposits',tot(*dl,*dd,nl,nd),bold=True))
gdp_n=100*math.log(m.Yn[2024]/m.Yn[2009]); gdp_r=100*math.log(m.Yr[2024]/m.Yr[2009])
lines.append(f"\\addlinespace Memo: GDP & {m.Yn[2009]/1e3:,.0f} & {m.Yn[2024]/1e3:,.0f} & ${gdp_n:+.0f}$ & ${gdp_r:+.0f}$ \\\\")
CSV.append(['Memo: GDP',f'{m.Yn[2009]/1e3:.1f}',f'{m.Yn[2024]/1e3:.1f}',f'{gdp_n:.2f}',f'{gdp_r:.2f}'])
tex=r"""\begin{table}[H]
\centering\small
\caption{UK Banks' Credit and Deposits by Counterparty, 2009 and 2024\label{tab:balances}}
\begin{tabular}{lrrrr}
\toprule
 & 2009 & 2024 & Nominal change & Real change \\
\midrule
"""+'\n'.join(lines)+r"""
\bottomrule
\end{tabular}

\vspace{4pt}
\begin{minipage}{\textwidth}\footnotesize\setstretch{1}
The balances behind the deflated-balances measure of Section~\ref{sec:alt}. Stocks in \pounds\ billion, annual averages of month-end values; changes in log points. Real changes are deflated by the GDP deflator. Domestic credit and deposits are M4 lending and M4 of the UK private sector outside the banking system, with reclassification breaks removed. Non-resident credit and deposits are from the consolidated balance sheet of UK monetary financial institutions, in pounds as reported. \textit{Sources:} Bank of England; ONS (Blue Book 2026).
\end{minipage}
\end{table}
"""
open(os.path.join(paths.TAB,'tableB5.tex'),'w').write(tex); print(tex)
with open(os.path.join(paths.TAB,'tableB5.csv'),'w',newline='') as f:
    w=csv.writer(f); w.writerow(['row','gbp_bn_2009','gbp_bn_2024','nominal_change_log_points','real_change_log_points']); w.writerows(CSV)
with open(os.path.join(paths.SER,'balances_by_counterparty.csv'),'w',newline='') as f:
    w=csv.writer(f); w.writerow(['year']+[f'{g}, real GBP bn (2009 prices)' for g in bal.G]+['All four']+[f'{g}, log points' for g in bal.G]+['All four, log points'])
    for y in bal.Y: w.writerow([y]+[round(bal.R[g][y],1) for g in bal.G]+[round(bal.RT[y],1)]+[round(bal.lp(bal.R[g],2009,y),2) for g in bal.G]+[round(bal.lp(bal.RT,2009,y),2)])
print('wrote output/tables/tableB5.tex, tableB5.csv and output/series/balances_by_counterparty.csv')
