from datetime import date

MONTHS = ["Jan.", "Feb.", "März", "April", "Mai", "Juni", "Juli", "Aug.", "Sept.", "Okt.", "Nov.", "Dez."]


def number(value, digits=0):
    text = f"{value:,.{digits}f}"
    return text.replace(",", "\u202f").replace(".", ",")


def text(x, y, content, css="", anchor="start"):
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{css}" text-anchor="{anchor}">{content}</text>'


def dots(points, radius, css):
    path = "".join(f"M{x:.1f} {y:.1f}h0" for x, y in points)
    return f'<path class="{css}" d="{path}" stroke-width="{radius * 2}"/>'


def all_days(days, width, height, labels, radius=2.2, big=5, size="wide"):
    """Ein Punkt je Tag, y = Verhältnis zum üblichen Wert."""
    left, right, top, bottom = (34, 14, 26, 30)
    highest = 4.35
    last = len(days) - 1
    x = lambda i: left + i / last * (width - left - right)
    y = lambda f: top + (highest - f) / (highest - 0.2) * (height - top - bottom)
    out = []
    for level in (1, 2, 3, 4):
        out.append(f'<line class="grid{" base" if level == 1 else ""}" x1="{left}" x2="{width - right}" '
                   f'y1="{y(level):.1f}" y2="{y(level):.1f}"/>')
        out.append(text(left - 8, y(level) + 5, f"{level}×", "tick", "end"))
    for i, day in enumerate(days):
        if day["date"].endswith("-01-01"):
            year = day["date"][:4]
            out.append(text(x(i), height - 8, year if size == "wide" else f"’{year[2:]}", "tick"))
    out.append(dots([(x(i), y(d["factor"])) for i, d in enumerate(days) if not d["ice"]], radius, "day"))
    out.append(dots([(x(i), y(d["factor"])) for i, d in enumerate(days) if d["ice"]], big, "day ice"))
    for i, day in enumerate(days):
        if day["date"] in labels:
            side, label = labels[day["date"]]
            dx = -(big + 7) if side == "end" else big + 7
            out.append(text(x(i) + dx, y(day["factor"]) + 5, label, "label", side))
    scale = f'data-left="{left}" data-right="{right}" data-top="{top}" data-bottom="{bottom}" data-highest="{highest}"'
    return (f'<svg class="chart {size}" viewBox="0 0 {width} {height}" {scale} aria-hidden="true">'
            f'{"".join(out)}<circle class="cursor" r="{big + 4}" cx="-20" cy="-20"/></svg>')


def winter(days, width, height, size="wide"):
    left, right, top, bottom = (34, 4, 24, 28)
    highest = 900
    step = (width - left - right) / len(days)
    y = lambda v: top + (1 - v / highest) * (height - top - bottom)
    out = []
    for level in (0, 300, 600, 900):
        out.append(f'<line class="grid" x1="{left}" x2="{width - right}" y1="{y(level):.1f}" y2="{y(level):.1f}"/>')
        out.append(text(left - 8, y(level) + 5, level, "tick", "end"))
    for i, day in enumerate(days):
        when = date.fromisoformat(day["date"])
        x = left + i * step
        bar = step - (2 if size == "wide" else 1)
        out.append(f'<rect class="bar{" ice" if day["ice"] else ""}" x="{x:.1f}" y="{y(day["falls"]):.1f}" '
                   f'width="{bar:.1f}" height="{y(0) - y(day["falls"]):.1f}"/>')
        if when.day == 1:
            out.append(text(x, height - 7, f"{MONTHS[when.month - 1]} {when.year}" if size == "wide"
                            else MONTHS[when.month - 1], "tick"))
        if day["falls"] > 800:
            out.append(text(x + bar + 6, y(day["falls"]) + 15, f'{when.day}. {MONTHS[when.month - 1]} '
                            f'<tspan class="strong">{day["falls"]}</tspan>', "label"))
    return f'<svg class="chart {size}" viewBox="0 0 {width} {height}" aria-hidden="true">{"".join(out)}</svg>'


def of_hundred(normal, ice):
    """100 Einsätze: üblich lange, an Glatteistagen zusätzlich lange, übrige."""
    paths = {"usual": "", "ice": "", "rest": ""}
    for i in range(100):
        kind = "usual" if i < round(normal) else "ice" if i < round(ice) else "rest"
        paths[kind] += f"M{i % 25 * 10} {i // 25 * 10}h7.5v7.5h-7.5z"
    marks = "".join(f'<path class="{kind}" d="{d}"/>' for kind, d in paths.items())
    return f'<svg class="hundred" viewBox="0 0 247.5 37.5" aria-hidden="true">{marks}</svg>'
