"""TRAI MySpeed analysis: crowdsourced mobile speed tests from India.

Run:  python get_data.py         (once, downloads the monthly files into data/raw/india/)
      python india_myspeed.py    (writes tables to outputs/ and charts to outputs/figures/)

Pipeline
  1. Load the monthly files; keep 4G/5G download tests with a valid signal strength.
  2. Median speed and signal per operator, technology, circle and circle/operator pair.
  3. Classify signal strength into the same bands as analyse.py (indicative only: MySpeed
     does not say whether its value is RSRP or RSSI).
  4. Flag weak circle/operator pairs.
  5. Plot the speed heatmap, speed vs signal band, and 4G vs 5G if the data has 5G.
"""

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import LogNorm

# Same bands, helpers and folders as the Cork analysis, so the two cannot drift apart.
from analyse import FIG_DIR, OUT_DIR, RAW_DIR, RSRP_BANDS, class_share, classify

INDIA_DIR = RAW_DIR / "india"

MONTHS_TO_USE = 3            # the most recent files in INDIA_DIR
TECHNOLOGIES = ["4G", "5G"]
MIN_TESTS = 100              # drop groups with fewer tests than this
SLOW_QUANTILE = 0.20         # weak if the median speed is in the bottom 20% of pairs ...
WEAK_SIGNAL_DBM = -100       # ... or the median signal is below this
SUSPECT_SIGNAL_DBM = -90     # far too common for Jio, probably a placeholder (see README)

COLUMNS = ["operator", "technology", "test_type", "speed_kbps", "signal_dbm", "circle"]
OPERATOR_NAMES = {"JIO": "Jio", "AIRTEL": "Airtel", "Vi India": "Vi", "CELLONE": "BSNL"}
OPERATOR_COLOURS = {"Jio": "#257de0", "Airtel": "#f47230", "Vi": "#00b894", "BSNL": "#f2a600"}


# ---------------------------------------------------------------------------
# 1. Load and clean
# ---------------------------------------------------------------------------
def load_month(path) -> pd.DataFrame:
    """Read one monthly file. Older files have no header row, newer ones do."""
    with open(path) as f:
        first_row = f.readline().strip().split(",")
    has_header = not {"download", "upload"} & set(first_row)  # a data row holds one of these
    df = pd.read_csv(path, header=0 if has_header else None, names=COLUMNS, na_values=["na", "NA"])
    df["month"] = path.stem
    return df


def load_india() -> pd.DataFrame:
    paths = sorted(INDIA_DIR.glob("*.csv"))[-MONTHS_TO_USE:]  # named YYYY-MM, so they sort by date
    if not paths:
        raise SystemExit(f"No CSV files in {INDIA_DIR}. Run `python get_data.py` first.")
    return pd.concat([load_month(p) for p in paths], ignore_index=True)


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    log = {"months": ", ".join(df["month"].unique()), "raw rows": len(df)}
    df = df[df["test_type"] == "download"]
    log["download tests"] = len(df)
    df = df[df["technology"].isin(TECHNOLOGIES)]
    log["on 4G/5G"] = len(df)
    df = df[df["signal_dbm"].between(-140, -44)]  # same range check as analyse.py; also drops "na"
    log["with a valid signal strength"] = len(df)

    df = df.copy()
    df["speed_mbps"] = df["speed_kbps"] / 1000
    df["operator"] = df["operator"].replace(OPERATOR_NAMES)
    df["signal_class"] = df["signal_dbm"].apply(classify, bands=RSRP_BANDS)
    log["of which have a circle"] = int(df["circle"].notna().sum())
    return df, log


# ---------------------------------------------------------------------------
# 2. Medians per group
# ---------------------------------------------------------------------------
def medians(df: pd.DataFrame, by) -> pd.DataFrame:
    """Test count, median speed and median signal per group; small groups are dropped.
    Tests without a circle are left out automatically when grouping by circle."""
    table = df.groupby(by).agg(
        tests=("speed_mbps", "size"),
        median_speed_mbps=("speed_mbps", "median"),
        median_signal_dbm=("signal_dbm", "median"),
    )
    table = table[table["tests"] >= MIN_TESTS]
    return table.round(1).sort_values("median_speed_mbps", ascending=False)


