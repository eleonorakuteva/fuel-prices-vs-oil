"""Helper functions and settings shared by the project plots."""

import matplotlib.dates as mdates
import pandas as pd

# One fixed colour per series, so that a series looks the same in every plot
COLOURS = {
    "brent_eur_per_l": "#257de0",      # blue
    "petrol95_eur_per_l": "#f47230",   # orange
    "diesel_eur_per_l": "#00b894",     # green
}

# Readable names for the legends
LABELS = {
    "brent_eur_per_l": "Brent crude oil",
    "petrol95_eur_per_l": "Petrol 95, pre-tax",
    "diesel_eur_per_l": "Diesel, pre-tax",
}

# Colours and names for the response to oil price increases and decreases
DIRECTION_COLOURS = {"up": "#d63031", "down": "#6c5ce7"}   # red, purple
DIRECTION_LABELS = {"up": "Oil price increases", "down": "Oil price decreases"}

# Major oil market events (approximate periods): (label, start, end)
CRISES = [
    ("Financial\ncrisis", "2008-07-01", "2009-02-28"),
    ("Oil price\ncollapse", "2014-06-01", "2016-02-29"),
    ("COVID-19", "2020-02-15", "2020-06-30"),
    ("War in\nUkraine", "2022-02-24", "2022-12-31"),
]


def shade_crises(ax, show_names=True):
    """Shade the crisis periods in CRISES and optionally write their names at the top.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        A plot with dates on the x-axis.
    show_names : bool, default True
        Whether to write the crisis names (False for the lower panels of a multi-panel figure).
    """
    for name, start, end in CRISES:
        ax.axvspan(pd.Timestamp(start), pd.Timestamp(end), color="0.92", zorder=0)
        if show_names:
            # x in data units (dates), y as a fraction of the plot height (0.98 = near the top)
            ax.text(pd.Timestamp(start), 0.98, name, transform=ax.get_xaxis_transform(),
                    ha="left", va="top", fontsize=8, color="0.4")


def tidy_axes(ax):
    """Apply the common style: no top/right frame, light horizontal grid.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        The plot to style.
    """
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="0.9", linewidth=0.8)
    ax.set_axisbelow(True)  # draw the grid behind the lines


def set_yearly_ticks(ax):
    """Put one labelled tick on the x-axis for every year.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        A plot with dates on the x-axis.
    """
    ax.xaxis.set_major_locator(mdates.YearLocator(1))         # a tick on 1 January of every year
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))  # show only the year, e.g. "2008"
    ax.tick_params(axis="x", labelsize=9)                     # slightly smaller, so all years fit
