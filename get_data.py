"""Download the data used in this project. Nothing in data/raw/ is committed.

1. Cork drive tests -> data/raw/
   Source: Raca, Leahy, Sreenan and Quinlan, "Beyond Throughput, The Next
   Generation: A 5G Dataset with Channel and Context Metrics", ACM MMSys 2020.
   Repository: https://github.com/uccmisl/5Gdataset (GPL-3.0).
   Only the "Download / Driving" traces are extracted (a file download running
   while the car drives), because those give a continuous, full-buffer
   throughput measurement along the route.

2. TRAI MySpeed crowdsourced tests, India -> data/raw/india/
   Source: Telecom Regulatory Authority of India, https://myspeed.trai.gov.in
   TRAI's site no longer serves the monthly CSVs (the old links return 404), so
   they come from the Internet Archive's copies of TRAI's own files. March to
   May 2022 are the three most recent months that were archived.
"""

import io
import shutil
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

URL = "https://github.com/uccmisl/5Gdataset/raw/master/5G-production-dataset.zip"
PREFIX = "5G-production-dataset/Download/Driving/"
OUT_DIR = Path(__file__).parent / "data" / "raw"

INDIA_DIR = OUT_DIR / "india"
# "id_" after the capture time asks the archive for the original, unmodified file.
INDIA_URL = "https://web.archive.org/web/{capture}id_/https://myspeed.trai.gov.in/download/{name}"
INDIA_FILES = {  # month: (capture time, TRAI's file name)
    "2022-03": ("20220610214637", "march22_publish.csv"),
    "2022-04": ("20220610214651", "april22_publish.csv"),
    "2022-05": ("20220616073652", "may22_publish.csv"),
}


def download_cork():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {URL} ...")
    with urllib.request.urlopen(URL) as resp:
        archive = zipfile.ZipFile(io.BytesIO(resp.read()))

    count = 0
    for name in archive.namelist():
        if name.startswith(PREFIX) and name.endswith(".csv"):
            target = OUT_DIR / Path(name).name
            target.write_bytes(archive.read(name))
            count += 1
    print(f"Saved {count} drive-test CSV files to {OUT_DIR}")


def download_india_month(month: str):
    """Fetch one monthly file, unless it is already there."""
    target = INDIA_DIR / f"{month}.csv"
    if target.exists():
        return f"  {month}: already downloaded"
    capture, name = INDIA_FILES[month]
    # Write to a temporary name first, so an interrupted download is never mistaken for a full file.
    partial = target.with_suffix(".part")
    url = INDIA_URL.format(capture=capture, name=name)
    with urllib.request.urlopen(url, timeout=120) as resp, open(partial, "wb") as out:
        shutil.copyfileobj(resp, out)
        expected = resp.headers.get("Content-Length")
    if expected and partial.stat().st_size != int(expected):
        raise SystemExit(f"{month}: download was cut short, please run the script again.")
    partial.rename(target)
    return f"  {month}: saved {target.stat().st_size / 1e6:.1f} MB"


def download_india():
    INDIA_DIR.mkdir(parents=True, exist_ok=True)
    print("Downloading TRAI MySpeed files (the archive is slow, this can take several minutes) ...")
    with ThreadPoolExecutor() as pool:
        for message in pool.map(download_india_month, INDIA_FILES):
            print(message)


def main():
    download_cork()
    download_india()


if __name__ == "__main__":
    main()
