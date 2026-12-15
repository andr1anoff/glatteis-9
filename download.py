import io
import re
import urllib.request
import zipfile

from config import DWD_URL, FIRE_URL, FIRST_YEAR, LAST_YEAR, RAW

WEATHER = [
    # Station Berlin-Tempelhof
    ("daily/kl/historical/", r"tageswerte_KL_00433_\d+_\d+_hist\.zip", "klima_hist.txt"),
    ("daily/kl/recent/", r"tageswerte_KL_00433_akt\.zip", "klima_akt.txt"),
]


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "glatteis-9"})
    with urllib.request.urlopen(request, timeout=300) as response:
        return response.read()


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for year in range(FIRST_YEAR, LAST_YEAR + 1):
        target = RAW / f"einsaetze_{year}.csv"
        if not target.exists():
            print(target.name)
            target.write_bytes(fetch(FIRE_URL.format(year=year)))
    for folder, pattern, name in WEATHER:
        target = RAW / name
        if target.exists():
            continue
        print(name)
        listing = fetch(DWD_URL + folder).decode("latin1")
        archive = zipfile.ZipFile(io.BytesIO(fetch(DWD_URL + folder + re.search(pattern, listing)[0])))
        member = next(n for n in archive.namelist() if n.startswith("produkt_klima"))
        target.write_bytes(archive.read(member))


if __name__ == "__main__":
    main()
