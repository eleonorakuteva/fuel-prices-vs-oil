"""Helper functions for the pass-through regressions."""

import pandas as pd
import statsmodels.api as sm


def asymmetric_lags(oil_change, k):
    """Split weekly oil price changes into increases and decreases, with lags 0 to k.

    Parameters
    ----------
    oil_change : pandas.Series
        Weekly oil price changes indexed by Monday dates.
    k : int
        Largest lag in weeks.

    Returns
    -------
    pandas.DataFrame
        Columns "oil_up_0" ... "oil_up_k" (increases, max(change, 0)) and
        "oil_down_0" ... "oil_down_k" (decreases, min(change, 0)). Column
        "oil_up_i" holds the increase of week t - i in row t.
    """
    increases = oil_change.clip(lower=0)  # negative changes become 0
    decreases = oil_change.clip(upper=0)  # positive changes become 0

    columns = {}
    for i in range(k + 1):
        columns[f"oil_up_{i}"] = increases.shift(i)
    for i in range(k + 1):
        columns[f"oil_down_{i}"] = decreases.shift(i)
    return pd.DataFrame(columns)


def fit_asymmetric_model(fuel_change, oil_change, k, weeks):
    """Estimate the asymmetric pass-through model of Section 1.3 by OLS.

    Parameters
    ----------
    fuel_change : pandas.Series
        Weekly fuel price changes indexed by Monday dates.
    oil_change : pandas.Series
        Weekly oil price changes indexed by Monday dates (including the
        warm-up weeks, so that the lags exist for every week in `weeks`).
    k : int
        Largest lag in weeks.
    weeks : pandas.Index
        The weeks used for the estimation. Passing the same weeks for every
        k keeps the models comparable.

    Returns
    -------
    statsmodels.regression.linear_model.RegressionResults
        The fitted model (ordinary standard errors).
    """
    regressors = sm.add_constant(asymmetric_lags(oil_change, k).loc[weeks])
    return sm.OLS(fuel_change.loc[weeks], regressors).fit()
