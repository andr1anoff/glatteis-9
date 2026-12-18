# Glatteis-9

Seite: https://andr1anoff.github.io/glatteis-9/

Was macht ein Tag Glatteis mit Berlin und seinem Rettungsdienst?

Am 27. Dezember 2025 rückte der Berliner Rettungsdienst 891 Mal wegen eines Sturzes aus, üblich sind rund 215. Der Regenmesser in Tempelhof zeigte 0,0 Millimeter. Die Seite `index.html` zeigt solche Tage in neun Jahren offener Einsatzdaten. `plakat.pdf` ist die Fassung für die Wand, Format A3.

## Nachrechnen

```sh
make          # lädt die Daten, rechnet, baut die Seite, prüft sie
make poster   # druckt das Plakat, braucht Node und Playwright
```

Vor dem ersten `make poster` einmal `npm install` und `npx playwright install chromium`.

Nötig ist Python 3.12 oder neuer. Der erste Lauf lädt rund 650 MB. Gerechnet wird rund fünf Minuten, die meiste Zeit braucht die Neun auf dem Plakat. Erscheint ein neuer Stand der Einsatzdaten, `data/raw` leeren, im neuen Jahr `LAST_YEAR` in `config.py` hochsetzen und `make` starten.

| Datei | Inhalt |
|---|---|
| `config.py` | alle Festlegungen: Codes, Schwellen, Zeitfenster |
| `download.py` | lädt Einsätze und Wetter |
| `analyse.py` | rechnet |
| `render.py`, `charts.py`, `plakat.py`, `templates/` | Seite und Plakat |
| `nine.py` | setzt die Neun aus 891 Punkten, Ergebnis in `data/neun.csv` |
| `test_glatteis.py` | Prüfungen |
| `data/tage.csv` | ein Datensatz je Tag: Einsätze wegen Sturz, üblicher Wert, Verhältnis, Wetter |
| `data/bezirke.csv` | Einsätze an Glatteistagen je Bezirk und der übliche Wert |
| `data/ergebnisse.json` | die übrigen Zahlen im Text |

## Methode

Der übliche Wert ist der Median der Einsätze mit Code 17 (Sturz / Absturz) in den 43 Tagen um das Datum.

Ein Glatteistag liegt zwischen November und März, erreicht mindestens das 1,4-Fache des üblichen Werts und war nicht wärmer als 10 Grad. Das ergibt 18 Tage. Mit 1,3 wären es 32, mit 2,0 acht.

Die Wartezeit ist so gerechnet wie bei der Feuerwehr: vom Anlegen des Einsatzes bis zum ersten Fahrzeug, plus zwei Minuten. Verglichen wird mit den ruhigen Tagen vier Wochen davor und danach. Das Intervall entsteht durch Ziehen ganzer Tage mit Zurücklegen.

An Glatteistagen fehlen mehr Ankunftszeiten als sonst, am 27. Dezember 2025 bei 28 Prozent der Einsätze. Der Anstieg der langen Wartezeiten bleibt, wenn alle fehlenden Zeiten als kurz gelten, und auch, wenn alle als lang gelten. Er verschwindet, wenn man sie an Glatteistagen als kurz und sonst als lang zählt.

## Was die Daten nicht sagen

- warum jemand gestürzt ist und wie es ausging
- zu welcher Uhrzeit
- ob und wann gestreut war
- wie viele Menschen verletzt wurden: gezählt werden Einsätze

## Quellen und Lizenzen

- [Einsätze der Berliner Feuerwehr](https://daten.berlin.de/datensaetze/einsatze-der-berliner-feuerwehr), Berliner Feuerwehr, CC BY 4.0, ausgewertet und zusammengefasst
- [Tageswerte der Station Berlin-Tempelhof](https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/daily/kl/), Deutscher Wetterdienst, CC BY 4.0
- Schrift Barlow, SIL Open Font License, siehe `fonts/OFL.txt`
- Code: MIT. Text, Grafik und abgeleitete Daten: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de)

© 2026 Ivan Andrianov. Werkzeuge: Python und pandas.
