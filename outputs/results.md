# Results

## Cleaning
- raw samples: 27591
- after one row per second: 24446
- after keeping LTE and 5G: 20573
- after keeping active download: 20432
- after range checks: 20430
- drives: 15, serving cells seen: 11

## KPI summary (overall and by technology)
|                     |     all |   5G NSA |    LTE |
|:--------------------|--------:|---------:|-------:|
| samples             | 20430   |  12364   | 8066   |
| rsrp_mean_dbm       |   -84.4 |    -82.6 |  -87.2 |
| rsrp_p10_dbm        |  -100   |    -97   | -104   |
| sinr_mean_db        |     5.2 |      5.3 |    5   |
| sinr_p10_db         |    -5   |     -6   |   -4   |
| dl_mean_mbps        |    34.7 |     49.6 |   11.9 |
| dl_median_mbps      |    11   |     17.3 |    7.3 |
| dl_p10_mbps         |     0.9 |      1   |    0.8 |
| pct_rsrp_below_-110 |     0.9 |      0.5 |    1.4 |
| pct_sinr_below_0    |    27.7 |     28.8 |   25.9 |
| pct_dl_below_5mbps  |    25.3 |     18.5 |   35.7 |

## RSRP class share (% of samples)
| rsrp_class   |    % |
|:-------------|-----:|
| Excellent    | 39   |
| Good         | 27.7 |
| Fair         | 24.3 |
| Poor         |  8.2 |
| Very poor    |  0.9 |

## SINR class share (% of samples)
| sinr_class   |    % |
|:-------------|-----:|
| Excellent    |  7.5 |
| Good         | 13   |
| Fair         | 51.9 |
| Poor         | 27.7 |

## Spearman correlation
|         |   RSRP |   SINR |   dl_mbps |
|:--------|-------:|-------:|----------:|
| RSRP    |   1    |   0.44 |      0.29 |
| SINR    |   0.44 |   1    |      0.17 |
| dl_mbps |   0.29 |   0.17 |      1    |

## Spatial bins (100 m, at least 5 samples)
- bins analysed: 377
- coverage holes: 1
- poor-quality (interference) bins: 62
- low-throughput bins: 45
- any flag: 99 (26.3% of bins)

Likely cause in flagged bins:
| likely_cause                         |   bins |
|:-------------------------------------|-------:|
| interference                         |     62 |
| marginal SINR                        |     25 |
| other (load / scheduling / backhaul) |     11 |
| weak coverage                        |      1 |

## Worst 10 flagged bins
|     lat |      lon |   samples |   drives |   rsrp_median |   sinr_median |   dl_median_mbps | likely_cause   |
|--------:|---------:|----------:|---------:|--------------:|--------------:|-----------------:|:---------------|
| 51.9205 | -8.39635 |         7 |        1 |        -112   |          -2   |              5.8 | weak coverage  |
| 51.9042 | -8.49618 |         6 |        1 |         -85   |          -3   |              1.8 | interference   |
| 51.9153 | -8.47689 |        15 |        2 |         -93   |          -6   |              2   | interference   |
| 51.892  | -8.46143 |        60 |        3 |         -96   |          -4   |              2.1 | interference   |
| 51.9025 | -8.49487 |         6 |        1 |         -83   |          -4   |              3.9 | interference   |
| 51.8973 | -8.48436 |       106 |        3 |         -92   |          -4.5 |              4.1 | interference   |
| 51.9102 | -8.48489 |        22 |        2 |         -96   |          -3   |              4.3 | interference   |
| 51.8968 | -8.48368 |       341 |        3 |         -94   |          -6   |              4.4 | interference   |
| 51.9153 | -8.47548 |        13 |        2 |         -88   |          -2   |              4.7 | interference   |
| 51.8918 | -8.45821 |        20 |        3 |         -98.5 |          -8   |              4.9 | interference   |
