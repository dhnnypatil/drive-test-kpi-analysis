"""Drive-test KPI analysis: RSRP, SINR and DL throughput, with coverage-gap flags.

Run:  python get_data.py   (once, downloads the logs into data/raw/)
      python analyse.py    (writes tables to outputs/ and charts to outputs/figures/)

Pipeline
  1. Load every drive log and clean it.
  2. Classify each sample's RSRP and SINR against common industry bands.
  3. Summarise the KPIs (overall, per technology, per drive).
  4. Grid the route into 100 m x 100 m bins and flag
       - coverage holes      (weak signal),
       - poor-quality zones  (signal is fine but SINR is low: interference),
       - low-throughput zones.
  5. Plot the coverage map and the RSRP / SINR / throughput relationships.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to files, no screen needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
RAW_DIR = ROOT / "data" / "raw"
OUT_DIR = ROOT / "outputs"
FIG_DIR = OUT_DIR / "figures"

# ---------------------------------------------------------------------------
# Thresholds. These are the bands commonly used in LTE drive-test reports.
# Operators tune their own, so treat them as a sensible starting point.
# ---------------------------------------------------------------------------
RSRP_BANDS = [  # (lower bound in dBm, label); a sample takes the first band it meets
    (-80, "Excellent"),   # >= -80 dBm
    (-90, "Good"),        # -90 to -80
    (-100, "Fair"),       # -100 to -90
    (-110, "Poor"),       # -110 to -100
    (-999, "Very poor"),  # < -110 dBm
]
SINR_BANDS = [  # (lower bound in dB, label)
    (20, "Excellent"),  # >= 20 dB
    (13, "Good"),       # 13 to 20
    (0, "Fair"),        # 0 to 13
    (-999, "Poor"),     # < 0 dB: more interference + noise than wanted signal
]

COVERAGE_HOLE_RSRP = -110   # dBm: median RSRP below this means a coverage hole
GOOD_ENOUGH_RSRP = -100     # dBm: signal level that should normally be usable
POOR_SINR = 0               # dB: median SINR below this means a quality problem
LOW_THROUGHPUT_MBPS = 5     # Mbps: median DL throughput below this is "low"
BIN_SIZE_M = 100            # grid size for the spatial analysis
MIN_SAMPLES_PER_BIN = 5     # ignore bins with too few samples to trust

BAND_COLOURS = {
    "Excellent": "#1a9850",
    "Good": "#91cf60",
    "Fair": "#fee08b",
    "Poor": "#fc8d59",
    "Very poor": "#d73027",
}


# ---------------------------------------------------------------------------
# 1. Load and clean
# ---------------------------------------------------------------------------
def load_logs(raw_dir: Path) -> pd.DataFrame:
    """Read every CSV in raw_dir into one table, with a drive_id column."""
    frames = []
    for path in sorted(raw_dir.glob("*.csv")):
        df = pd.read_csv(path, na_values=["-"])  # the logger writes "-" for "no value"
        df["drive_id"] = path.stem
        frames.append(df)
    if not frames:
        raise SystemExit(f"No CSV files in {raw_dir}. Run `python get_data.py` first.")
    return pd.concat(frames, ignore_index=True)


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Keep valid LTE / 5G samples from active downloads. Returns data + a log of what was dropped."""
    log = {"raw_samples": len(df)}

    # The logger sometimes writes two rows for the same second. Keep one row per second,
    # with the throughput averaged over the rows of that second.
    keys = ["drive_id", "Timestamp"]
    df["DL_bitrate"] = df.groupby(keys)["DL_bitrate"].transform("mean")
    df = df.drop_duplicates(subset=keys, keep="last")
    log["after_one_row_per_second"] = len(df)

    # RSRP and SINR are LTE/NR measurements. 3G samples (HSPA+, UMTS) report other metrics.
    df = df[df["NetworkMode"].isin(["LTE", "5G"])]
    log["after_keeping_LTE_and_5G"] = len(df)

    # Only samples taken while the download was running ("D") have a meaningful throughput.
    df = df[df["State"] == "D"]
    log["after_keeping_active_download"] = len(df)

    # Physically valid ranges. -200 dBm etc. are logger placeholders, not measurements.
    df = df[df["RSRP"].between(-140, -44)]
    df = df[df["SNR"].between(-20, 40)]
    df = df[df["Latitude"].notna() & df["Longitude"].notna()]
    log["after_range_checks"] = len(df)

    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["Timestamp"], format="%Y.%m.%d_%H.%M.%S")
    df["dl_mbps"] = df["DL_bitrate"] / 1000  # logger reports kbps
    df = df.rename(columns={"SNR": "SINR"})
    # In 5G NSA mode the phone stays anchored on LTE; RSRP here is the LTE anchor cell.
    df["tech"] = df["NetworkMode"].map({"LTE": "LTE", "5G": "5G NSA"})
    return df, log