# ---------------------------------------------------------------------------
# 4. Weak circles
# ---------------------------------------------------------------------------
def flag_weak(pairs: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    pairs = pairs.copy()
    slow_limit = pairs["median_speed_mbps"].quantile(SLOW_QUANTILE)
    pairs["slow"] = pairs["median_speed_mbps"] <= slow_limit
    pairs["weak_signal"] = pairs["median_signal_dbm"] < WEAK_SIGNAL_DBM
    pairs["flagged"] = pairs["slow"] | pairs["weak_signal"]
    return pairs, slow_limit


# ---------------------------------------------------------------------------
# 5. Charts
# ---------------------------------------------------------------------------
def plot_heatmap(pairs):
    speed = pairs["median_speed_mbps"].unstack("operator")
    speed = speed[[o for o in OPERATOR_COLOURS if o in speed]]

    fig, ax = plt.subplots(figsize=(7, 9))
    ax.set_facecolor("#eeeeee")  # shows through where there are too few tests
    # Log colour scale: speeds differ by ratios, and a few fast cells would wash out the rest.
    norm = LogNorm(speed.min().min(), speed.max().max())
    image = ax.imshow(speed, cmap="Blues", norm=norm, aspect="auto")
    for row in range(speed.shape[0]):
        for col in range(speed.shape[1]):
            value = speed.iat[row, col]
            text = "–" if pd.isna(value) else f"{value:.1f}"
            dark = pd.notna(value) and norm(value) > 0.5
            ax.text(col, row, text, ha="center", va="center", fontsize=9,
                    color="white" if dark else "#333333")
    ax.set_xticks(range(speed.shape[1]), speed.columns)
    ax.set_yticks(range(speed.shape[0]), speed.index)
    ax.set_title(f"Median 4G download speed (Mbps)\n– = fewer than {MIN_TESTS} tests")
    bar = fig.colorbar(image, ax=ax, label="Mbps (log scale)", ticks=[5, 10, 20, 40])
    bar.ax.set_yticklabels(["5", "10", "20", "40"])
    bar.ax.minorticks_off()
    fig.tight_layout()
    fig.savefig(FIG_DIR / "india_speed_heatmap.png", dpi=150)
    plt.close(fig)


def plot_speed_vs_signal(by_band):
    order = [label for _, label in RSRP_BANDS][::-1]  # worst to best, left to right
    fig, ax = plt.subplots(figsize=(8, 5))
    for operator, colour in OPERATOR_COLOURS.items():
        if operator in by_band.index.get_level_values("operator"):
            line = by_band.loc[operator, "median_speed_mbps"].reindex(order)
            ax.plot(order, line, marker="o", lw=2, ms=8, label=operator, color=colour)
    ax.set(xlabel="signal-strength band (indicative: RSRP or RSSI is not specified)",
           ylabel="median download speed (Mbps)", title="Speed vs signal strength, by operator")
    ax.set_ylim(bottom=0)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG_DIR / "india_speed_vs_signal.png", dpi=150)
    plt.close(fig)


def plot_4g_vs_5g(df):
    speed = medians(df, ["operator", "technology"])["median_speed_mbps"].unstack("technology")
    speed.plot.bar(figsize=(8, 5), rot=0, ylabel="median download speed (Mbps)",
                   title="4G vs 5G download speed")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "india_4g_vs_5g.png", dpi=150)
    plt.close()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    df, log = clean(load_india())
    by_operator = medians(df, "operator")
    by_tech = medians(df, "technology")
    by_circle = medians(df, "circle")
    pairs, slow_limit = flag_weak(medians(df, ["circle", "operator"]))
    weak = pairs[pairs["flagged"]].sort_values("median_speed_mbps")

    # Exact -90 dBm values look like a placeholder, so the speed-vs-signal view leaves them out.
    suspect = df["signal_dbm"] == SUSPECT_SIGNAL_DBM
    by_band = medians(df[~suspect], ["operator", "signal_class"])
    check = pd.DataFrame({
        "% of tests at -90 dBm": (suspect.groupby(df["operator"]).mean() * 100).round(1),
        "median Mbps, at -90 dBm": df[suspect].groupby("operator")["speed_mbps"].median().round(1),
        "median Mbps, all": df.groupby("operator")["speed_mbps"].median().round(1),
        "median Mbps, without -90": df[~suspect].groupby("operator")["speed_mbps"].median().round(1),
    })
    # Would the same pairs be flagged without those values?
    pairs_without, _ = flag_weak(medians(df[~suspect], ["circle", "operator"]))
    flags, flags_without = set(weak.index), set(pairs_without.index[pairs_without["flagged"]])
    # Do tests with a circle look like tests without one? If not, circle results are not national.
    has_circle = df["circle"].notna().map({True: "circle known", False: "circle missing"})
    circle_check = df.groupby(["operator", has_circle])["speed_mbps"].median().unstack().round(1)

    by_circle.to_csv(OUT_DIR / "india_by_circle.csv")
    pairs.to_csv(OUT_DIR / "india_by_circle_operator.csv")

    plot_heatmap(pairs)
    plot_speed_vs_signal(by_band)
    has_5g = "5G" in df["technology"].values
    if has_5g:
        plot_4g_vs_5g(df)

    lines = [
        "# Results: India, TRAI MySpeed",
        "",
        "## Cleaning",
        *[f"- {k}: {v}" for k, v in log.items()],
        *([] if has_5g else ["- no 5G tests in these months, so there is no 4G vs 5G chart"]),
        "",
        "## By operator",
        by_operator.to_markdown(),
        "",
        "## By technology",
        by_tech.to_markdown(),
        "",
        "## By circle",
        by_circle.to_markdown(),
        "",
        "## Signal class share (% of tests, indicative bands)",
        class_share(df, "signal_class", RSRP_BANDS).to_frame("%").to_markdown(),
        "",
        "## Median speed by operator and signal band (without exact -90 dBm values)",
        by_band.sort_index().reset_index().to_markdown(index=False),
        "",
        "## Weak circle/operator pairs",
        f"- pairs with at least {MIN_TESTS} tests: {len(pairs)}",
        f"- slow (bottom {SLOW_QUANTILE:.0%}, <= {slow_limit:.1f} Mbps): {pairs['slow'].sum()}",
        f"- weak signal (median < {WEAK_SIGNAL_DBM} dBm): {pairs['weak_signal'].sum()}",
        f"- flagged: {len(weak)}",
        "",
        weak.drop(columns="flagged").reset_index().to_markdown(index=False),
        "",
        "## Data checks",
        check.to_markdown(),
        "",
        f"Weak pairs flagged with and without the -90 dBm values: {len(flags & flags_without)}",
        f"- only with them: {', '.join(' / '.join(p) for p in sorted(flags - flags_without)) or 'none'}",
        f"- only without them: {', '.join(' / '.join(p) for p in sorted(flags_without - flags)) or 'none'}",
        "",
        "Median Mbps for tests with and without a circle:",
        "",
        circle_check.to_markdown(),
    ]
    report = "\n".join(lines)
    (OUT_DIR / "india_results.md").write_text(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
