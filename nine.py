"""Die Ziffer 9 aus genau so vielen Punkten, wie es am schlimmsten Tag Einsätze gab."""
import csv

import numpy as np
import shapely
from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from shapely import affinity
from shapely.ops import nearest_points

from config import OUT, ROOT

STEPS = np.linspace(0, 1, 13)[1:]
LATTICE, TILT = 26, 45     # Grad: Ausrichtung des Punktgitters, endgültige Neigung
EDGE, SPACING = .5, 1.04   # Abstand der Randpunkte vom Umriss und voneinander


def outline(char="9", name="BarlowSemiCondensed-Bold.ttf"):
    font = TTFont(ROOT / "fonts" / name)
    glyphs = font.getGlyphSet()
    pen = DecomposingRecordingPen(glyphs)
    glyphs[font.getBestCmap()[ord(char)]].draw(pen)
    shape, ring = shapely.Polygon(), []
    for step, args in pen.value:
        if step in ("moveTo", "lineTo"):
            ring.append(args[0])
        elif step == "qCurveTo":
            for control, end in decomposeQuadraticSegment(args):
                a, b, c = map(np.array, (ring[-1], control, end))
                ring += [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t ** 2 * c) for t in STEPS]
        elif step == "closePath":
            shape, ring = shape.symmetric_difference(shapely.Polygon(ring)), []
    return affinity.scale(shape, 1, -1, origin=(0, 0))


def turn(points, degrees):
    t = np.radians(degrees)
    return points @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])


def rim(shape):
    """Punkte in gleichem Abstand am Umriss entlang, an jeder Ecke einer."""
    found = []
    inner = shape.buffer(-EDGE, join_style="mitre")
    for ring in (inner.exterior, *inner.interiors):
        c = np.array(ring.simplify(.01).coords)[:-1]
        a, b = c - np.roll(c, 1, 0), np.roll(c, -1, 0) - c
        bend = np.abs(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1)))
        corners = np.flatnonzero(bend > .9) if (bend > .9).any() else np.array([0])
        line = shapely.LinearRing(np.roll(c, -corners[0], 0))
        stops = sorted(line.project(shapely.Point(c[j])) for j in corners)
        stops = [0, *stops[1:], line.length]
        for start, end in zip(stops, stops[1:]):
            n = max(1, round((end - start) / SPACING))
            found += [line.interpolate(start + (end - start) * i / n).coords[0] for i in range(n)]
    return np.array(found)


def lattice(core, count, rng):
    """Dreiecksgitter mit der Weite, bei der genau count Punkte hineinpassen."""
    i, j = np.meshgrid(np.arange(-80, 80), np.arange(-80, 80))
    for width in np.linspace(1.12, .94, 600):
        grid = np.stack([(i + j / 2) * width, j * width * 3 ** .5 / 2], -1).reshape(-1, 2)
        grid = turn(grid, LATTICE) + rng.uniform(0, 1, 2)
        grid = grid[shapely.contains_xy(core, grid)]
        if len(grid) == count:
            return grid
    raise ValueError("kein passendes Gitter")


def dots(count):
    """Jeder Punkt bekommt die Fläche 1: außen eine Perlenreihe, innen ein entspanntes Gitter."""
    shape = affinity.rotate(outline(), LATTICE)
    factor = (count / shape.area) ** .5
    shape = affinity.scale(shape, factor, factor, origin=(0, 0))
    left, top, right, bottom = shape.bounds
    shape = affinity.translate(shape, -left, -top)
    fixed = rim(shape)
    free = lattice(shape.buffer(-EDGE - .62), count - len(fixed), np.random.default_rng(9))

    grid = np.stack(np.meshgrid(np.arange(0, right - left, .1), np.arange(0, bottom - top, .1)), -1).reshape(-1, 2)
    grid = grid[shapely.contains_xy(shape, grid)]
    cells = shapely.points(grid)
    for _ in range(30):
        near = shapely.STRtree(shapely.points(np.vstack([fixed, free]))).nearest(cells)
        size = np.bincount(near, minlength=count)
        free = np.stack([np.bincount(near, grid[:, i], count) / size for i in (0, 1)], 1)[len(fixed):]

    room, own = shape.buffer(-EDGE - .5), np.arange(len(free))
    for step in range(4000):  # zu nahe Paare schieben sich auseinander
        gap = free[:, None] - np.vstack([fixed, free])
        far = np.sqrt((gap ** 2).sum(-1))
        far[own, len(fixed) + own] = 9
        push = np.clip((1.06 if step < 3000 else 1.02) - far, 0, None) / far
        free = free + .3 * (gap * push[..., None]).sum(1)
        for i in np.flatnonzero(~shapely.contains_xy(room, free)):
            free[i] = nearest_points(room, shapely.Point(free[i]))[0].coords[0]
    spots = turn(np.vstack([fixed, free]), TILT - LATTICE)
    return spots - spots.min(0)


def main():
    with (OUT / "tage.csv").open() as f:
        worst = max(int(row["falls"]) for row in csv.DictReader(f))
    with (OUT / "neun.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["x", "y"])
        writer.writerows([f"{x:.3f}", f"{y:.3f}"] for x, y in dots(worst))


if __name__ == "__main__":
    main()
