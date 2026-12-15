#!/usr/bin/env python3
"""Figure B.1 (online appendix): UK Total Factor Productivity Growth, 1890-2024 --
centred fifteen-year moving average of UK TFP growth, from the Long-Term
Productivity Database of Bergeaud, Cette and Lecat (version 2.7).

    python code/figureB1.py

Writes output/series/figureB1_long_run_tfp.csv and the figure:
output/figures/figureB1.png (black and white, as in the paper: the colour drawing
converted to greyscale) and figureB1_colour.png."""
import os, sys
import openpyxl, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import figstyle
import paths
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
wb=openpyxl.load_workbook(paths.LTPD,read_only=True,data_only=True)
rows=list(wb['TFP'].iter_rows(values_only=True)); j=rows[0].index('GBR')
tfp={int(r[0]):r[j] for r in rows[1:] if r[0] is not None and r[j] is not None}
yrs=sorted(tfp)
gy=yrs[1:]; g=[100*math.log(tfp[y]/tfp[y-1]) for y in gy]
H=7  # centred window t-H..t+H (15 years); truncated at the ends
ma=[]; full=[]
for i in range(len(g)):
    lo,hi=max(0,i-H),min(len(g)-1,i+H)
    ma.append(sum(g[lo:hi+1])/(hi-lo+1)); full.append(lo==i-H and hi==i+H)
fig,ax=plt.subplots(figsize=(10,4.5))
ax.axhline(0,color='k',lw=0.6)
# full-window part solid, truncated ends dashed
fy=[y for y,f in zip(gy,full) if f]; fm=[m for m,f in zip(ma,full) if f]
ax.plot(fy,fm,color='C0',lw=2.2,label='15-year centred moving average (t−7 to t+7)')
for sel in (lambda y:y<=fy[0], lambda y:y>=fy[-1]):
    ax.plot([y for y in gy if sel(y)],[m for y,m in zip(gy,ma) if sel(y)],color='C0',lw=2.2,ls='--')
ax.axvline(2008.5,color='C3',lw=1,ls='--')
ax.set_ylabel('percent per year'); ax.set_xlim(1890,2025); ax.set_ylim(-0.5,3)
ax.spines[['top','right']].set_visible(False)
fig.tight_layout(); fig.savefig(os.path.join(paths.FIG,'figureB1_colour.png'),dpi=160)
figstyle.to_grey(os.path.join(paths.FIG,'figureB1_colour.png'),os.path.join(paths.FIG,'figureB1.png'))
with open(os.path.join(paths.SER,'figureB1_long_run_tfp.csv'),'w') as f:
    f.write('year,tfp_level,growth_pct,ma15_pct,ma15_full_window\n')
    f.write(f"{yrs[0]},{tfp[yrs[0]]:.4f},,,\n")
    for y,gg,m,fl in zip(gy,g,ma,full): f.write(f"{y},{tfp[y]:.4f},{gg:.3f},{m:.3f},{int(fl)}\n")
print('MA 2024 =',round(ma[-1],2),' first/last full-window years',fy[0],fy[-1])
print('MA at',{y:round(m,2) for y,m in zip(gy,ma) if y in (1905,1930,1965,1990,2003,2010,2017,2020,2024)})
