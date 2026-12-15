# Replication package for "Britain Without Banking"

Pau S. Pujolàs (McMaster University) and Francesc Rodríguez Tous (Bayes Business School, City St George's, University of London)

This package reproduces every table, every figure and every number quoted in the text of the paper as submitted to the *Review of Economics and Statistics* (short-paper track), December 2026, and of its online appendix. All the data are public and are included. One command runs everything:

```
python run_all.py
```

It takes about a minute and writes the results to `output/`, which the package does not ship: every file there is made by the code from the data.

There is one program for each exhibit, named after it: `code/table1.py` makes Table 1, `code/figureB2.py` makes Figure B.2 of the online appendix, and so on. Each runs on its own from the data, in any order (`python code/table1.py`). What several exhibits share (reading the ONS files, the removal of an industry, the alternative measures of bank output) is in `code/lib/`.

## Contents

| Folder or file | What it holds |
|---|---|
| `run_all.py` | Runs the thirteen exhibit programs, then the numbers quoted in the text. |
| `code/` | One program per exhibit, and `text_numbers.py` (Python). |
| `code/lib/` | The modules the programs share. `paths.py` names every input file. |
| `data/` | The 43 input files, by provider, and `MANIFEST.csv`: source, release, download date, address, size, checksum, licence and use of each. |
| `requirements.txt` | The Python packages and the versions used. |

`run_all.py` creates `output/`:

| Folder or file | What it holds |
|---|---|
| `output/tables/` | The seven tables, as LaTeX (the table as printed, with its caption and note) and as CSV (unrounded). |
| `output/figures/` | The six figures in black and white, as the paper prints them, and each in colour (`*_colour.png`). |
| `output/series/` | The series behind the exhibits and the intermediate files (CSV). |
| `output/text_numbers.csv` | Each number quoted in the text, with the sentence it comes from and its recomputed value. |
| `output/logs/` | The log of each program. |

## Data availability and provenance

All the data used in the paper are publicly available, free of charge and without registration, from the statistical agencies listed below. The authors did not use any confidential or restricted data. The files in `data/` are the ones downloaded on the dates given; `data/MANIFEST.csv` records each file's release, download date, address, size and SHA-256 checksum. Several of the sources are revised regularly and Eurostat keeps no archive of past vintages, so the results are reproduced exactly from the files in `data/` and may not be from a fresh download.

| Provider | Data | Files | Access and licence |
|---|---|---|---|
| Office for National Statistics (ONS) | National accounts on the Blue Book 2026 vintage: GDP(O) low-level aggregates, 2026 Q2 edition (30 September 2026); GDP, gross fixed capital formation, taxes less subsidies and the income-side series (quarterly national accounts and UK Economic Accounts, 30 September 2026); Blue Book 2026 time series and supply and use tables, 1997–2024 (30 October 2026); capital stocks and fixed capital consumption, 2026 edition (1 December 2026); output per hour worked, UK (18 August 2026 and 17 November 2026) and by division (18 August 2026); population aged 16 and over; consumer price index for durable goods | `data/ons/` | Public. Open Government Licence v3.0. |
| Bank of England | Bankstats: M4 and M4 lending by sector (stocks and flows), loans to and deposits from non-residents, lending and deposits by type, gross mortgage lending, gross lending to businesses, the dollar exchange rate. Monthly series downloaded on 7–11 November 2026; the series by type of loan and of deposit on 7 August 2026 | `data/boe/` | Public (Bank of England Database). |
| Bank for International Settlements (BIS) | Locational banking statistics, reporting country United Kingdom (18 November 2026); payment statistics of the Committee on Payments and Market Infrastructures, 2012–2024 (19 November 2026); and, typed from the publications, the number of payments in 2009–2015 from the CPMI "Red Book" (CPMI Papers Nos 124 and 155, United Kingdom, Table 7) | `data/bis/` | Public. Terms of permitted use of BIS statistics. |
| UK Finance | Number of mortgages outstanding at year end, typed from the *UK Housing Review* (2017 edition, Table 51; 2026 edition, Table 50) | `data/uk_finance/` | Published tables; the figures are reproduced with the source. |
| Bureau of Economic Analysis (BEA) | GDP by industry (TVA105, TVA103), NIPA tables 1.1.5, 1.1.6 and 3.9.5, fixed assets tables 1.1, 1.2, 3.1ESI and 3.2ESI; 2026 annual update (30 September 2026), downloaded on 5 October 2026 | `data/bea/` | Public domain. |
| Bureau of Labor Statistics (BLS) | Productivity programme: hours worked by all workers in the total economy; hours worked in NAICS 521 and 522 (the latter two retrieved from FRED, series IPUKN521L200000000 and IPUKN522L200000000) | `data/bls/` | Public domain. |
| Eurostat | Bulk files `nama_10_gdp`, `nama_10_a64`, `nama_10_a64_e` and `nama_10_nfa_st`, downloaded on 6 November 2026 | `data/eurostat/` | Public. Reuse allowed with acknowledgement of the source. |
| Bergeaud, Cette and Lecat | Long-Term Productivity Database, version 2.7 | `data/ltpd/` | Public (longtermproductivity.com). Free for non-commercial use, citing Bergeaud, Cette and Lecat (2016). |

Three files are not raw downloads. `data/bis/cpmi_redbook_uk_table7_2009_2015.csv` and `data/uk_finance/uk_mortgages_outstanding.csv` were typed from published tables, which the first line of each file identifies. `data/bls/bls_total_economy_hours_all_workers.csv` holds the annual means of the quarterly BLS series. `data/ons/series-ybha.csv` and `series-abmi.csv` were extracted from the Blue Book 2026 dataset (`data/ons/bb.xlsx`); `code/sut_tables.py` reads the same two series from that workbook.

## Computational requirements

- Python 3.9 or later with `numpy`, `openpyxl`, `matplotlib` and `pillow` (`pip install -r requirements.txt`). The package was last run with Python 3.13.18, numpy 2.2.6, openpyxl 3.1.5, matplotlib 3.10.9 and pillow 13.0.0 on Linux (2 cores, 8 GB of memory).
- Running time: about a minute. Disk space: 72 MB, of which 52 MB are the Eurostat bulk files; the outputs add about 2 MB.
- Nothing is random, nothing is downloaded and nothing outside the package folder is read or written. Paths are relative to the package folder and built with `os.path`, so the programs should run unchanged on Windows and macOS; they were run on Linux.

## Instructions

1. Install Python and the four packages.
2. From the package folder, run `python run_all.py`. Each program can also be run on its own (`python code/table1.py`); `code/text_numbers.py` reads what the exhibit programs write, so it comes last.

## Exhibits and programs

| Exhibit | Program | Output | Data |
|---|---|---|---|
| Table 1. Net effect of each section on measured TFP growth | `table1.py` | `tables/table1.tex` | ONS |
| Table 2. UK TFP growth under alternative measures of bank output | `table2.py` | `tables/table2.tex` | ONS, Bank of England, BIS, UK Finance |
| Figure 1. Measured TFP in the United Kingdom and the United States | `figure1.py` | `figures/figure1.png` | ONS, BEA, BLS |
| Figure 2. Measured TFP in the United Kingdom and Europe | `figure2.py` | `figures/figure2.png` | Eurostat, ONS |
| Figure 3. Decomposing the banking drag | `figure3.py` | `figures/figure3.png` | ONS (incl. supply and use tables) |
| Table B.1. Main estimates under alternative θ and δ | `tableB1.py` | `tables/tableB1.tex` | ONS |
| Table B.2. Domar decomposition of TFP growth | `tableB2.py` | `tables/tableB2.tex` | ONS |
| Table B.3. Net effect of each division on TFP growth | `tableB3.py` | `tables/tableB3.tex` | ONS |
| Table B.4. Net effect of each section on growth of output per hour | `tableB4.py` | `tables/tableB4.tex` | ONS |
| Table B.5. UK banks' credit and deposits by counterparty | `tableB5.py` | `tables/tableB5.tex` | Bank of England, ONS |
| Figure B.1. UK TFP growth, 1890–2024 | `figureB1.py` | `figures/figureB1.png` | Long-Term Productivity Database |
| Figure B.2. The banking industry and the banking product | `figureB2.py` | `figures/figureB2.png` | ONS supply and use tables |
| Figure B.3. UK TFP under alternative measures of bank output | `figureB3.py` | `figures/figureB3.png` | as Table 2 |
| Numbers quoted in the text | `text_numbers.py` | `text_numbers.csv` | all of the above |

Tables B.1 to B.5 and Figures B.1 to B.3 are in the online appendix. The notes under Tables B.1, B.3 and B.4 quote numbers (the calibrated parameters; the aggregate growth rates and the range of the rows not shown); the programs compute them and write them into the note.

The modules in `code/lib/` do not write anything; the programs call them:

| Module | What it does |
|---|---|
| `paths.py` | Folder layout and the name of every input file. |
| `removal.py` | The removal machinery: the parsers of the ONS files, the perpetual-inventory capital stock, the chained output of the economy without an industry, and the net effect of each section and of division 64. Used by Tables 1 and B.1–B.4, Figure 3 and the text. |
| `calibration.py` | The calibration of θ and δ from the income side of the accounts and the capital-stock tables (Section 2.2; Table B.1). |
| `rechain.py` | UK TFP when the volume of banking's gross output follows another measure (Section 5.2). |
| `alternatives.py` | The twelve alternative measures and the TFP growth each gives: the rows of Table 2 and the paths of Figure B.3. |
| `customer_weighted.py`, `activity_counts.py` | The customer-weighted balances and the activity counts (Section 5.2). |
| `balances_by_counterparty.py`, `boe_m4.py`, `boe_series.py` | Credit and deposits by counterparty (deflated balances; Table B.5); M4 and M4 lending with reclassification breaks removed; the Bank of England series. |
| `sut_tables.py`, `sut_banking_vs_rest.py` | The supply and use tables; real intermediate consumption and gross output of banking and of the rest of the economy. |
| `repricing.py` | The footnote of Section 5.2: TFP growth under each alternative measure when other industries' purchases of banking services are repriced as well. |
| `figstyle.py` | The black-and-white line styles and the conversion of a colour drawing to greyscale. |

## Notes on the calculations

- **Hours.** Total hours are whole-economy hours on the ONS component approach (output per hour, 17 November 2026, Table 4). That release has no industry breakdown, so each industry's share of hours comes from the releases of 18 August 2026 (Tables 10 and 11). `code/lib/removal.py` has a switch, `HOURS_TOTAL`, that puts the total back on the August measure; it produces the two figures in the footnote on hours.
- **Europe.** Nine of the seventeen peers need an imputed value (a missing within-section hours ratio, or a capital share carried forward one year). Each is listed in `output/series/figure2_europe_statistics.csv`.
- **Alternative measures.** `customer_weighted.py` and `activity_counts.py` compute more variants than Table 2 reports; `alternatives.py` names the twelve that are in the table.
- **Repricing.** The last sentence of the footnote on fully consistent accounts in Section 5.2 rests on `code/lib/repricing.py`; its results are in `output/series/repricing_alternatives.csv`.
- **Figures.** The paper's figures are black and white. Figures 2, B.1, B.2 and B.3 tell their series apart by line style, label or shading, and are drawn in colour and converted to greyscale; Figures 1 and 3 are drawn with black and grey lines and dash patterns. Each program also writes the colour version.
- **Rounding.** The change columns of Tables 1, B.2, B.3 and B.4 are differences of the rounded cells, as in the paper.

## References

Bank for International Settlements (2026). Locational banking statistics; CPMI payment statistics. https://data.bis.org

Bank of England (2026). Bankstats (Monetary and Financial Statistics). https://www.bankofengland.co.uk/boeapps/database/

Bergeaud, A., Cette, G. and Lecat, R. (2016). "Productivity Trends in Advanced Countries between 1890 and 2012." *Review of Income and Wealth* 62(3), 420–444. Long-Term Productivity Database, version 2.7. http://www.longtermproductivity.com

Bureau of Economic Analysis (2026). GDP by industry; national income and product accounts; fixed assets accounts. 2026 annual update. https://www.bea.gov

Bureau of Labor Statistics (2026). Productivity: total economy hours; hours worked by industry. https://www.bls.gov/productivity/

Committee on Payments and Market Infrastructures (2014, 2016). *Statistics on payment, clearing and settlement systems in the CPMI countries*: figures for 2013 (CPMI Papers No 124) and figures for 2015 (CPMI Papers No 155). Basel: Bank for International Settlements.

Eurostat (2026). National accounts aggregates by industry (`nama_10_a64`, `nama_10_a64_e`), GDP and main components (`nama_10_gdp`), fixed assets by industry (`nama_10_nfa_st`). https://ec.europa.eu/eurostat

Office for National Statistics (2026). UK National Accounts, The Blue Book: 2026; GDP output approach, low-level aggregates; input-output supply and use tables; capital stocks and fixed capital consumption; output per hour worked. https://www.ons.gov.uk

*UK Housing Review* (2017 and 2026 editions). Coventry: Chartered Institute of Housing. https://www.ukhousingreview.org.uk
