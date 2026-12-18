import base64
import csv
import json
from datetime import date
from io import BytesIO

from fontTools import subset
from fontTools.ttLib import TTFont
from jinja2 import Environment, FileSystemLoader

import charts
import plakat
from config import COMPLAINTS, OUT, ROOT

FONTS = [
    ("Barlow Semi Condensed", 600, "BarlowSemiCondensed-SemiBold.ttf"),
    ("Barlow Semi Condensed", 700, "BarlowSemiCondensed-Bold.ttf"),
    ("Barlow", 400, "Barlow-Regular.ttf"),
    ("Barlow", 500, "Barlow-Medium.ttf"),
    ("Barlow", 600, "Barlow-SemiBold.ttf"),
]
LONG_MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September",
               "Oktober", "November", "Dezember"]


def font_css():
    rules = []
    for family, weight, name in FONTS:
        font = TTFont(ROOT / "fonts" / name, recalcTimestamp=False)
        for table in font["cmap"].tables:
            table.cmap.update({0x202F: table.cmap[0x20], 0x2011: table.cmap[0x2D]})
        options = subset.Options()
        options.layout_features = ["*"]
        cut = subset.Subsetter(options)
        cut.populate(unicodes=[*range(0x20, 0x17F), *map(ord, "–„“‚‘’…×−→»«\u202f\u2011")])
        cut.subset(font)
        font.flavor = "woff2"
        buffer = BytesIO()
        font.save(buffer)
        data = base64.b64encode(buffer.getvalue()).decode()
        rules.append(f'@font-face{{font-family:"{family}";font-weight:{weight};font-display:swap;'
                     f'src:url(data:font/woff2;base64,{data}) format("woff2")}}')
    return "\n".join(rules)


def long_date(iso):
    day = date.fromisoformat(iso)
    return f"{day.day}. {LONG_MONTHS[day.month - 1]} {day.year}"


def read_days():
    with (OUT / "tage.csv").open() as f:
        return [{"date": row["date"], "falls": int(row["falls"]), "normal": float(row["normal"]),
                 "factor": int(row["falls"]) / float(row["normal"]), "ice": row["ice"] == "True",
                 "rain": float(row["rain_mm"]) if row["rain_mm"] else None} for row in csv.DictReader(f)]


def main():
    days = read_days()
    results = json.loads((OUT / "ergebnisse.json").read_text())
    with (OUT / "bezirke.csv").open() as f:
        districts = [{"name": r["district"], "falls": int(r["falls"]), "expected": int(r["expected"]),
                      "factor": float(r["factor"])} for r in csv.DictReader(f)]
    districts.sort(key=lambda d: d["name"])
    worst = {d["date"]: d for d in days if d["ice"]}
    season = [d for d in days if "2025-12-01" <= d["date"] <= "2026-02-28"]

    def label(iso, side):
        return side, f'<tspan class="strong">{worst[iso]["falls"]}</tspan> am {long_date(iso)}'

    with (OUT / "neun.csv").open() as f:
        dots = [(float(r["x"]), float(r["y"])) for r in csv.DictReader(f)]
    narrow = {iso: label(iso, side) for iso, side in
              [("2025-12-27", "end"), ("2026-01-30", "end"), ("2018-03-05", "start")]}
    wide = narrow | {iso: label(iso, "end") for iso in ("2022-12-19", "2024-01-12")}

    poster_labels = {"2025-12-27": ("end", long_date("2025-12-27"))} | {
        iso: label(iso, "start") for iso in ("2018-03-05", "2024-01-12")} | {
        "2026-01-30": ("end", label("2026-01-30", "end")[1], "2025-12-27", 4.6)}

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), trim_blocks=True, lstrip_blocks=True)
    env.filters.update(num=charts.number, date=long_date)
    env.globals.update(of_hundred=charts.of_hundred)
    context = {
        "fonts": font_css(), "r": results, "days": days, "worst": list(worst.values()),
        "top": worst["2025-12-27"], "second": worst["2026-01-30"], "districts": districts,
        "complaints": [(name, results["waits"][name]) for name in COMPLAINTS.values()],
        "lookup": json.dumps({"start": days[0]["date"], "falls": [d["falls"] for d in days],
                              "normal": [d["normal"] for d in days]}, separators=(",", ":")),
        "chart_days": charts.all_days(days, 1200, 520, wide)
        + charts.all_days(days, 390, 430, narrow, radius=1.3, big=3.6, size="narrow"),
        "chart_winter": charts.winter(season, 1200, 300) + charts.winter(season, 390, 250, "narrow"),
        "nine": plakat.nine(dots, round(worst["2025-12-27"]["normal"])),
        "surface": plakat.ice(days, poster_labels), "strokes": plakat.of_hundred,
    }
    (ROOT / "index.html").write_text(env.get_template("seite.html").render(context))
    (ROOT / "plakat.html").write_text(env.get_template("plakat.html").render(context))


if __name__ == "__main__":
    main()
