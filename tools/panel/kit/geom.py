"""geom.py - where everything sits (1280 x 628), worked out from <Plugin>/layout.py. Set STUDY=Morsez or Moorz.
Painter, Blender bake and skin all read this file. No packages needed, so Blender's Python can import it."""
import importlib.util
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = os.environ["STUDY"]
DIR = ROOT / NAME
_s = importlib.util.spec_from_file_location("layout", DIR / "layout.py")
L = importlib.util.module_from_spec(_s)
_s.loader.exec_module(L)

W, H, PPU, TILT, PANEL_Z, CHEEK = 1280, 628, 100.0, 15.0, 0.42, 36
CT = math.cos(math.radians(TILT))
KNOB, CAP, SWEEP = (0.33, 0.37), 0.56, 270.0
HEADER_Y, COL_TOP, COL_BOT, TAB_H = 32, 64, 620, 26
ROW0, PITCH, CELL_H, WIN_H = 98, 129, 124, 42
CHASSIS = DIR / "chassis"


class Cell:
    def __init__(self, pid, label, box, narrow, colour, size):
        self.pid, self.label, self.box, self.colour, self.size = pid, label, box, colour, size
        x0, y0, x1, y1 = box
        k, n = (46, 90) if narrow else (50, 100)
        self.knob = (x0 + k, y0 + 66)
        self.name = (x0 + n + 3, y0 + 36)
        self.window = (x0 + n, y0 + 56, x1 - 9, y0 + 56 + WIN_H)


class Page:
    """columns: [(title, colour, frame, [Cell or key name])]; every column is one Q-Link group"""
    def __init__(self, d):
        self.d, self.id = d, d["id"]
        x, w = d.get("x", 44), d.get("w", 292)
        self.columns, self.cells = [], []
        self.keys = dict(d.get("keys", {}))            # pid -> dict(box, text, ...)
        self.glasses, self.frames, self.notes = d.get("glasses", []), d.get("frames", []), d.get("notes", [])
        for c, (title, colour, items) in enumerate(d["cols"]):
            fx = x + (w + 8) * c
            col = []
            for r, it in enumerate(items):
                pid, label = it[0], it[1]
                o = it[2] if len(it) > 2 else {}
                y = ROW0 + PITCH * r
                if "key" in o:                          # a switch in a knob's place, still on its Q-Link
                    self.keys[pid] = dict(o["key"], box=(fx + 16, y + 26, fx + w - 16, y + 98), text=label)
                    col.append(pid)
                    continue
                zero = o.get("zero")                   # a small key right of the read-out
                right = fx + w - 5 - (62 if zero else 0)
                cell = Cell(pid, label, (fx + 5, y, right, y + CELL_H), w < 240, o.get("c", colour), o.get("size", 28))
                if zero:
                    self.keys[zero] = dict(box=(fx + w - 65, y + 51, fx + w - 13, y + 103), text=o.get("zero_text", "0"), size=25)
                self.cells.append(cell)
                col.append(cell)
            self.columns.append((title, colour, (fx, COL_TOP, fx + w, COL_BOT), col))


PAGES = [Page(d) for d in L.PAGES]


def jacks():
    """[(input, x)], [(group label, x)], [divider x] of the strip in the header"""
    x, out, labels, lines = L.JACK_X, [], [], []
    for n, (label, dests) in enumerate(L.JACKS):
        if n:
            lines.append(x)
            x += 11
        labels.append((label, x))
        x += L.LABEL_W[n]
        for d in dests:
            out.append((d, x + L.JACK_W / 2.0))
            x += L.JACK_W
        x += 9
    return out, labels, lines


def switch(k):
    """lamp, lever and label of one switch. A pair is one lever between two halves; its lamps say which side is on"""
    x0, y0, x1, y1 = k["box"]
    n, of = k.get("of", (1, 1))
    if x1 - x0 > 200:
        return dict(lamp=(x1 - 26, (y0 + y1) / 2), lever=(x0 + 39, (y0 + y1) / 2 + 2), text=(x0 + 91, (y0 + y1) / 2, "l"))
    if x1 - x0 < 70:
        return dict(lamp=((x0 + x1) / 2, y0 + 15), lever=None, text=((x0 + x1) / 2, y1 - 11, "m"))
    if of == 2:
        return dict(lamp=(x1 - 46 if n else x0 + 46, y0 + 20), lever=None if n else (x1, y0 + 20), text=((x0 + x1) / 2, y1 - 12, "m"))
    return dict(lamp=(x0 + 28, y0 + 20), lever=(x0 + 72, y0 + 19), text=((x0 + x1) / 2, y1 - 12, "m"))
