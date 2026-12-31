"""Clangz's own pieces: the white-silver panel, the printed signal path on PLAY, and the filter's
curve on SHAPE. PATCH 3 lists all eighteen inputs with a lamp for each one patched."""
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import geom as G

sys.path.insert(0, str(Path(os.getenv("MPC_SDK", G.ROOT.parents[1])) / "tools"))
from gen_ui import Obj, entry, obj  # noqa: E402

IDS = json.loads((Path(__file__).parent / "ids.json").read_text())
OSC, S = [G.L.O1, G.L.O2, G.L.O3, G.L.O4], 3
PLAIN = dict(o1cm=["OSC 2", "ENV 1", "OSC 4"], cm2=["KEY 1", "KEY 1 + BUS"], cm3=["OSC 2", "KEY 2", "KEY 2 + BUS"], cm4=["OSC 3", "FIXED", "BUS"])
LANE, TOP, JX, WX, WW, MX = 57, 4, 100, 122, 214, 350


def index(params):
    assert len(IDS) == len(params)
    for pid, names in PLAIN.items():                         # the panel's own words for the original's CM labels
        q = params[IDS.index(pid)]
        q["display"] = names[round(q["default"] * (len(names) - 1))]
        q["choices"] = names
    return {p: i for i, p in enumerate(IDS)}


