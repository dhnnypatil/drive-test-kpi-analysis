# Drive-test KPI analysis: RSRP, SINR and throughput, with coverage-gap flags

A small RF optimisation exercise on real drive-test logs from a commercial LTE / 5G NSA network.
The script cleans the logs, classifies every sample against common RSRP and SINR bands, grids the
route into 100 m bins and flags **coverage holes**, **poor-quality (interference) zones** and
**low-throughput zones**, with a likely cause for each. A shorter [second part](#india-trai-myspeed)
looks at crowdsourced 4G speed tests from India.

![Coverage map](outputs/figures/coverage_map.png)

## Problem

Drive tests are how RF engineers see a network the way a user does. The questions here are the
ones an optimisation engineer asks after a drive:

1. How good is coverage (RSRP) and quality (SINR) along the route?
2. Where are the problem areas, and is each one a **coverage** problem (weak signal) or a
   **quality** problem (strong signal, but too much interference)?
3. How do RSRP and SINR translate into user throughput, on LTE and on 5G NSA?

## Data

- **Source:** D. Raca, D. Leahy, C. J. Sreenan and J. J. Quinlan, *"Beyond Throughput, The Next
  Generation: A 5G Dataset with Channel and Context Metrics"*, ACM MMSys 2020.
  Repository: <https://github.com/uccmisl/5Gdataset>, licensed **GPL-3.0**. The raw logs are not
  copied into this repository; `get_data.py` downloads them from the source.
- **What it is:** logs from the Android app G-NetTrack Pro on a phone attached to a major Irish
  operator, recorded once per second while driving around Cork, Dec 2019 to Feb 2020.
- **Subset used:** the 16 "Download / Driving" traces, where a file download runs throughout the
  drive, so the throughput is a continuous full-buffer measurement.
- **Columns used:** `Latitude`, `Longitude`, `NetworkMode` (LTE / 5G), `RSRP` (dBm), `SNR` (dB,
  used as SINR), `DL_bitrate` (kbps), `State`, `CellID`.

## Method

1. **Cleaning** (`clean()`): keep one row per second (the logger sometimes writes two), keep LTE and
   5G samples only (3G samples do not report RSRP/SINR), keep samples taken while the download
   was running, and drop impossible values (for example the logger's −200 dBm placeholder).
   27,591 raw rows become **20,430 valid samples from 15 drives**.
2. **Classification** against common drive-test bands (operators tune their own):

   | RSRP (dBm) | class | SINR (dB) | class |
   |---|---|---|---|
   | ≥ −80 | Excellent | ≥ 20 | Excellent |
   | −90 to −80 | Good | 13 to 20 | Good |
   | −100 to −90 | Fair | 0 to 13 | Fair |
   | −110 to −100 | Poor | < 0 | Poor |
   | < −110 | Very poor | | |

3. **KPI summaries:** mean, median and 10th percentile of each KPI, overall, per technology and
   per drive.
4. **Spatial flags:** latitude/longitude are converted to metres and grouped into 100 m × 100 m
   bins. Bins with fewer than 5 samples are ignored. Using the median of each bin:
   - **Coverage hole:** RSRP < −110 dBm.
   - **Poor quality:** RSRP ≥ −100 dBm but SINR < 0 dB. The signal is strong enough, so the
     problem is interference (cell overlap / no dominant server), not distance.
   - **Low throughput:** DL < 5 Mbps.
   Each flagged bin gets a likely cause: weak coverage, interference, marginal SINR (0 to 5 dB),
   or "other" (radio is fine, so load, scheduling, backhaul or the server are suspects).
5. **Relationships:** RSRP vs SINR, SINR vs throughput, median throughput per 2 dB SINR step,
   and Spearman correlation (rank-based, so outliers and skewed throughput do not distort it).

## Findings

| KPI | All | LTE | 5G NSA |
|---|---|---|---|
| Samples | 20,430 | 8,066 | 12,364 |
| Mean RSRP (dBm) | −84.4 | −87.2 | −82.6 |
| Samples with RSRP < −110 dBm | 0.9% | 1.4% | 0.5% |
| Mean SINR (dB) | 5.2 | 5.0 | 5.3 |
| Samples with SINR < 0 dB | 27.7% | 25.9% | 28.8% |
| Median DL throughput (Mbps) | 11.0 | 7.3 | 17.3 |
| Samples below 5 Mbps | 25.3% | 35.7% | 18.5% |

- **Coverage is good; quality is the problem.** 67% of samples are Good or Excellent RSRP
  (≥ −90 dBm) and only 1 of 377 bins is a coverage hole. But 28% of samples have SINR below 0 dB,
  and **62 bins have usable signal with negative SINR**. The network along this route is
  interference-limited, not coverage-limited.
- **99 of 377 bins (26%) are flagged.** By likely cause: 62 interference, 25 marginal SINR,
  11 "other" (fair radio but low throughput), 1 weak coverage. The worst repeat offender is a
  bin crossed on 3 drives with 341 samples, median RSRP −94 dBm, SINR −6 dB and 4.4 Mbps
  (see `outputs/flagged_bins.csv`).
- **SINR drives LTE throughput.** LTE median throughput rises from 4.8 Mbps at SINR < 0 dB to
  7.4 Mbps at 0 to 13 dB and 11.5 Mbps at ≥ 13 dB.
- **5G NSA roughly doubles median throughput (17.3 vs 7.3 Mbps)** and is almost flat against the
  logged SINR above about −6 dB (below that it drops sharply). The flat part is expected: in NSA mode the logged RSRP/SINR belong to the LTE anchor cell,
  while most of the data rides on the NR carrier, so LTE radio quality is a weak predictor of 5G
  throughput.
- **Correlations are moderate.** Spearman RSRP–throughput 0.29, SINR–throughput 0.17,
  RSRP–SINR 0.44. Throughput also depends on cell load, scheduling and the server, which a
  phone log cannot see.

### What an optimisation engineer would do next

- For the interference bins: check the dominant server and the number of cells within a few dB of
  it (needs neighbour-cell measurements), then look at antenna tilt / azimuth, PCI and neighbour
  planning.
- For the "other" low-throughput bins: pull cell-side counters (PRB utilisation, active users,
  CQI distribution) for the serving cells to separate load from radio problems.
- For the one coverage hole: confirm on a repeat drive, then consider a tilt change or a new site.

![KPI distributions](outputs/figures/kpi_distributions.png)
![KPI relationships](outputs/figures/kpi_relationships.png)

## Limitations

- A phone app is not a calibrated drive-test tool (TEMS, NEMO, XCAL). The `SNR` field is the
  phone's own reported value, used here as a SINR proxy.
- For 5G NSA samples, RSRP and SINR are the LTE anchor's. The NR measurements in the logs
  (`NRxRSRP`) are incomplete and are not used.
- No site locations or antenna data, so overshooting cells and distance-to-site cannot be checked.
- Thresholds are generic textbook bands, not this operator's targets.
- The data is from 2019–2020; the network has changed since.

## India: TRAI MySpeed

A second, separate look at mobile performance: crowdsourced speed tests from India, published by the
regulator TRAI (`india_myspeed.py`).

**Data.** The three most recent monthly files still publicly available: **March to May 2022**. TRAI's
site no longer serves the monthly CSVs, so `get_data.py` fetches the Internet Archive's copies of
TRAI's own files. After keeping 4G download tests with a valid signal strength, 895,610 tests remain.
These months are before India's 5G launch (October 2022), so there is no 4G vs 5G comparison.

**Method.** Median speed and signal per operator, technology and circle (licence area), ignoring
groups with fewer than 100 tests. A circle/operator pair is flagged as weak if its median speed is in
the bottom 20% of pairs or its median signal is below −100 dBm. Signal strength uses the same bands as
the Cork analysis, but **MySpeed does not say whether its value is RSRP or RSSI, so the bands are only
indicative**.

| Operator | Tests | Median DL (Mbps) | Median signal (dBm) | Median DL without the −90 dBm values* |
|---|---|---|---|---|
| Jio | 513,767 | 15.6 | −92 | 13.0 |
| Vi | 114,593 | 13.6 | −98 | 13.5 |
| Airtel | 263,705 | 10.4 | −97 | 10.3 |
| BSNL | 3,545 | 2.6 | −92 | 2.5 |

\* 15% of Jio's tests report exactly −90 dBm, against 2 to 4% for the other operators, and their median
speed is 58 Mbps. This looks like a placeholder rather than a measurement. The tests stay in the
tables but are left out of the speed vs signal chart.

- **Speed rises with signal strength.** From the "very poor" to the "excellent" band the median goes
  from 5.7 to 22.8 Mbps on Jio, 5.5 to 16.2 on Airtel and 7.7 to 21.0 on Vi.
- **Jio's lead over Vi is not robust.** It disappears once the suspect −90 dBm values are removed.
- **18 of 76 circle/operator pairs are flagged:** 16 for low speed and 4 for weak signal, with 2
  (Airtel in Assam and in Kerala) flagged for both. Most slow pairs have a usable median signal, so
  signal strength alone does not explain them; this data cannot show whether the cause is load,
  spectrum or interference. 17 of the 18 are still flagged without the −90 dBm values.
- **Kerala has the weakest signal:** the median is below −100 dBm for both Airtel and Vi.

![Median speed by operator and circle](outputs/figures/india_speed_heatmap.png)
![Speed vs signal band](outputs/figures/india_speed_vs_signal.png)

**Limitations**

- **Crowdsourced:** users choose when and where to test, and one user can run many tests. The files
  have no user ID or timestamp, so repeats cannot be removed.
- **No location** below circle level, and only 34% of the tests have a circle. For Jio those tests
  are much faster than the rest (median 28.0 vs 12.4 Mbps), so circle results are not representative.
- **No SINR**, so coverage and interference problems cannot be separated as they are for Cork.
- **The phone mix varies** between operators and circles, which affects both speed and signal.
- **The data is from 2022** and does not describe today's networks. It should not be compared directly
  with the Cork results, which come from one phone on a continuous download.

## How to run

```bash
# Python 3.10 or newer
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python get_data.py        # downloads the 16 drive logs and 3 TRAI files (about 62 MB, slow server)
python analyse.py         # Cork: writes outputs/ and outputs/figures/
python india_myspeed.py   # India: same folders, files start with india_
```

Outputs:

| File | What it holds |
|---|---|
| `outputs/results.md` | the full printed report |
| `outputs/kpi_summary.csv` | KPI summary, overall and per technology |
| `outputs/kpi_by_drive.csv` | KPI summary per drive |
| `outputs/flagged_bins.csv` | every flagged 100 m bin with its KPIs and likely cause |
| `outputs/figures/*.png` | coverage map, distributions, relationships, India charts |
| `outputs/india_results.md` | the full printed India report, with data checks |
| `outputs/india_by_circle.csv` | India medians per circle |
| `outputs/india_by_circle_operator.csv` | India medians and weak flags per circle and operator |

Thresholds and bin size are constants at the top of `analyse.py`, so they are easy to change.

## Credit

Cork data © the authors of the dataset above, used under GPL-3.0. Please cite their paper if you
reuse the data.

India data: Telecom Regulatory Authority of India (TRAI), MySpeed monthly data, March to May 2022,
<https://myspeed.trai.gov.in>. India's AIKosh portal
[lists this dataset](https://aikosh.indiaai.gov.in/home/datasets/details/month_wise_all_india_crowdsourced_mobile_speed_measurement.html)
under the Government Open Data License - India (GODL), and it is also catalogued on
[data.gov.in](https://data.gov.in/catalog/myspeed-crowdsourced-mobile-data-speeds). TRAI does not
endorse this analysis. File copies are served by the [Internet Archive](https://web.archive.org).
