import json

import numpy as np
import pandas as pd

from config import (
    BUSY_FACTOR,
    COMPLAINTS,
    FALL,
    FIRST_YEAR,
    ICE_FACTOR,
    ICE_MONTHS,
    LAST_YEAR,
    LONG_WAIT,
    MAX_TEMP,
    NEIGHBOURS,
    OUT,
    RAW,
    WINDOW,
)

COLUMNS = {
    "mission_date": "date",
    "mission_type": "type",
    "dispatchcode_category": "code",
    "mission_location_district": "district",
    "response_time": "wait",
    "units_first_type": "unit",
}


def load_missions():
    frames = [pd.read_csv(RAW / f"einsaetze_{year}.csv", usecols=list(COLUMNS),
                          dtype={"dispatchcode_category": "string"})
              for year in range(FIRST_YEAR, LAST_YEAR + 1)]
    missions = pd.concat(frames, ignore_index=True).rename(columns=COLUMNS)
    missions["date"] = pd.to_datetime(missions["date"])
    missions["code"] = missions["code"].str.replace(r"\.0$", "", regex=True).str.zfill(2)
    return missions


def load_weather():
    frames = [pd.read_csv(RAW / name, sep=";", skipinitialspace=True, na_values=-999)
              for name in ("klima_hist.txt", "klima_akt.txt")]
    weather = pd.concat(frames)
    weather.columns = weather.columns.str.strip()
    weather["date"] = pd.to_datetime(weather["MESS_DATUM"].astype(str), format="%Y%m%d")
    weather = weather.drop_duplicates("date", keep="last").set_index("date")
    return weather[["RSK", "TXK", "TNK", "TGK"]].rename(
        columns={"RSK": "rain_mm", "TXK": "t_max", "TNK": "t_min", "TGK": "t_ground"})


def daily_falls(missions, weather):
    falls = missions[missions["code"] == FALL].groupby("date").size()
    days = pd.DataFrame({"falls": falls}).asfreq("D", fill_value=0)
    days["normal"] = days["falls"].rolling(WINDOW, center=True, min_periods=20).median()
    days["factor"] = days["falls"] / days["normal"]
    days = days.join(weather)
    days["ice"] = ((days["factor"] >= ICE_FACTOR) & days.index.month.isin(ICE_MONTHS)
                   & ~(days["t_max"] > MAX_TEMP))
    return days


def comparison_days(days):
    """Ruhige Tage bis vier Wochen vor und nach jedem Glatteistag."""
    quiet = days.index[days["factor"] < BUSY_FACTOR]
    reach = pd.Timedelta(days=NEIGHBOURS)
    return {day: quiet[(quiet >= day - reach) & (quiet <= day + reach)]
            for day in days.index[days["ice"]]}


def long_waits(missions, pairs, missing="drop", rounds=4000):
    """Anteil der Wartezeiten über 15 Minuten, Bootstrap über ganze Tage.

    missing: Einsätze ohne Ankunftszeit weglassen ("drop"), als "short" oder als "long" zählen.
    """
    known = missions["wait"].notna()
    table = pd.DataFrame({
        "date": missions["date"],
        "n": known if missing == "drop" else True,
        "long": (missions["wait"] > LONG_WAIT) | (~known & (missing == "long")),
    }).groupby("date").sum()
    rows = np.array([[*table.loc[day], *table.loc[table.index.isin(around)].sum()]
                     for day, around in pairs.items()], dtype=float)

    def shares(sample):
        n, slow, n_around, slow_around = sample.T
        return slow.sum() / n.sum(), (slow_around / n_around * n).sum() / n.sum()

    ice, normal = shares(rows)
    rng = np.random.default_rng(9)
    draws = [shares(rows[rng.integers(0, len(rows), len(rows))]) for _ in range(rounds)]
    low, high = np.percentile([a / b for a, b in draws], [2.5, 97.5])
    return {"calls": int(rows[:, 0].sum()), "ice_pct": round(100 * ice, 1),
            "normal_pct": round(100 * normal, 1), "ratio": round(ice / normal, 2),
            "ci": [round(low, 2), round(high, 2)]}


def extra_seconds(missions, pairs):
    table = missions.groupby("date")["wait"].agg(["sum", "count"])
    n = total = expected = 0
    for day, around in pairs.items():
        other = table.loc[table.index.isin(around)].sum()
        n += table.at[day, "count"]
        total += table.at[day, "sum"]
        expected += other["sum"] / other["count"] * table.at[day, "count"]
    return round(float((total - expected) / n))


def by_district(falls, pairs):
    table = falls.groupby(["district", "date"]).size().unstack(fill_value=0)
    ice = table[list(pairs)].sum(axis=1)
    normal = sum(table.loc[:, table.columns.isin(around)].mean(axis=1) for around in pairs.values())
    out = pd.DataFrame({"falls": ice, "expected": normal.round(0).astype(int),
                        "factor": (ice / normal).round(2)})
    return out[~out.index.isin(["", "None"])].sort_values("factor", ascending=False)


def main():
    missions = load_missions()
    days = daily_falls(missions[missions["type"].str.startswith("Rettungsdienst")], load_weather())
    pairs = comparison_days(days)
    ice = days[days["ice"]]

    rescue = missions[missions["type"].str.startswith("Rettungsdienst")]
    falls = rescue[rescue["code"] == FALL]
    others = rescue[rescue["code"].isin(COMPLAINTS)]
    engines = missions[(missions["type"] == "Brand")
                       & missions["unit"].str.startswith(("LHF", "LF", "TLF"), na=False)]
    without_time = {str(day.date()): round(100 * rescue.loc[rescue["date"] == day, "wait"].isna().mean(), 1)
                    for day in ice["falls"].nlargest(2).index}

    results = {
        "first_day": str(days.index[0].date()),
        "last_day": str(days.index[-1].date()),
        "days": len(days),
        "missions": len(missions),
        "ice_days": len(ice),
        "falls_ice_days": int(ice["falls"].sum()),
        "falls_expected": int(ice["normal"].sum()),
        "falls_extra": int((ice["falls"] - ice["normal"]).sum()),
        "ice_days_by_threshold": {
            str(t): int(((days["factor"] >= t) & days.index.month.isin(ICE_MONTHS)
                         & ~(days["t_max"] > MAX_TEMP)).sum()) for t in (1.3, 1.4, 1.6, 2.0)},
        "ice_days_without_precipitation": int((ice["rain_mm"] == 0).sum()),
        "ground_frost_days": int(((days["t_ground"] < 0) & days.index.month.isin(ICE_MONTHS)).sum()),
        "waits": {
            "together": long_waits(others, pairs),
            "missing_short": long_waits(others, pairs, "short"),
            "missing_long": long_waits(others, pairs, "long"),
            **{name: long_waits(others[others["code"] == code], pairs)
               for code, name in COMPLAINTS.items()},
            "falls": long_waits(falls, pairs),
        },
        "extra_seconds": {"others": extra_seconds(others, pairs), "fire_engines": extra_seconds(engines, pairs)},
        "without_arrival_time_pct": {
            **without_time,
            "comparison": round(100 * rescue.loc[rescue["date"].isin(
                pd.DatetimeIndex(np.concatenate(list(pairs.values())))), "wait"].isna().mean(), 1)},
    }

    days.round({"factor": 2}).to_csv(OUT / "tage.csv", index_label="date")
    by_district(falls, pairs).to_csv(OUT / "bezirke.csv", index_label="district")
    (OUT / "ergebnisse.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
