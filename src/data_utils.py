"""Helper functions for loading and cleaning the project data."""

from pathlib import Path

import pandas as pd

# Folder with the raw data files: <project root>/data
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_fred_series(series_id, new_name):
    """Load one daily series downloaded from FRED as a CSV file.

    Parameters
    ----------
    series_id : str
        FRED series code, e.g. "DCOILBRENTEU". It is both the file name
        (without ".csv") and the name of the value column in the file.
    new_name : str
        Descriptive name for the returned series, e.g. "brent_usd_per_bbl".

    Returns
    -------
    pandas.Series
        Daily values indexed by date. Days without a value
        (weekends, market holidays) are removed.
    """
    file_path = DATA_DIR / f"{series_id}.csv"

    df = pd.read_csv(file_path, parse_dates=["observation_date"])
    df = df.set_index("observation_date")

    series = df[series_id]
    series = series.rename(new_name)
    series = series.dropna()
    return series


BULLETIN_FILE = DATA_DIR / "Weekly_Oil_Bulletin_Prices_History.xlsx"


def load_oil_bulletin(country_code):
    """Load weekly pre-tax petrol 95 and diesel prices for one EU country.

    The data come from the EU Weekly Oil Bulletin (sheet "Prices wo taxes").
    Prices are converted from EUR per 1000 litres to EUR per litre.
    Weeks in which the bulletin was not published are kept as missing
    values (NaN), so that the result has one row for every Monday.

    Parameters
    ----------
    country_code : str
        Two-letter country code used in the bulletin, e.g. "BG" or "DE".

    Returns
    -------
    pandas.DataFrame
        Columns "petrol95_eur_per_l" and "diesel_eur_per_l",
        indexed by Monday dates from the country's first observation.
    """
    # Row 0 holds the column codes; rows 1-2 hold descriptions and units
    raw = pd.read_excel(BULLETIN_FILE, sheet_name="Prices wo taxes",
                        header=0, skiprows=[1, 2])

    # The first column holds the dates (its header is the sheet title)
    date_column = raw.columns[0]
    petrol_column = f"{country_code}_price_wo_tax_euro95"
    diesel_column = f"{country_code}_price_wo_tax_diesel"

    df = raw[[date_column, petrol_column, diesel_column]].copy()
    df.columns = ["date", "petrol95_eur_per_l", "diesel_eur_per_l"]

    # Keep only rows with a real date (drops the notes at the bottom)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    df = df.set_index("date").sort_index()

    # EUR per 1000 litres -> EUR per litre
    df = df.astype(float) / 1000

    # The file starts in 2005, but a country may start later (BG: 2008)
    first_date = df.dropna(how="all").index.min()
    df = df.loc[first_date:]

    # Add the Mondays on which the bulletin was not published (as NaN)
    all_mondays = pd.date_range(df.index.min(), df.index.max(), freq="W-MON")
    df = df.reindex(all_mondays)
    df.index.name = "date"
    return df
