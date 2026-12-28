"""Download the drive-test logs used in this project.

Source: Raca, Leahy, Sreenan and Quinlan, "Beyond Throughput, The Next
Generation: A 5G Dataset with Channel and Context Metrics", ACM MMSys 2020.
Repository: https://github.com/uccmisl/5Gdataset (GPL-3.0).

The script downloads the production dataset zip and extracts only the
"Download / Driving" traces (a file download running while the car drives),
because those give a continuous, full-buffer throughput measurement along
the route. The files land in data/raw/.
"""

import io
import urllib.request
import zipfile
from pathlib import Path

URL = "https://github.com/uccmisl/5Gdataset/raw/master/5G-production-dataset.zip"
PREFIX = "5G-production-dataset/Download/Driving/"
OUT_DIR = Path(__file__).parent / "data" / "raw"


def main():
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


if __name__ == "__main__":
    main()