# ---------------------------------------------------------------------------
# 2. Classify
# ---------------------------------------------------------------------------
def classify(value: float, bands: list) -> str:
    for lower, label in bands:
        if value >= lower:
            return label
    return bands[-1][1]


def add_classes(df: pd.DataFrame) -> pd.DataFrame:
    df["rsrp_class"] = df["RSRP"].apply(classify, bands=RSRP_BANDS)
    df["sinr_class"] = df["SINR"].apply(classify, bands=SINR_BANDS)
    return df


# ---------------------------------------------------------------------------
# 3. KPI summaries
# ---------------------------------------------------------------------------
def kpi_summary(df: pd.DataFrame, by: str | None = None) -> pd.DataFrame:
    """Mean / percentiles of the three KPIs, optionally grouped."""
    def summarise(g):
        return pd.Series({
            "samples": len(g),
            "rsrp_mean_dbm": g["RSRP"].mean(),
            "rsrp_p10_dbm": g["RSRP"].quantile(0.10),
            "sinr_mean_db": g["SINR"].mean(),
            "sinr_p10_db": g["SINR"].quantile(0.10),
            "dl_mean_mbps": g["dl_mbps"].mean(),
            "dl_median_mbps": g["dl_mbps"].median(),
            "dl_p10_mbps": g["dl_mbps"].quantile(0.10),
            "pct_rsrp_below_-110": (g["RSRP"] < COVERAGE_HOLE_RSRP).mean() * 100,
            "pct_sinr_below_0": (g["SINR"] < POOR_SINR).mean() * 100,
            "pct_dl_below_5mbps": (g["dl_mbps"] < LOW_THROUGHPUT_MBPS).mean() * 100,
        })
    if by is None:
        return summarise(df).to_frame("all").T.round(1)
    return df.groupby(by).apply(summarise, include_groups=False).round(1)


def class_share(df: pd.DataFrame, column: str, bands: list) -> pd.Series:
    order = [label for _, label in bands]
    return (df[column].value_counts(normalize=True) * 100).reindex(order, fill_value=0).round(1)


