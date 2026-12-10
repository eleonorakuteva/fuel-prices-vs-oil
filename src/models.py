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


def newey_west_lags(n):
    """Rule-of-thumb maximum lag for HAC standard errors (Newey and West, 1994).

    Parameters
    ----------
    n : int
        Number of observations.

    Returns
    -------
    int
        floor(4 * (n / 100) ** (2 / 9)).
    """
    return int(4 * (n / 100) ** (2 / 9))


def fit_asymmetric_model(fuel_change, oil_change, k, weeks, hac_lags=None):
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
    hac_lags : int or None, default None
        None gives ordinary standard errors. A number gives Newey-West (HAC)
        standard errors that allow for changing variance and for
        autocorrelation up to this many weeks. The coefficients are the same
        in both cases.

    Returns
    -------
    statsmodels.regression.linear_model.RegressionResults
        The fitted model.
    """
    regressors = sm.add_constant(asymmetric_lags(oil_change, k).loc[weeks])
    model = sm.OLS(fuel_change.loc[weeks], regressors)

    if hac_lags is None:
        return model.fit()
    return model.fit(cov_type="HAC", cov_kwds={"maxlags": hac_lags})


def test_symmetry(result, k):
    """Wald test of H0: the sum of the beta_up equals the sum of the beta_down.

    Parameters
    ----------
    result : statsmodels.regression.linear_model.RegressionResults
        A model fitted with `fit_asymmetric_model`.
    k : int
        Largest lag in weeks used in that model.

    Returns
    -------
    dict
        "sum_up" and "sum_down" (cumulative pass-through after k weeks),
        "difference" (sum_up - sum_down), "std_error" of the difference,
        "ci_low" and "ci_high" (95% confidence interval of the difference),
        "wald_statistic" and "p_value" of the two-sided test.
    """
    up_columns = [f"oil_up_{i}" for i in range(k + 1)]
    down_columns = [f"oil_down_{i}" for i in range(k + 1)]

    # The hypothesis as text, e.g. "oil_up_0 + oil_up_1 - oil_down_0 - oil_down_1 = 0"
    hypothesis = " + ".join(up_columns) + " - " + " - ".join(down_columns) + " = 0"

    difference = result.t_test(hypothesis)  # estimate and standard error of the difference
    wald = result.wald_test(hypothesis, scalar=True)
    ci_low, ci_high = difference.conf_int(alpha=0.05)[0]  # 95% confidence interval for the difference

    return {
        "sum_up": result.params[up_columns].sum(),
        "sum_down": result.params[down_columns].sum(),
        "difference": float(difference.effect[0]),
        "std_error": float(difference.sd[0, 0]),
        "ci_low": float(ci_low),
        "ci_high": float(ci_high),
        "wald_statistic": float(wald.statistic),
        "p_value": float(wald.pvalue),
    }


def cumulative_response(result, k):
    """Cumulative pass-through of oil price increases and decreases, week by week.

    For every horizon h = 0, ..., k the cumulative pass-through is the sum of
    the coefficients of lags 0 to h. Each sum and the difference between the
    two sums get a 95% confidence interval and a p-value (two-sided test of
    "the sum equals zero" or "the difference equals zero").

    Parameters
    ----------
    result : statsmodels.regression.linear_model.RegressionResults
        A model fitted with `fit_asymmetric_model`.
    k : int
        Largest lag in weeks used in that model.

    Returns
    -------
    pandas.DataFrame
        One row per horizon h (index). For each of "up", "down" and
        "difference": the estimate and the columns "<name>_low" and
        "<name>_high" of its confidence interval; plus "difference_p_value".
    """
    rows = []
    for h in range(k + 1):
        up = " + ".join(f"oil_up_{i}" for i in range(h + 1))
        down = " + ".join(f"oil_down_{i}" for i in range(h + 1))
        tests = {
            "up": result.t_test(f"{up} = 0"),
            "down": result.t_test(f"{down} = 0"),
            "difference": result.t_test(f"{up} - ({down}) = 0"),
        }

        row = {"h": h}
        for name, test in tests.items():
            low, high = test.conf_int(alpha=0.05)[0]
            row[name] = float(test.effect[0])
            row[f"{name}_low"] = float(low)
            row[f"{name}_high"] = float(high)
        row["difference_p_value"] = float(tests["difference"].pvalue)
        rows.append(row)
    return pd.DataFrame(rows).set_index("h")


def summarise_model(fuel_change, oil_change, k, weeks):
    """Fit the main model and collect the results compared in the robustness checks.

    The model is fitted with HAC standard errors (lag from `newey_west_lags`),
    then tested with `test_symmetry` and `cumulative_response`.

    Parameters
    ----------
    fuel_change, oil_change, k, weeks
        As in `fit_asymmetric_model`.

    Returns
    -------
    dict
        "k", "weeks", "sum_up", "sum_down", "difference", "ci_low", "ci_high",
        "p_value" (Wald test of Section 8.2) and the p-values of the speed
        difference at horizons 0 and 1 (Section 8.3).
    """
    result = fit_asymmetric_model(fuel_change, oil_change, k, weeks,
                                  hac_lags=newey_west_lags(len(weeks)))
    test = test_symmetry(result, k)
    response = cumulative_response(result, k)
    return {
        "k": k,
        "weeks": int(result.nobs),
        "sum_up": test["sum_up"],
        "sum_down": test["sum_down"],
        "difference": test["difference"],
        "ci_low": test["ci_low"],
        "ci_high": test["ci_high"],
        "p_value": test["p_value"],
        "speed p (h = 0)": response.loc[0, "difference_p_value"],
        "speed p (h = 1)": response.loc[1, "difference_p_value"],
    }
