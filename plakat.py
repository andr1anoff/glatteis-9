"""Grafik des Plakats, Einheit Millimeter auf A3: die Neun, die Eisfläche, die Wartezeiten."""
import numpy as np

from config import ICE_MONTHS

WIDTH, HEIGHT = 297, 420
LEFT, RIGHT = 14, 283          # Satzspiegel
LAST = 280                     # der letzte Tag, damit seine Spitze nicht am Rand klebt
BASE, UNIT = 315, 11.2         # Höhe des üblichen Werts, Millimeter je Vielfaches
GAP = 1.6                      # Lücke zwischen zwei Wintern
TOP, BOTTOM = 80, 303.5        # Raum für die Neun
DOT = .445                     # Radius, wenn ein Punkt die Fläche 1 hat


def nine(dots, usual):
    """Die untersten Punkte stehen für das übliche Maß, der Rest kam dazu."""
    dots = np.array(sorted(dots, key=lambda dot: -dot[1]))
    scale = (BOTTOM - TOP) / (dots[:, 1].max() + 2 * DOT)
    r = DOT * scale
    x = RIGHT - r + (dots[:, 0] - dots[:, 0].max()) * scale
    y = BOTTOM - r + (dots[:, 1] - dots[:, 1].max()) * scale
    mark = [f"M{a - r:.2f} {b:.2f}a{r:.2f} {r:.2f} 0 1 0 {2 * r:.2f} 0a{r:.2f} {r:.2f} 0 1 0 -{2 * r:.2f} 0z"
            for a, b in zip(x, y)]
    return f'<path class="usual" d="{"".join(mark[:usual])}"/><path class="extra" d="{"".join(mark[usual:])}"/>'


def winters(days):
    """Die Tage von November bis März, nach Wintern getrennt."""
    groups = {}
    for day in days:
        year, month = int(day["date"][:4]), int(day["date"][5:7])
        if month in ICE_MONTHS:
            groups.setdefault(year if month > 6 else year - 1, []).append(day)
    return groups


def ice(days, labels):
    """Die Oberkante des Eises ist die Datenreihe, ein Wert je Wintertag. Nach oben hin wird sie rot."""
    groups = winters(days)
    step = (LAST - LEFT - GAP * (len(groups) - 1)) / (sum(map(len, groups.values())) - len(groups))
    edge, names, notes, x = [], [], [], LEFT
    anchor = {}
    for winter, group in groups.items():
        for i, day in enumerate(group):
            anchor[day["date"]] = (x + i * step, BASE - UNIT * (day["factor"] - 1))
        x = anchor[group[-1]["date"]][0] + GAP
    x = LEFT
    for winter, group in groups.items():
        name = f"{winter}/{(winter + 1) % 100}" if winter >= int(days[0]["date"][:4]) else str(winter + 1)
        names.append(f'<text class="year" x="{x:.2f}" y="{BASE + 7.6}">{name}</text>')
        points = [(x + i * step, BASE - UNIT * (day["factor"] - 1)) for i, day in enumerate(group)]
        edge.append(f"L{points[0][0]:.3f} {BASE}" + "".join(f"L{a:.3f} {b:.3f}" for a, b in points)
                    + f"L{points[-1][0]:.3f} {BASE}")
        for (a, b), day in zip(points, group):
            if day["date"] in labels:
                side, text, *shift = labels[day["date"]]
                if shift:  # neben einen anderen Tag gesetzt, eine Zeile tiefer
                    a, dy = anchor[shift[0]][0], shift[1]
                    b = anchor[shift[0]][1] + dy
                notes.append(f'<text class="label" x="{a + (-2.2 if side == "end" else 2.2):.2f}" y="{b + 2.6:.2f}" '
                             f'text-anchor="{side}">{text}</text>')
        x = points[-1][0] + GAP
    height = lambda factor: BASE - UNIT * (factor - 1)
    out = [f'<defs><linearGradient id="frost" gradientUnits="userSpaceOnUse" x1="0" x2="0" '
           f'y1="{height(1.2):.2f}" y2="{height(1.9):.2f}"><stop offset="0" stop-color="#dcebf2"/>'
           f'<stop offset=".3" stop-color="#ff9a80"/><stop offset="1" stop-color="#ff4b2b"/></linearGradient></defs>',
           f'<path class="floor" d="M0 {HEIGHT + 1}V{BASE}{"".join(edge)}L{WIDTH + 1} {BASE}V{HEIGHT + 1}z"/>',
           *names, *notes,
           f'<text class="label" x="{LEFT}" y="279.5">Einsätze wegen Sturz je Wintertag,</text>'
           f'<text class="label" x="{LEFT}" y="284.4">verglichen mit dem Üblichen (1×)</text>']
    for level in (1, 2, 3, 4):
        y = height(level)
        out.append(f'<text class="tick" x="{RIGHT + 5}" y="{y + (-1 if level == 1 else 1.3):.2f}">{level}×</text>')
        if level > 1:
            out.append(f'<path class="rule" d="M{RIGHT + 1.5} {y:.2f}h2.5"/>')
    return "".join(out)


def of_hundred(normal, ice):
    """100 Striche: üblich lange, an Glatteistagen zusätzlich lange, übrige."""
    marks = []
    for i in range(100):
        css = "usual" if i < normal else "more" if i < ice else "rest"
        top, bottom = (0, 6.4) if i < ice else (1.6, 4.8)
        marks.append(f'<path class="{css}" d="M{i * 1.36 + .5:.2f} {top}V{bottom}"/>')
    return f'<svg viewBox="0 0 136 6.4" aria-hidden="true">{"".join(marks)}</svg>'
