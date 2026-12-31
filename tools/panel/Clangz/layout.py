"""Clangz in the Strataz layout, dressed as the 1970s suitcase synth: white-silver panel in a black case, thin boxes joined by
signal lines, a strip of chrome jacks (always empty), charcoal knobs, bat toggles and orange lamps.
Oscillator 1 is blue, 2 orange, 3 yellow, 4 teal, everywhere: tabs, read-outs, waves and cords. Everything else is black.
Parameter ids are spec.py's (plugins/Clangz/tools)."""
INK, PALE, ORANGE = (24, 24, 26), (246, 246, 244), (232, 112, 34)
O1, O2, O3, O4 = (138, 172, 255), (255, 150, 72), (246, 212, 92), (92, 216, 192)      # on glass
THEME = dict(ink=INK, soft=(58, 58, 62), line=(40, 40, 43), tabtext=(248, 248, 246),
             colours=dict(o1=(52, 82, 164), o2=(188, 78, 14), o3=(134, 100, 6), o4=(12, 110, 98)), badge=["o1", "o2", "o3", "o4"],
             wordmark=("script", 37, 0.5), warm=PALE,
             read=dict(o1=(184, 206, 255), o2=(255, 186, 130), o3=(252, 228, 150), o4=(156, 236, 220)),
             focus=(217, 100, 30), pointer=(250, 250, 246), back="ff1a1b1d")
MATERIALS = dict(panel=(243, 243, 243), knob=(50, 51, 54), cap=(12, 12, 13), rim=(44, 45, 48))
DESTS = ["o1cv", "o2cv", "o3cv", "o4cv", "seqcv", "busx", "mixx", "fin", "fcvx", "shtrig", "envtrig", "env2trig", "modin", "modsrc", "vcacv", "outx", "prein", "glidecv"]
BIPOLAR = {"mixup", "mixlo", "kfine", "o2tune", "o3tune", "o4tune", "fc1", "fc2", "fkb", "tune"} | {"md_" + d for d in DESTS}
MENU = {"sync"} | {"mx_" + d for d in DESTS}


def sw(r, n, text, pid, of=(1, 1)):
    x, w = 58 + 109 * n - (2 if of[0] else 0), 107 if of[1] > 1 else 105      # the two halves of one toggle touch
    return dict(box=(x, 474 + 72 * r, x + w, 536 + 72 * r), text=text, size=22, pid=pid, of=of)


def patch(*pairs):
    """source over amount, twice: one column of four Q-Links patches two inputs"""
    out = []
    for d, name, short, c in pairs:
        o = dict(c=c) if c else {}
        out += [("mx_" + d, name, o), ("md_" + d, short + " AMOUNT", o)]
    return out


def tog():
    return dict(key=dict(size=25))


CORDS = (58, 98, 490, 424)
CURVE = (58, 490, 322, 606)
BAY = (658, 98, 1222, 606)
JACKS = [("PITCH", ["o1cv", "o2cv", "o3cv", "o4cv", "seqcv", "busx"]), ("SOUND", ["mixx", "fin", "fcvx", "vcacv", "modin", "modsrc", "outx", "prein"]),
         ("TRIG", ["envtrig", "env2trig", "shtrig", "glidecv"])]
