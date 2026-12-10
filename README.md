# Rockets and Feathers in Bulgaria

**Do fuel prices in Bulgaria rise faster when crude oil becomes more expensive than they fall when it becomes cheaper?**

Final project of the Data Science course at SoftUni (2026). The full analysis, with methods, results and references, is in [`main.ipynb`](main.ipynb).

## Main findings

Using weekly pre-tax prices of Euro-super 95 petrol and diesel in Bulgaria from 2008 to 2026:

- **Total pass-through: no significant asymmetry.** After eight to nine weeks, the share of an oil price change that reaches the pre-tax price is statistically the same for increases and decreases, for both fuels. The confidence intervals are wide, so a sizeable asymmetry cannot be ruled out.
- **Speed: faster for diesel price increases.** Oil price increases reach the diesel price significantly faster than decreases in the first weeks. This holds in all robustness checks. For petrol the evidence is weak.

## Data

| Data | Source |
|---|---|
| Weekly pre-tax fuel prices, Bulgaria | European Commission, [Weekly Oil Bulletin](https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en) |
| Brent crude oil price, daily | U.S. Energy Information Administration, via [FRED](https://fred.stlouisfed.org/series/DCOILBRENTEU) |
| US dollars per euro, daily | Board of Governors of the Federal Reserve System, via [FRED](https://fred.stlouisfed.org/series/DEXUSEU) |

The data files are included in the `data/` folder (downloaded on 28 November 2026), so the notebook runs without an internet connection. See [`data/README.md`](data/README.md) for details.

## Method

Weekly price changes are regressed on current and past increases and decreases of the oil price (an asymmetric distributed lag model). The number of lags is chosen by the Akaike information criterion before testing; standard errors are robust to autocorrelation and changing variance (Newey–West). A Wald test compares the total pass-through of increases and decreases, and the cumulative response by week shows the speed of adjustment. Stationarity tests, residual diagnostics and three robustness checks complete the analysis.

## How to run

Requires Python 3.14 (tested with 3.14.2).

```bash
git clone https://github.com/eleonorakuteva/fuel-prices-vs-oil.git
cd fuel-prices-vs-oil
python -m venv .venv
.venv\Scripts\activate          # Windows; on macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install jupyter
jupyter notebook main.ipynb
```

Then run all cells from top to bottom. The notebook can also be opened in VS Code with the Jupyter extension.

## Repository structure

```
main.ipynb            the analysis (run from top to bottom)
src/
  data_utils.py       loading and cleaning of the data
  models.py           regression models and tests
  plots.py            shared plot settings and helpers
data/                 raw data files and their sources
requirements.txt      Python packages with exact versions
LICENSE               MIT License
```

## License

[MIT](LICENSE)
