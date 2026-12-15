from pathlib import Path

ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data"

FIRST_YEAR, LAST_YEAR = 2018, 2026

FIRE_URL = ("https://raw.githubusercontent.com/Berliner-Feuerwehr/BF-Open-Data/main/"
            "Datasets/Mission_Data/mission_data_set_open_data_{year}.csv")
DWD_URL = "https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/"

# Einsatzcodes: 17 Sturz, 06 Atembeschwerden, 10 Brustschmerz, 28 Schlaganfall
FALL = "17"
COMPLAINTS = {"06": "Atemnot", "10": "Brustschmerz", "28": "Schlaganfall"}

WINDOW = 43            # Tage für den gleitenden Median
ICE_FACTOR = 1.4
ICE_MONTHS = (11, 12, 1, 2, 3)
MAX_TEMP = 10          # Grad
LONG_WAIT = 15 * 60    # Sekunden
NEIGHBOURS = 28        # Tage davor und danach
BUSY_FACTOR = 1.25     # Obergrenze für Vergleichstage
