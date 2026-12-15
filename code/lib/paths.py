"""Folder layout and input files of the replication package.

Every script takes its paths from this module, so a data file is named in one
place only. Paths are relative to the package root (the folder that holds code/,
data/ and output/); nothing outside that folder is read or written.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'data')
OUT = os.path.join(ROOT, 'output')
FIG = os.path.join(OUT, 'figures')     # the figures of the paper (png), as the paper includes them
TAB = os.path.join(OUT, 'tables')      # the tables of the paper (tex, the float as printed, and csv)
SER = os.path.join(OUT, 'series')      # series behind the exhibits and intermediate files (csv)
LOG = os.path.join(OUT, 'logs')        # one log per script (run_all.py)
for _d in (FIG, TAB, SER, LOG):
    os.makedirs(_d, exist_ok=True)


def data(*parts):
    return os.path.join(DATA, *parts)


# ---- Office for National Statistics (Blue Book 2026 vintage unless stated) ----
LLA = data('ons', 'gdplowlevelaggregates2026q2.xlsx')       # GDP(O) low-level aggregates, 30 Sep 2026
STOCKS = data('ons', 'capitalstockstables2026.xlsx')         # capital stocks, 2026 edition, 1 Dec 2026
OPH_AUG = data('ons', 'outputperhourworked_2026-08-18.xlsx')  # Table_10: hours worked by section
OPH_NOV = data('ons', 'outputperhourworked_2026-11-17.xlsx')  # Table_4: whole-economy hours, component approach
DIVOPH = data('ons', 'prodbydivoph_2026-08-18.xlsx')         # Table_11: hours worked by division
YBHA = data('ons', 'series-ybha.csv')                        # GDP at market prices, current prices
ABMI = data('ons', 'series-abmi.csv')                        # GDP at market prices, chained volume
NPQS = data('ons', 'series-npqs.csv')                        # gross fixed capital formation, current prices
NTAO = data('ons', 'series-ntao.csv')                        # taxes less subsidies on products, chained volume
BB = data('ons', 'bb.xlsx')                                  # Blue Book 2026 time series dataset
SUT_SERIES = data('ons', 'supplyanduseofproductsandindustrygvabb26.xlsx')   # supply and use, 1997-2024, long format
SUT_TABLES = data('ons', 'supublicationtablesbb26.xlsx')     # supply and use tables, one sheet per year
INCOME = {c: data('ons', f'series-{c}.csv') for c in ('dtwm', 'qwlt', 'cmvl', 'cgbx')}
MGSL = data('ons', 'series-mgsl.csv')                        # population aged 16 and over
DK9K = data('ons', 'series-dk9k.csv')                        # CPI, durable goods

# ---- Bank of England, Bankstats ----
BOE = data('boe')

# ---- Bank for International Settlements; UK Finance ----
BIS_LBS = data('bis', 'bis_lbs_gb_2026-11-18.csv')           # locational banking statistics, reporting country GB
BIS_PAYMENTS = data('bis', 'bis_cpmi_cashless_gb_2026-11-19.csv')    # CPMI cashless payments, 2014-2024
REDBOOK_PAYMENTS = data('bis', 'cpmi_redbook_uk_table7_2009_2015.csv')   # CPMI Red Book, UK table 7
MORTGAGES = data('uk_finance', 'uk_mortgages_outstanding.csv')

# ---- United States: Bureau of Economic Analysis, Bureau of Labor Statistics ----
BEA = data('bea')
BLS = data('bls')

# ---- Eurostat (bulk files) and the Long-Term Productivity Database ----
EUROSTAT = data('eurostat')
LTPD = data('ltpd', 'BCLDatabase_online_v2.7.xlsx')
