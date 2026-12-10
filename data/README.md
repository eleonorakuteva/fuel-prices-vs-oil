# Data sources

All files were downloaded on 2026-11-28.

| File | Source | Content | Frequency | Period |
|---|---|---|---|---|
| `Weekly_Oil_Bulletin_Prices_History.xlsx` | European Commission, Weekly Oil Bulletin, https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en | Consumer prices of petroleum products in EU countries, with and without taxes, in EUR per 1000 l | weekly (Mondays) | 2005-01-03 to 2026-11-23 (Bulgaria from 2008-01-07) |
| `DCOILBRENTEU.csv` | FRED, Federal Reserve Bank of St. Louis, https://fred.stlouisfed.org/series/DCOILBRENTEU | Brent crude oil spot price, USD per barrel | daily | 1987-05-20 to 2026-11-24 |
| `DEXUSEU.csv` | FRED, Federal Reserve Bank of St. Louis, https://fred.stlouisfed.org/series/DEXUSEU | U.S. dollars to one euro exchange rate | daily | 1999-01-04 to 2026-11-20 |

## Notes

- In the Oil Bulletin workbook, the sheets `Prices with taxes` and `Prices wo taxes` hold one block of columns per country (`BG_`, `DE_`, ...). The first column holds the dates, newest first. Excel stores them as serial numbers (e.g. 46349 = 2026-11-23), but pandas with `openpyxl` reads them directly as dates, so no conversion is needed.
- Reading the `.xlsx` file with pandas requires `openpyxl`.
- 1 barrel = 158.987 litres.