# ---------------------------------------------------------------------------
# 4. Spatial bins and gap flags
# ---------------------------------------------------------------------------
def add_grid(df: pd.DataFrame) -> pd.DataFrame:
    """Turn lat/lon into metres (good enough over a city) and give each sample a bin."""
    lat0 = df["Latitude"].mean()
    metres_per_deg_lat = 111_320
    metres_per_deg_lon = 111_320 * np.cos(np.radians(lat0))
    df["x_m"] = (df["Longitude"] - df["Longitude"].min()) * metres_per_deg_lon
    df["y_m"] = (df["Latitude"] - df["Latitude"].min()) * metres_per_deg_lat
    df["bin_x"] = (df["x_m"] // BIN_SIZE_M).astype(int)
    df["bin_y"] = (df["y_m"] // BIN_SIZE_M).astype(int)
    return df


def flag_bins(df: pd.DataFrame) -> pd.DataFrame:
    bins = (
        df.groupby(["bin_x", "bin_y"])
        .agg(
            samples=("RSRP", "size"),
            drives=("drive_id", "nunique"),
            lat=("Latitude", "mean"),
            lon=("Longitude", "mean"),
            rsrp_median=("RSRP", "median"),
            sinr_median=("SINR", "median"),
            dl_median_mbps=("dl_mbps", "median"),
            share_5g=("tech", lambda t: (t == "5G NSA").mean()),
        )
        .reset_index()
    )
    bins = bins[bins["samples"] >= MIN_SAMPLES_PER_BIN].copy()

    bins["coverage_hole"] = bins["rsrp_median"] < COVERAGE_HOLE_RSRP
    # Quality problem: the signal is strong enough, yet SINR is poor, so the cause is
    # interference (overlapping cells / pilot pollution), not distance from the site.
    bins["poor_quality"] = (bins["rsrp_median"] >= GOOD_ENOUGH_RSRP) & (bins["sinr_median"] < POOR_SINR)
    bins["low_throughput"] = bins["dl_median_mbps"] < LOW_THROUGHPUT_MBPS

    def likely_cause(row):
        if row.coverage_hole:
            return "weak coverage"
        if row.poor_quality:
            return "interference"
        if row.low_throughput and row.sinr_median < 5:
            return "marginal SINR"
        if row.low_throughput:
            return "other (load / scheduling / backhaul)"
        return ""

    bins["likely_cause"] = bins.apply(likely_cause, axis=1)
    bins["flagged"] = bins[["coverage_hole", "poor_quality", "low_throughput"]].any(axis=1)
    return bins.round({"lat": 6, "lon": 6, "rsrp_median": 1, "sinr_median": 1,
                       "dl_median_mbps": 1, "share_5g": 2})


# ---------------------------------------------------------------------------
# 5. Charts
# ---------------------------------------------------------------------------
def plot_coverage_map(df, bins):
    fig, axes = plt.subplots(1, 2, figsize=(14, 6), sharex=True, sharey=True)

    ax = axes[0]
    for _, label in RSRP_BANDS[::-1]:  # draw the worst last so it sits on top
        part = df[df["rsrp_class"] == label]
        ax.scatter(part["x_m"] / 1000, part["y_m"] / 1000, s=3, c=BAND_COLOURS[label],
                   label=f"{label} ({len(part)})")
    ax.set_title("RSRP class per sample")
    ax.legend(markerscale=4, fontsize=8, loc="upper left")

    ax = axes[1]
    ax.scatter(df["x_m"] / 1000, df["y_m"] / 1000, s=2, c="#cccccc", label="route")
    centre = lambda b: ((b["bin_x"] + 0.5) * BIN_SIZE_M / 1000, (b["bin_y"] + 0.5) * BIN_SIZE_M / 1000)
    styles = [("low_throughput", "#4575b4", "s", "Low throughput (< 5 Mbps)"),
              ("poor_quality", "#fc8d59", "^", "Poor quality (SINR < 0 dB, RSRP ok)"),
              ("coverage_hole", "#d73027", "X", "Coverage hole (RSRP < -110 dBm)")]
    for col, colour, marker, label in styles:
        part = bins[bins[col]]
        x, y = centre(part)
        ax.scatter(x, y, s=45, c=colour, marker=marker, edgecolor="black", linewidth=0.4,
                   label=f"{label}: {len(part)} bins")
    ax.set_title(f"Flagged {BIN_SIZE_M} m bins")
    ax.legend(fontsize=8, loc="upper left")

    for ax in axes:
        ax.set_xlabel("km east")
        ax.set_aspect("equal")
    axes[0].set_ylabel("km north")
    fig.suptitle(f"Drive-test coverage map, Cork (Ireland), {df['drive_id'].nunique()} drives")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "coverage_map.png", dpi=150)
    plt.close(fig)


def plot_distributions(df):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4))
    axes[0].hist(df["RSRP"], bins=np.arange(-120, -44, 2), color="#4575b4")  # values are whole dB
    axes[0].axvline(COVERAGE_HOLE_RSRP, color="red", ls="--", label="-110 dBm")
    axes[0].set(xlabel="RSRP (dBm)", ylabel="samples", title="RSRP distribution")
    axes[1].hist(df["SINR"], bins=np.arange(-20, 41, 1), color="#4575b4")
    axes[1].axvline(POOR_SINR, color="red", ls="--", label="0 dB")
    axes[1].set(xlabel="SINR (dB)", title="SINR distribution")
    for tech, colour in [("LTE", "#fc8d59"), ("5G NSA", "#4575b4")]:
        x = np.sort(df.loc[df["tech"] == tech, "dl_mbps"])
        axes[2].plot(x, np.arange(1, len(x) + 1) / len(x), label=tech, color=colour)
    axes[2].axvline(LOW_THROUGHPUT_MBPS, color="red", ls="--", label="5 Mbps")
    axes[2].set(xscale="log", xlabel="DL throughput (Mbps, log scale)", ylabel="share of samples",
                title="DL throughput CDF")
    axes[2].set_xlim(left=0.1)
    for ax in axes:
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "kpi_distributions.png", dpi=150)
    plt.close(fig)