JACK_X, JACK_W, JACK_Y, LABEL_W = 318, 30, 32, (56, 62, 46)
FLOW = dict(PLAY=[508, 752, 996], OSC=[640, 940], SHAPE=[340], MIX=[340, 640])      # signal lines across the gaps between boxes
PAGES = [
    dict(id="PLAY", key=0, tab=0, sub="four oscillators that push each other", x=512, w=236, cols=[
        ("MIXER", None, [("m2", "OSC 2", dict(c="o2")), ("m3", "OSC 3", dict(c="o3")), ("m4", "OSC 4", dict(c="o4")), ("mnoise", "NOISE")]),
        ("FILTER", None, [("fcut", "CUTOFF"), ("fres", "RESONANCE"), ("fmode", "LP-BP-HP"), ("fc1", "OSC1/ENV2")]),
        ("OUT", None, [("glide", "GLIDE"), ("modu", "RING MOD"), ("space", "SPACE"), ("vol", "VOLUME")])],
        frames=[((44, 64, 504, 434), "SIGNAL PATH", None), ((44, 442, 504, 620), "SWITCHES", None)],
        keys={"range lo": sw(0, 0, "OSC1 LO", "o1range", (0, 2)), "range hi": sw(0, 1, "OSC1 HI", "o1range", (1, 2)),
              "vca 1": sw(0, 2, "AMP ENV1", "vca", (0, 2)), "vca 2": sw(0, 3, "AMP ENV2", "vca", (1, 2)),
              "cm2 kb": sw(1, 0, "OSC2 KEY", "cm2", (0, 2)), "cm2 bus": sw(1, 1, "OSC2 BUS", "cm2", (1, 2)),
              "glidesw": sw(1, 2, "GLIDE", "glidesw"), "rel": sw(1, 3, "RELEASE", "rel")}),
    dict(id="OSC", key=1, tab=0, sub="PITCH FROM picks what plays each one", cols=[
        ("OSC 1", "o1", [("o1cm", "PITCH FROM"), ("o1sens", "HOW MUCH"), ("o1tune", "TUNE", dict(zero="o1range", zero_text="HI")), ("o1wave", "WAVE")]),
        ("OSC 2", "o2", [("cm2", "PITCH FROM"), ("o2oct", "OCTAVE"), ("o2tune", "TUNE"), ("o2col", "WAVE")]),
        ("OSC 3", "o3", [("cm3", "PITCH FROM"), ("o3oct", "OCTAVE"), ("o3tune", "TUNE"), ("o3col", "WAVE")]),
        ("OSC 4", "o4", [("cm4", "PITCH FROM"), ("o4oct", "OCTAVE"), ("o4tune", "TUNE"), ("o4col", "WAVE")])]),
    dict(id="PITCH", key=2, tab=0, sub="the pitch bus and the keyboard", cols=[
        ("PITCH BUS", None, [("mixup", "OSC 1 / ENV 1"), ("mixlo", "OSC 4 / S&H"), ("rate", "S&H RATE"), ("sync", "S&H SYNC")]),
        ("KEYBOARD", None, [("kpo", "KEYS PER OCT"), ("kfine", "FINE STRETCH"), ("glide", "GLIDE"), ("glidesw", "GLIDE ON", tog())]),
        ("TUNING", None, [("tune", "FINE TUNE"), ("drift", "DRIFT"), ("bend", "BEND RANGE"), ("o1range", "OSC 1 RANGE", dict(c="o1"))])],
        frames=[((944, 64, 1236, 620), "GOOD TO KNOW", None)],
        notes=[(962, 126, ["*PITCH BUS", "Middle is off. Turn left for", "the first name, right for", "the second. It bends any", "oscillator set to BUS.", "",
                           "*KEYS PER OCT", "12 is normal. Higher packs", "smaller steps on the keys.", "", "*TWO KEYS", "The lowest is KEY 1, the", "highest is KEY 2."])]),
    dict(id="SHAPE", key=3, tab=0, sub="filter and envelopes", cols=[
        ("FILTER", None, [("fcut", "CUTOFF"), ("fres", "RESONANCE"), ("fmode", "LP-BP-HP")]),
        ("CUTOFF MOVED BY", None, [("fc1", "OSC 1 / ENV 2"), ("fc2", "OSC 4 / S&H"), ("fkb", "KEY 1 / KEY 2")]),
        ("ENV 1", None, [("a1", "ATTACK"), ("d1", "DECAY"), ("s1", "SUSTAIN"), ("vca", "AMP USES")]),
        ("ENV 2", None, [("a2", "ATTACK"), ("d2", "DECAY"), ("s2", "SUSTAIN"), ("rel", "RELEASE", tog())])],
        glasses=[CURVE], notes=[(362, 510, ["Middle is off. Turn left for", "the first name, right for", "the second."])]),
    dict(id="MIX", key=4, tab=0, sub="levels, drive and room", cols=[
        ("MIXER", None, [("m2", "OSC 2", dict(c="o2")), ("m3", "OSC 3", dict(c="o3")), ("m4", "OSC 4", dict(c="o4")), ("mnoise", "NOISE / EXT")]),
        ("DIRT", None, [("modu", "RING MOD"), ("extlv", "DRIVE LEVEL"), ("preamp", "DRIVE GAIN")]),
        ("OUTPUT", None, [("velamp", "VELOCITY"), ("space", "SPACE"), ("ssize", "SPACE SIZE"), ("vol", "VOLUME")])],
        frames=[((944, 64, 1236, 620), "GOOD TO KNOW", None)],
        notes=[(362, 512, ["DRIVE LEVEL blends in", "the overdriven sound."]),
               (962, 126, ["*RING MOD", "Halfway is tremolo, three", "quarters is ring, full is", "overdriven ring. OSC 4", "is the second signal.", "",
                           "*NOISE / EXT", "Noise, or what you patch", "to MIXER IN."])]),
    dict(id="PATCH 1", key=5, tab=0, sub="what bends the pitch", cols=[
        ("OSC 1 + 2", None, patch(("o1cv", "OSC 1 FROM", "OSC 1", "o1"), ("o2cv", "OSC 2 FROM", "OSC 2", "o2"))),
        ("OSC 3 + 4", None, patch(("o3cv", "OSC 3 FROM", "OSC 3", "o3"), ("o4cv", "OSC 4 FROM", "OSC 4", "o4"))),
        ("SEQ + BUS", None, patch(("seqcv", "OSC 3+4 FROM", "OSC 3+4", None), ("busx", "BUS FROM", "BUS", None)))],
        frames=[((944, 64, 1236, 620), "HOW TO PATCH", None)],
        notes=[(962, 126, ["*1. FROM", "Turn the knob to pick a", "source. Double tap for", "the whole list.", "", "*2. AMOUNT", "How much. Left of the", "middle turns it over.", "",
                           "*INTERNAL", "No cord: wired as it", "left the factory."])]),
    dict(id="PATCH 2", key=5, tab=1, sub="what feeds the sound", cols=[
        ("MIXER + FILTER", None, patch(("mixx", "MIXER IN", "MIXER", None), ("fin", "FILTER IN", "FILTER", None))),
        ("CUTOFF + AMP", None, patch(("fcvx", "CUTOFF FROM", "CUTOFF", None), ("vcacv", "AMP FROM", "AMP", None))),
        ("RING MOD", None, patch(("modin", "SOUND IN", "SOUND", None), ("modsrc", "MOD FROM", "MOD", None))),
        ("OUTPUT + DRIVE", None, patch(("outx", "OUTPUT IN", "OUTPUT", None), ("prein", "DRIVE IN", "DRIVE", None)))]),
    dict(id="PATCH 3", key=5, tab=2, sub="what fires, and every cord at a glance", cols=[
        ("ENVELOPES", None, patch(("envtrig", "ENV 1+2 FROM", "ENV 1+2", None), ("env2trig", "ENV 2 FROM", "ENV 2", None))),
        ("S&H + GLIDE", None, patch(("shtrig", "S&H FROM", "S&H", None), ("glidecv", "GLIDE FROM", "GLIDE", None)))],
        frames=[((644, 64, 1236, 620), "ALL CORDS", None)], glasses=[BAY]),
]