def ground(s, n):
    """white-silver aluminium: fine level streaks, barely there"""
    rng = np.random.default_rng(5 + n)
    w, h = G.W * s, G.H * s
    streak = (rng.normal(0, 1, (h, w // 90 + 2)) * 40 + 128).clip(0, 255).astype(np.uint8)
    streak = np.asarray(Image.fromarray(streak).resize((w, h), Image.BILINEAR), float) - 128
    base = 243 + streak * .05 + rng.normal(0, 1.2, (h, w))
    return Image.fromarray(np.stack([base, base, base], -1).clip(0, 255).astype(np.uint8)).convert("RGBA")


def semi(z):
    return ImageFont.truetype(str(G.ROOT / "kit/fonts/BarlowSemiCondensed-SemiBold.ttf"), int(z))


def strip(w, h, n, draw):
    im = Image.new("RGBA", (w, h * n))
    for f in range(n):
        q = Image.new("RGBA", (w * S, h * S))
        draw(q, f)
        im.paste(q.resize((w, h), Image.LANCZOS), (0, f * h))
    return im


def dim(c, t):
    return tuple(int(14 + (v - 14) * t) for v in c)


def tri(p): return 1 - 4 * abs((p + .25) % 1 - .5)
def square(p): return .8 if p % 1 < .5 else -.8
def saw(p): return 2 * (p % 1) - 1


def blend(shapes, v, p):
    x = v * (len(shapes) - 1)
    i = min(len(shapes) - 2, int(x))
    return shapes[i](p) * (1 - x + i) + shapes[i + 1](p) * (x - i)


WAVES = [lambda f, p: [.8 if p % 1 < .2 else -.8, square(p), tri(p), saw(p), -saw(p)][f],
         lambda f, p: blend([tri, square, saw, lambda q: saw(2 * q)], f / 15, p),
         lambda f, p: blend([tri, square, saw, lambda q: saw(2 * q)], f / 15, p),
         lambda f, p: blend([square, tri], f / 15, p)]


def wave(k):
    h = 46

    def draw(im, f):
        pts = [((3 + (WW - 6) * t / 420) * S, (h / 2 - 17 * WAVES[k](f, 3 * t / 420 + 1e-4)) * S) for t in range(421)]
        halo = Image.new("RGBA", im.size)
        ImageDraw.Draw(halo).line(pts, fill=OSC[k] + (120,), width=6 * S, joint="curve")
        im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(3 * S)))
        ImageDraw.Draw(im).line(pts, fill=OSC[k] + (255,), width=int(2.6 * S), joint="curve")
    return strip(WW, h, 5 if k == 0 else 16, draw)


def level(k):
    def draw(im, f):
        d = ImageDraw.Draw(im)
        for i in range(10):
            lit = f > i
            hh = 8 + 2.6 * i
            d.rounded_rectangle((i * 7.2 * S, (40 - hh) * S, (i * 7.2 + 5) * S, 40 * S), 1.5 * S, fill=(OSC[k] if lit else dim(OSC[k], .16)) + (255,))
    return strip(74, 42, 11, draw)


def jack(d, x, y, s, colour):
    for r, c in ((10, (150, 151, 155)), (8, (66, 67, 71)), (5.5, (6, 6, 7))):
        d.ellipse(((x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s), fill=c + (255,))
    d.arc(((x - 10) * s, (y - 10) * s, (x + 10) * s, (y + 10) * s), 0, 360, fill=colour + (255,), width=int(1.8 * s))


def mid(k): return TOP + LANE * k + LANE / 2


def source(names, cord):
    """a pill with the source's name beside the jack; where the source is the oscillator above, its cord instead"""
    w, h, y1, y0 = 112, 2 * LANE, LANE * 1.5 - 11, LANE * .5 + 11

    def draw(im, f):
        d = ImageDraw.Draw(im)
        if f == 0 and cord is not None:
            p = [np.array(v, float) for v in ((JX, y0), (18, y0 - 2), (18, y1 + 2), (JX, y1))]
            pts = [tuple(S * ((1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t * t * (1 - t) * p[2] + t ** 3 * p[3])) for t in np.linspace(0, 1, 60)]
            d.line(pts, fill=dim(OSC[cord], .42) + (255,), width=9 * S, joint="curve")
            d.line(pts, fill=OSC[cord] + (255,), width=int(5.5 * S), joint="curve")
            for y in (y0, y1):
                d.rounded_rectangle(((JX - 20) * S, (y - 6) * S, (JX + 1) * S, (y + 6) * S), 3 * S, fill=(30, 30, 33, 255), outline=OSC[cord] + (255,), width=int(1.4 * S))
            return
        d.text(((JX - 17) * S, y1 * S), names[f], font=semi(21 * S), fill=(236, 236, 234, 255), anchor="rm")
    return strip(w, h, len(names), draw)


MODES, CUTS = 5, 17


def curve(m, w, h):
    """level against pitch: low-pass turning into band-pass, then high-pass"""
    def draw(im, f):
        fc, a = .06 + .88 * f / (CUTS - 1), m / (MODES - 1)
        pts = []
        for t in np.linspace(0, 1, 160):
            r = 2 ** ((t - fc) * 10)
            q = 1 / math.sqrt((1 - r * r) ** 2 + (r / 1.5) ** 2)
            lp, bp, hp = q, q * r / 1.5, q * r * r
            g = lp + (bp - lp) * a * 2 if a < .5 else bp + (hp - bp) * (a * 2 - 1)
            db = max(-30.0, 20 * math.log10(g + 1e-6))
            pts.append(((4 + (w - 8) * t) * S, (h * .30 - db / 30 * h * .62) * S))
        body = Image.new("RGBA", im.size)
        ImageDraw.Draw(body).polygon(pts + [((w - 4) * S, (h - 3) * S), (4 * S, (h - 3) * S)], fill=G.L.ORANGE + (54,))
        im.alpha_composite(body)
        d = ImageDraw.Draw(im)
        x = (4 + (w - 8) * fc) * S
        d.line((x, 4 * S, x, (h - 4) * S), fill=(255, 255, 255, 70), width=S)
        d.line(pts, fill=(255, 162, 84, 255), width=int(3 * S), joint="curve")
    return strip(w, h, CUTS, draw)


def filter_picture(K, tag, x, y, w, h):
    for m in range(MODES):
        file = K.asset("curve_%s_%d.png" % (tag, m), lambda: curve(m, w, h))
        seen = "IndexedEnabling/%d/%d/Parameter %d" % (m, MODES, IDS.index("fmode"))
        data = Obj([("version", 2), ("imageType", "FilmStrip"), ("colour", "0"), ("image", file), ("numFrames", CUTS), ("handleName", "Data")])
        K.kids.append(entry("curve %d" % m, "Image", data, "%d %d %d %d" % (x, y, w, h), "No", "Hide", "Always",
                            remap=[("Data", "Parameter %d" % IDS.index("fcut"))], invalidating=[seen]))
        if m == 0:                                           # the start sound is low-pass
            K.fg.alpha_composite(K.frame(file, CUTS, .6), (x, y))


ROWS = [("o1cv", "OSC 1", 0), ("o2cv", "OSC 2", 1), ("o3cv", "OSC 3", 2), ("o4cv", "OSC 4", 3), ("seqcv", "OSC 3+4", None), ("busx", "PITCH BUS", None),
        ("mixx", "MIXER", None), ("fin", "FILTER", None), ("fcvx", "CUTOFF", None), ("vcacv", "AMP", None), ("modin", "RING SOUND", None), ("modsrc", "RING MOD", None),
        ("outx", "OUTPUT", None), ("prein", "DRIVE", None), ("envtrig", "ENV 1+2", None), ("env2trig", "ENV 2", None), ("shtrig", "S&H", None), ("glidecv", "GLIDE", None)]


def lamp():
    im = Image.new("RGBA", (28 * S, 28 * S))
    d = ImageDraw.Draw(im)
    d.ellipse((2 * S, 2 * S, 26 * S, 26 * S), fill=(255, 130, 30, 120))
    im = im.filter(ImageFilter.GaussianBlur(3 * S))
    d = ImageDraw.Draw(im)
    d.ellipse((7 * S, 7 * S, 21 * S, 21 * S), fill=(255, 140, 40, 255))
    d.ellipse((10 * S, 9 * S, 16 * S, 14 * S), fill=(255, 224, 170, 255))
    return im.resize((28, 28), Image.LANCZOS)


SHOW = {}


def printed(d, page, s, text, ink):
    """PLAY: the signal path, printed on the panel as the old makers did. Solid lines carry sound, dashed ones only control:
    each oscillator can set the pitch of the one below it, and the envelopes work the filter and the amp."""
    if page.id != "PLAY":
        return
    ox, oy = G.L.CORDS[:2]
    thin, bold = int(1.8 * s), int(2.4 * s)

    def line(pts, dash=False, w=thin):
        pts = [((ox + x) * s, (oy + y) * s) for x, y in pts]
        if not dash:
            d.line(pts, fill=ink, width=w, joint="curve")
            return
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            n = max(1, round((math.hypot(xb - xa, yb - ya) / s + 3) / 8))
            for k in range(n):
                a, b = k / n, (k + .62) / n
                d.line((xa + (xb - xa) * a, ya + (yb - ya) * a, xa + (xb - xa) * b, ya + (yb - ya) * b), fill=ink, width=w)

    def head(x, y, dx, dy):
        d.polygon([((ox + x + a * dx + b * dy) * s, (oy + y + a * dy + b * dx) * s) for a, b in ((0, 0), (-10, 5), (-10, -5))], fill=ink)

    def box(x, y, w, name, icon=None):
        d.rectangle(((ox + x) * s, (oy + y) * s, (ox + x + w) * s, (oy + y + 60) * s), outline=ink, width=thin)
        text(d, ox + x + 10, oy + y + 30, name, 20, ink, "l", 0.8)
        if icon:
            line([(x + w - 52 + px * 42, y + 30 - py * 13) for px, py in icon], w=bold)

    tri_w = [(0, 0), (.125, 1), (.375, -1), (.625, 1), (.875, -1), (1, 0)]
    saw_w = [(0, -1), (.33, 1), (.33, -1), (.67, 1), (.67, -1), (1, 1), (1, -1)]
    sq_w = [(0, -1), (0, 1), (.25, 1), (.25, -1), (.5, -1), (.5, 1), (.75, 1), (.75, -1), (1, -1)]
    lp = [(0, .5), (.45, .5), (.58, 1), (.7, .4), (1, -1)]
    adsr = [(0, -1), (.2, 1), (.42, .1), (.72, .1), (1, -1)]
    rows = (6, 88, 170, 252)
    for y, name, icon in zip(rows, ("OSC 1", "OSC 2", "OSC 3", "OSC 4"), (tri_w, saw_w, sq_w, tri_w)):
        box(6, y, 126, name, icon)
    for y in rows[1:]:
        line([(69, y - 22), (69, y - 9)], True)
        head(69, y - 1, 0, 1)
        line([(132, y + 30), (162, y + 30)])
        head(171, y + 30, 1, 0)
    d.rectangle(((ox + 172) * s, (oy + 88) * s, (ox + 246) * s, (oy + 312) * s), outline=ink, width=thin)
    text(d, ox + 209, oy + 112, "MIXER", 20, ink, "m", 0.8)
    for k, up in enumerate((.25, .5, .7)):                        # three faders
        x, a, b = 190 + 19 * k, 142, 288
        line([(x, a), (x, b)])
        y = a + (b - a) * up
        d.rectangle(((ox + x - 7) * s, (oy + y - 4) * s, (ox + x + 7) * s, (oy + y + 4) * s), fill=ink)
    line([(246, 118), (272, 118)])
    head(281, 118, 1, 0)
    box(282, 6, 130, "ENV", adsr)
    box(282, 88, 130, "FILTER", lp)
    box(282, 170, 130, "AMP")
    d.ellipse(((ox + 344) * s, (oy + 188) * s, (ox + 368) * s, (oy + 212) * s), outline=ink, width=bold)       # ring modulator, then amplifier
    for q in (1, -1):
        line([(356 - 8, 200 - 8 * q), (356 + 8, 200 + 8 * q)], w=bold)
    line([(368, 200), (380, 200)], w=bold)
    line([(380, 186), (380, 214), (402, 200), (380, 186)], w=bold)
    box(282, 252, 130, "OUT")
    line([(356, 276), (366, 276), (378, 264), (378, 300), (366, 288), (356, 288), (356, 276)], w=bold)       # loudspeaker
    for q in (10, 18):
        d.arc(((ox + 378 - q) * s, (oy + 282 - q) * s, (ox + 378 + q) * s, (oy + 282 + q) * s), -48, 48, fill=ink, width=bold)
    line([(347, 66), (347, 79)], True)
    head(347, 87, 0, 1)
    line([(412, 36), (426, 36), (426, 200), (422, 200)], True)
    head(413, 200, -1, 0)
    for y in (148, 230):
        line([(347, y), (347, y + 13)])
        head(347, y + 21, 0, 1)
    line([(146, 24), (172, 24)])
    text(d, ox + 180, oy + 24, "SOUND", 20, ink, "l", 0.4)
    line([(146, 50), (174, 50)], True)
    text(d, ox + 180, oy + 50, "CONTROL", 20, ink, "l", 0.4)


def live(page, K):
    x0, y0, x1, y1 = G.L.CORDS
    if page.id == "SHAPE":
        a, b, c, e = G.L.CURVE
        filter_picture(K, "shape", a + 4, b + 6, c - a - 8, e - b - 12)
    elif page.id == "PATCH 3":
        a, b, c, e = G.L.BAY
        K.asset("lamp.png", lamp)
        d = ImageDraw.Draw(K.bg)
        for n, (dest, name, k) in enumerate(ROWS):
            x, y = a + 12 + 280 * (n // 9), b + 8 + 55 * (n % 9)
            col = OSC[k] if k is not None else (226, 226, 226)
            jack(d, x + 14, y + 26, 1, (120, 121, 125))
            d.text((x + 36, y + 26), name, font=semi(22), fill=col, anchor="lm")
            if n % 9:
                d.line((x, y - 1, x + 262, y - 1), fill=(44, 44, 48), width=1)
            K.text("mx_" + dest, x + 134, y + 6, 128, 40, 28, (255, 178, 104), "right")
            seen = "NonZero/Parameter %d" % IDS.index("mx_" + dest)
            K.kids.append(entry("lamp " + dest, "Image", obj(("version", 2), ("imageType", "Regular"), ("colour", "0"), ("image", "lamp.png")), "%d %d 28 28" % (x, y + 12), "No", "Hide",
                                "Always", remap=[("Data", seen)], invalidating=[seen]))


PROGRAM_MODE = [["m2", "m3", "m4", "mnoise"], ["fcut", "fres", "fmode", "fc1"], ["glide", "modu", "space", "vol"], ["a1", "d1", "s1", "d2"]]
SKIP = lambda pid: pid == "mxopen"     # noqa: E731  the old source list; every source is on a knob now