def plot_relationships(df):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))

    axes[0].scatter(df["RSRP"], df["SINR"], s=2, alpha=0.3)
    axes[0].set(xlabel="RSRP (dBm)", ylabel="SINR (dB)", title="RSRP vs SINR")

    sc = axes[1].scatter(df["SINR"], df["dl_mbps"], s=2, alpha=0.4, c=df["RSRP"], cmap="viridis")
    axes[1].set(xlabel="SINR (dB)", ylabel="DL throughput (Mbps)", yscale="symlog",
                title="SINR vs throughput (colour = RSRP)")
    fig.colorbar(sc, ax=axes[1], label="RSRP (dBm)")

    # Median throughput per 2 dB SINR step, split by technology: the clearest single view.
    sinr_step = (df["SINR"] // 2) * 2
    med = df.groupby([sinr_step, "tech"])["dl_mbps"].median().unstack()
    counts = df.groupby([sinr_step, "tech"]).size().unstack()
    med = med.where(counts >= 30)  # hide steps with too few samples
    for tech, colour in [("LTE", "#fc8d59"), ("5G NSA", "#4575b4")]:
        if tech in med:
            axes[2].plot(med.index, med[tech], marker="o", ms=3, label=tech, color=colour)
    axes[2].set(xlabel="SINR (dB, 2 dB steps)", ylabel="median DL throughput (Mbps)",
                title="Median throughput vs SINR")
    axes[2].legend()

    fig.tight_layout()
    fig.savefig(FIG_DIR / "kpi_relationships.png", dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    df, log = clean(load_logs(RAW_DIR))
    df = add_grid(add_classes(df))
    bins = flag_bins(df)

    overall = kpi_summary(df)
    by_tech = kpi_summary(df, by="tech")
    by_drive = kpi_summary(df, by="drive_id")
    rsrp_share = class_share(df, "rsrp_class", RSRP_BANDS)
    sinr_share = class_share(df, "sinr_class", SINR_BANDS)
    corr = df[["RSRP", "SINR", "dl_mbps"]].corr(method="spearman").round(2)

    pd.concat([overall, by_tech]).to_csv(OUT_DIR / "kpi_summary.csv")
    by_drive.to_csv(OUT_DIR / "kpi_by_drive.csv")
    flagged = bins[bins["flagged"]].sort_values(["coverage_hole", "poor_quality", "dl_median_mbps"],
                                                ascending=[False, False, True])
    flagged.to_csv(OUT_DIR / "flagged_bins.csv", index=False)

    plot_coverage_map(df, bins)
    plot_distributions(df)
    plot_relationships(df)

    # Short text report, printed and saved.
    lines = [
        "# Results",
        "",
        "## Cleaning",
        *[f"- {k.replace('_', ' ')}: {v}" for k, v in log.items()],
        f"- drives: {df['drive_id'].nunique()}, serving cells seen: {df['CellID'].nunique()}",
        "",
        "## KPI summary (overall and by technology)",
        pd.concat([overall, by_tech]).T.to_markdown(),
        "",
        "## RSRP class share (% of samples)",
        rsrp_share.to_frame("%").to_markdown(),
        "",
        "## SINR class share (% of samples)",
        sinr_share.to_frame("%").to_markdown(),
        "",
        "## Spearman correlation",
        corr.to_markdown(),
        "",
        f"## Spatial bins ({BIN_SIZE_M} m, at least {MIN_SAMPLES_PER_BIN} samples)",
        f"- bins analysed: {len(bins)}",
        f"- coverage holes: {bins['coverage_hole'].sum()}",
        f"- poor-quality (interference) bins: {bins['poor_quality'].sum()}",
        f"- low-throughput bins: {bins['low_throughput'].sum()}",
        f"- any flag: {bins['flagged'].sum()} ({bins['flagged'].mean() * 100:.1f}% of bins)",
        "",
        "Likely cause in flagged bins:",
        bins.loc[bins["flagged"], "likely_cause"].value_counts().to_frame("bins").to_markdown(),
        "",
        "## Worst 10 flagged bins",
        flagged.head(10)[["lat", "lon", "samples", "drives", "rsrp_median", "sinr_median",
                          "dl_median_mbps", "likely_cause"]].to_markdown(index=False),
    ]
    report = "\n".join(lines)
    (OUT_DIR / "results.md").write_text(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
