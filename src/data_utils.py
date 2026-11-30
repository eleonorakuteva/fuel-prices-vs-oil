"""Helper functions for loading and cleaning the project data."""

from pathlib import Path

import pandas as pd

# Folder with the raw data files: <project root>/data
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# 1 barrel of oil = 158.987 litres
BARREL_IN_LITRES = 158.987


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


def brent_to_eur_per_litre(brent_usd, usd_per_eur):
    """Convert daily Brent prices from USD per barrel to EUR per litre.

    Each price is converted with the exchange rate of the same day.
    Days that have only a Brent price or only an exchange rate
    (the two series have different holiday calendars) are dropped.

    Parameters
    ----------
    brent_usd : pandas.Series
        Daily Brent price in USD per barrel, indexed by date.
    usd_per_eur : pandas.Series
        Daily exchange rate in USD per 1 EUR, indexed by date.

    Returns
    -------
    pandas.Series
        Daily Brent price in EUR per litre ("brent_eur_per_l").
    """
    # Keep only the days that have both a Brent price and an exchange rate
    common_days = brent_usd.index.intersection(usd_per_eur.index)

    brent_eur = brent_usd.loc[common_days] / usd_per_eur.loc[common_days] / BARREL_IN_LITRES
    brent_eur = brent_eur.rename("brent_eur_per_l")
    return brent_eur


def weekly_mean_before_monday(daily):
    """Average a daily series over the week before each Monday.

    The value for Monday D is the mean of all days from the previous
    Monday (D - 7 days) up to Sunday (D - 1 day). For trading data this
    means the trading days Monday to Friday of the previous week.

    Parameters
    ----------
    daily : pandas.Series
        Daily values indexed by date.

    Returns
    -------
    pandas.Series
        Weekly values indexed by Monday dates.
    """
    weekly = daily.resample("W-MON", closed="left", label="right").mean()
    weekly.index.name = "date"
    return weekly


def merge_oil_and_fuel(oil_weekly, fuel_weekly, warm_up_weeks=52):
    """Combine weekly oil and fuel prices into one table.

    The table starts `warm_up_weeks` before the first fuel price, so that
    lagged oil price changes are available from the very first fuel week.
    In these warm-up weeks the fuel columns are empty (NaN).

    Parameters
    ----------
    oil_weekly : pandas.Series
        Weekly oil price indexed by Monday dates.
    fuel_weekly : pandas.DataFrame
        Weekly fuel prices indexed by Monday dates.
    warm_up_weeks : int, default 52
        Number of weeks of oil history to keep before the first fuel price.

    Returns
    -------
    pandas.DataFrame
        One row per Monday: the oil column followed by the fuel columns.
    """
    start_date = fuel_weekly.index.min() - pd.Timedelta(weeks=warm_up_weeks)
    end_date = fuel_weekly.index.max()

    # Left join: keep every oil week, add fuel prices where they exist
    weekly = oil_weekly.to_frame().join(fuel_weekly, how="left")
    weekly = weekly.loc[start_date:end_date]
    return weekly


def find_isolated_spikes(prices, min_jump=0.05, max_neighbour_gap=0.02):
    """Find weekly prices that look like data entry errors (isolated one-week spikes).

    A price is flagged when it differs by more than `min_jump` from both the
    previous and the next week, in the same direction, while the previous and
    the next week are within `max_neighbour_gap` of each other. A real market
    move does not jump for one week and then return to the old level.

    Parameters
    ----------
    prices : pandas.DataFrame
        Weekly prices on a full weekly calendar, one column per fuel.
    min_jump : float, default 0.05
        Minimum relative difference from each neighbour (0.05 = 5%).
    max_neighbour_gap : float, default 0.02
        Maximum relative difference between the two neighbours (0.02 = 2%).

    Returns
    -------
    pandas.DataFrame
        Same shape as `prices`: True where a price is flagged, otherwise False.
    """
    previous = prices.shift(1)    # the price one week earlier
    following = prices.shift(-1)  # the price one week later

    jump_from_previous = (prices - previous) / previous
    jump_to_following = (prices - following) / following
    neighbour_gap = (following - previous).abs() / previous

    is_spike = ((jump_from_previous.abs() > min_jump)
                & (jump_to_following.abs() > min_jump)
                & (jump_from_previous * jump_to_following > 0)  # same sign: up-down or down-up
                & (neighbour_gap < max_neighbour_gap))
    return is_spike
