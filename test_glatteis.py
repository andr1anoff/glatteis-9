import csv
import json
import re

import pandas as pd
import pytest

import plakat
from config import ICE_FACTOR, ICE_MONTHS, MAX_TEMP, OUT, ROOT
from render import read_days

DAYS = pd.read_csv(OUT / "tage.csv", parse_dates=["date"], index_col="date")
RESULTS = json.loads((OUT / "ergebnisse.json").read_text())
PAGE = (ROOT / "index.html").read_text()


def test_no_day_is_missing():
    assert len(DAYS) == (DAYS.index[-1] - DAYS.index[0]).days + 1 == RESULTS["days"]
    assert DAYS["falls"].min() > 0


def test_normal_is_the_median_of_43_days():
    day = pd.Timestamp("2025-12-27")
    around = DAYS.loc[day - pd.Timedelta(days=21):day + pd.Timedelta(days=21), "falls"]
    assert len(around) == 43
    assert DAYS.at[day, "normal"] == around.median()


def test_ice_days_follow_the_rule():
    ice = DAYS[DAYS["ice"]]
    assert len(ice) == RESULTS["ice_days"]
    assert (ice["falls"] / ice["normal"]).min() >= ICE_FACTOR
    assert set(ice.index.month) <= set(ICE_MONTHS)
    assert ice["t_max"].max() <= MAX_TEMP


def test_dry_days_around_27_december():
    assert (DAYS.loc["2025-12-26":"2025-12-28", "rain_mm"] == 0).all()


def test_districts_add_up():
    with (OUT / "bezirke.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 12
    assert min(float(r["factor"]) for r in rows) >= 2
    missing = RESULTS["falls_ice_days"] - sum(int(r["falls"]) for r in rows)
    assert 0 <= missing < 0.001 * RESULTS["falls_ice_days"]


@pytest.mark.parametrize("missing", ["together", "missing_short", "missing_long"])
def test_longer_waits_survive_missing_times(missing):
    assert RESULTS["waits"][missing]["ci"][0] > 1


def test_page_loads_nothing_from_other_servers():
    assert not re.findall(r'(?:src|href)="https?://(?!daten\.berlin\.de)', PAGE)
    assert "@import" not in PAGE


def test_page_shows_the_calculated_numbers():
    text = PAGE.replace("\u202f", "")
    for value in (RESULTS["falls_ice_days"], RESULTS["falls_expected"], RESULTS["missions"]):
        assert str(value) in text


def test_nine_has_one_dot_per_mission():
    with (OUT / "neun.csv").open() as f:
        dots = list(csv.DictReader(f))
    with (OUT / "tage.csv").open() as f:
        peak = max(csv.DictReader(f), key=lambda row: int(row["falls"]))
    assert peak["date"] == "2025-12-27"
    assert len(dots) == int(peak["falls"])


def test_poster_line_is_the_daily_series():
    days = read_days()
    floor = re.search(r'class="floor" d="([^"]+)"', plakat.ice(days, {})).group(1)
    points = iter([tuple(map(float, p.split())) for p in floor.split("V", 1)[1].split("V")[0].split("L")[1:]])
    for winter in plakat.winters(days).values():
        assert next(points)[1] == plakat.BASE
        for day in winter:
            assert 1 + (plakat.BASE - next(points)[1]) / plakat.UNIT == pytest.approx(day["factor"], abs=.001)
        assert next(points)[1] == plakat.BASE
