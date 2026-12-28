# Results: India, TRAI MySpeed

## Cleaning
- months: 2022-03, 2022-04, 2022-05
- raw rows: 1964702
- download tests: 982364
- on 4G/5G: 966037
- with a valid signal strength: 895610
- of which have a circle: 307554
- no 5G tests in these months, so there is no 4G vs 5G chart

## By operator
| operator   |   tests |   median_speed_mbps |   median_signal_dbm |
|:-----------|--------:|--------------------:|--------------------:|
| Jio        |  513767 |                15.6 |                 -92 |
| Vi         |  114593 |                13.6 |                 -98 |
| Airtel     |  263705 |                10.4 |                 -97 |
| BSNL       |    3545 |                 2.6 |                 -92 |

## By technology
| technology   |   tests |   median_speed_mbps |   median_signal_dbm |
|:-------------|--------:|--------------------:|--------------------:|
| 4G           |  895610 |                13.5 |                 -95 |

## By circle
| circle           |   tests |   median_speed_mbps |   median_signal_dbm |
|:-----------------|--------:|--------------------:|--------------------:|
| Madhya Pradesh   |   28454 |                46.1 |                 -86 |
| Orissa           |   11230 |                39.4 |                 -90 |
| Mumbai           |   21345 |                29.5 |                 -92 |
| Kolkata          |   11511 |                26.3 |                 -90 |
| Maharashtra      |   25252 |                22.4 |                 -90 |
| Chennai          |    5643 |                19   |                 -90 |
| Punjab           |   10490 |                17.7 |                 -90 |
| Karnataka        |   14568 |                16.5 |                 -90 |
| UP East          |   26523 |                16.5 |                 -90 |
| Gujarat          |   14756 |                16.1 |                 -91 |
| Tamil Nadu       |   18950 |                15.8 |                 -94 |
| Rajasthan        |   11831 |                15.8 |                 -90 |
| Andhra Pradesh   |   20008 |                14.3 |                 -93 |
| Bihar            |   19292 |                14   |                 -91 |
| Delhi            |   14320 |                13.9 |                 -90 |
| UP West          |   11716 |                13.3 |                 -91 |
| Kerala           |   21330 |                13   |                 -99 |
| West Bengal      |    7874 |                13   |                 -95 |
| Jammu & Kashmir  |    1589 |                11.2 |                 -95 |
| Haryana          |    3688 |                10.5 |                 -96 |
| Assam            |    4187 |                 8.9 |                 -92 |
| Himachal Pradesh |    1813 |                 7.9 |                 -95 |
| North East       |    1184 |                 7.1 |                 -94 |

## Signal class share (% of tests, indicative bands)
| signal_class   |    % |
|:---------------|-----:|
| Excellent      | 12.7 |
| Good           | 25.6 |
| Fair           | 28.9 |
| Poor           | 28.8 |
| Very poor      |  4   |

## Median speed by operator and signal band (without exact -90 dBm values)
| operator   | signal_class   |   tests |   median_speed_mbps |   median_signal_dbm |
|:-----------|:---------------|--------:|--------------------:|--------------------:|
| Airtel     | Excellent      |   24816 |                16.2 |                 -76 |
| Airtel     | Fair           |   84918 |                11.4 |                 -96 |
| Airtel     | Good           |   43033 |                14.1 |                 -86 |
| Airtel     | Poor           |   92072 |                 7.7 |                -105 |
| Airtel     | Very poor      |   12290 |                 5.5 |                -111 |
| BSNL       | Excellent      |     545 |                 3.3 |                 -75 |
| BSNL       | Fair           |    1262 |                 2.3 |                 -95 |
| BSNL       | Good           |     883 |                 4.3 |                 -86 |
| BSNL       | Poor           |     659 |                 1.4 |                -104 |
| Jio        | Excellent      |   78401 |                22.8 |                 -72 |
| Jio        | Fair           |  135056 |                13.3 |                 -95 |
| Jio        | Good           |   78840 |                15.7 |                 -86 |
| Jio        | Poor           |  123894 |                 8.4 |                -105 |
| Jio        | Very poor      |   18232 |                 5.7 |                -111 |
| Vi         | Excellent      |    9914 |                21   |                 -76 |
| Vi         | Fair           |   37685 |                14.5 |                 -96 |
| Vi         | Good           |   17482 |                17.5 |                 -86 |
| Vi         | Poor           |   41546 |                10.9 |                -105 |
| Vi         | Very poor      |    5168 |                 7.7 |                -111 |

## Weak circle/operator pairs
- pairs with at least 100 tests: 76
- slow (bottom 20%, <= 8.0 Mbps): 16
- weak signal (median < -100 dBm): 4
- flagged: 18

| circle           | operator   |   tests |   median_speed_mbps |   median_signal_dbm | slow   | weak_signal   |
|:-----------------|:-----------|--------:|--------------------:|--------------------:|:-------|:--------------|
| Kerala           | BSNL       |     228 |                 1.7 |                 -99 | True   | False         |
| Andhra Pradesh   | BSNL       |     788 |                 1.7 |                 -88 | True   | False         |
| Madhya Pradesh   | BSNL       |     148 |                 1.8 |                 -90 | True   | False         |
| UP East          | BSNL       |     105 |                 2.5 |                 -94 | True   | False         |
| Tamil Nadu       | BSNL       |     236 |                 2.5 |                 -91 | True   | False         |
| Bihar            | Vi         |     504 |                 3.9 |                 -98 | True   | False         |
| Andhra Pradesh   | Vi         |     408 |                 4   |                 -97 | True   | False         |
| Maharashtra      | BSNL       |    1279 |                 4.5 |                 -92 | True   | False         |
| North East       | Airtel     |     436 |                 4.5 |                 -96 | True   | False         |
| Himachal Pradesh | BSNL       |     163 |                 5.6 |                 -93 | True   | False         |
| Assam            | Airtel     |     527 |                 6.1 |                -101 | True   | True          |
| Mumbai           | Airtel     |    1654 |                 6.6 |                 -94 | True   | False         |
| Jammu & Kashmir  | Airtel     |     430 |                 6.9 |                 -96 | True   | False         |
| Rajasthan        | Vi         |    1412 |                 7.6 |                 -96 | True   | False         |
| Kerala           | Airtel     |    5127 |                 7.7 |                -103 | True   | True          |
| West Bengal      | Airtel     |    1431 |                 8   |                 -99 | True   | False         |
| Kerala           | Vi         |    2897 |                 9.8 |                -104 | False  | True          |
| West Bengal      | Vi         |    1295 |                16.3 |                -101 | False  | True          |

## Data checks
| operator   |   % of tests at -90 dBm |   median Mbps, at -90 dBm |   median Mbps, all |   median Mbps, without -90 |
|:-----------|------------------------:|--------------------------:|-------------------:|---------------------------:|
| Airtel     |                     2.5 |                      13   |               10.4 |                       10.3 |
| BSNL       |                     3.9 |                       5   |                2.6 |                        2.5 |
| Jio        |                    15.4 |                      58.2 |               15.6 |                       13   |
| Vi         |                     2.4 |                      16.6 |               13.6 |                       13.5 |

Weak pairs flagged with and without the -90 dBm values: 17
- only with them: West Bengal / Airtel
- only without them: Kerala / Jio, Maharashtra / Jio, North East / Vi

Median Mbps for tests with and without a circle:

| operator   |   circle known |   circle missing |
|:-----------|---------------:|-----------------:|
| Airtel     |            8.9 |             10.9 |
| BSNL       |            2.7 |              1.5 |
| Jio        |           28   |             12.4 |
| Vi         |           12.6 |             14   |
