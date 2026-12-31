"""Clangz engine measurements. python tests/test.py [name ...]  (no name = all). Builds tests/shim.cpp first."""
import json
import os
import subprocess
import sys
import time
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ZIG = ROOT.parents[1] / '.sdk-tools' / 'zigenv' / 'Lib' / 'site-packages' / 'ziglang' / 'zig.exe'
TMP = ROOT / 'build' / 'tmp'
TMP.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, TMP=str(TMP), TEMP=str(TMP), ZIG_LOCAL_CACHE_DIR=str(TMP / 'zc'), ZIG_GLOBAL_CACHE_DIR='F:/zigcache')
sys.path.insert(0, str(ROOT / 'tools'))
import spec   # noqa: E402
spec.write()
subprocess.run([str(ZIG), 'c++', '-O2', '-std=c++17', '-shared', '-I', str(ROOT.parents[1] / 'framework'), '-o', str(TMP / 'shim.dll'), str(ROOT / 'tests' / 'shim.cpp')], check=True, env=env)
sys.path.insert(0, str(ROOT / 'tests'))
from lib import PROGRAMS, SR, Syn, db, loud   # noqa: E402

FAILS = []


def check(ok, text):
    print(('ok   ' if ok else 'FAIL ') + text)
    if not ok:
        FAILS.append(text)


# one plain oscillator straight through an open filter
def plain(n=2, **kw):
    base = dict(m2=10 if n == 2 else 0, m3=10 if n == 3 else 0, m4=10 if n == 4 else 0, fcut=10, fres=0, fc1=0, fkb=0,
                o2col=0, o3col=0, o4col=10, a1=0, s1=10, preamp=0, o4oct='0')
    base.update(kw)
    return Syn(**base)


def freq(x, sr=SR):
    """Fundamental from a long FFT with parabolic interpolation on the lowest strong peak."""
    n = len(x)
    X = np.abs(np.fft.rfft(x * np.hanning(n), 8 * n))
    top = X.max()
    k = int(np.argmax(X > 0.3 * top))
    while X[k + 1] > X[k]:
        k += 1
    a, b, c = np.log(X[k - 1:k + 2] + 1e-20)
    return (k + 0.5 * (a - c) / (a - 2 * b + c)) * sr / (8 * n)


def cents(f, ref):
    return 1200 * np.log2(f / ref)


def t_tuning():
    worst = 0
    for kpo in (12, 17, 19, 24, 31, 41, 53, 60):
        for note in (41 - 12, 41, 53, 65, 77):
            want = 87.3071 * 2 ** ((note - 41) / kpo)
            s = plain(kpo=kpo)
            s.on(note)
            s.run(0.2)
            l, _ = s.run(2.0)
            worst = max(worst, abs(cents(freq(l), want)))
    check(worst < 1.0, 'tuning, 8 keys-per-octave settings x 5 keys: worst %.3f cents' % worst)
    s = plain(kpo=12, kfine=5)
    s.on(65); s.run(0.2)
    l, _ = s.run(2.0)
    check(abs(cents(freq(l), 87.3071 * 2 ** (24 / 13.2))) < 1, 'Keys Fine +5 = 13.2 keys per octave: %.2f Hz' % freq(l))
    for name, kw, mult in (('octave -1', dict(o2oct='-1'), .5), ('octave +1', dict(o2oct='+1'), 2), ('tune +12', dict(o2tune=12), 2),
                           ('tune -12', dict(o2tune=-12), .5), ('fine +100 ct', dict(tune=100), 2 ** (1 / 12))):
        s = plain(**kw)
        s.on(65); s.run(0.2)
        l, _ = s.run(1.0)
        check(abs(cents(freq(l), 349.228 * mult)) < 1, 'OSC 2 %s: %.2f Hz' % (name, freq(l)))


def harmonics(x, f0, count=6):
    n = len(x)
    X = np.abs(np.fft.rfft(x * np.blackman(n)))
    out = []
    for h in range(1, count + 1):
        k = int(round(h * f0 * n / SR))
        out.append(X[k - 3:k + 4].max())
    return [db(v / out[0]) if out[0] > 0 else 0 for v in out]


def t_colour():
    for c, name in ((0, 'triangle'), (10 / 3, 'square'), (20 / 3, 'saw'), (8.33, 'half double'), (10, 'double saw')):
        s = plain(o2col=c)
        s.on(53); s.run(0.3)
        l, _ = s.run(1.0)
        h = harmonics(l, 174.614)
        txt = 'colour %4.1f (%s): H1..H6 %s dB, level %.1f dB' % (c, name, ' '.join('%.0f' % v for v in h), loud(l))
        if name == 'triangle':
            ok = h[1] < -40 and abs(h[2] + 19.1) < 2.5
        elif name == 'square':
            ok = h[1] < -40 and abs(h[2] + 9.5) < 1.5
        elif name == 'saw':
            ok = abs(h[1] + 6) < 1.5 and abs(h[2] + 9.5) < 1.5
        elif name == 'double saw':
            f = freq(l)
            ok = abs(cents(f, 349.228)) < 2
            txt = 'colour 10.0 (double saw): fundamental %.1f Hz (one octave up), level %.1f dB' % (f, loud(l))
        else:
            ok = -10 < h[1] < 20
        check(ok, txt)
    s = plain(n=4, o4col=0)
    s.on(53); s.run(0.2)
    a = harmonics(s.run(1.0)[0], 174.614)
    s = plain(n=4, o4col=10)
    s.on(53); s.run(0.2)
    b = harmonics(s.run(1.0)[0], 174.614)
    check(abs(a[2] + 9.5) < 1.5 and abs(b[2] + 19) < 2.5, 'OSC 4 colour: square H3 %.1f, triangle H3 %.1f dB' % (a[2], b[2]))


def response(mode, fcut=5, res=0):
    """Magnitude response from the noise source (difference against the filter wide open in LP)."""
    def one(**kw):
        s = plain(m2=0, mnoise=5, **kw)
        s.on(53); s.run(0.2)
        l, _ = s.run(6.0)
        n = 4096
        w = np.hanning(n)
        P = sum(np.abs(np.fft.rfft(l[i:i + n] * w)) ** 2 for i in range(0, len(l) - n, n // 2))
        return P
    ref = one(fcut=10, fmode=0)
    P = one(fcut=fcut, fmode=mode, fres=res)
    f = np.fft.rfftfreq(4096, 1 / SR)
    return f, 10 * np.log10(P / ref)


def at(f, m, hz):
    band = (f > hz * 0.93) & (f < hz * 1.07)
    return float(np.mean(m[band]))


def t_filter():
    fc = 565.7
    f, lp = response(0)
    _, bp = response(5)
    _, hp = response(10)
    for name, m in (('LP', lp), ('BP', bp), ('HP', hp)):
        print('     %s re open: 71 Hz %.1f, 141 %.1f, 566 %.1f, 2263 %.1f, 4525 %.1f dB' % (name, at(f, m, 71), at(f, m, 141), at(f, m, fc), at(f, m, fc * 4), at(f, m, fc * 8)))
    s2 = at(f, lp, fc * 8) - at(f, lp, fc * 4)
    check(-14 < s2 < -10, 'LP slope %.1f dB/octave (12 expected)' % s2)
    s3 = at(f, hp, 71) - at(f, hp, 141)
    check(-14 < s3 < -10, 'HP slope %.1f dB/octave' % s3)
    check(at(f, bp, fc) - at(f, bp, fc / 8) > 14 and at(f, bp, fc) - at(f, bp, fc * 8) > 14, 'BP falls on both sides')
    _, mid = response(2.5)
    check(at(f, bp, 71) < at(f, mid, 71) < at(f, lp, 71), 'mode 2.5 lies between LP and BP at 71 Hz')
    _, q = response(0, res=10)
    check(at(f, q, fc) - at(f, q, 71) > 20, 'resonance peak %.1f dB over the pass band; pass band %.1f dB (level falls)' %
          (at(f, q, fc) - at(f, q, 71), at(f, q, 71)))
    s = plain(m2=10, fres=10, fcut=5)
    s.on(53); s.run(1.0)
    s.set(m2=0); s.run(0.5)
    l, _ = s.run(1.0)
    check(loud(l) < -70, 'no self oscillation: %.0f dB with the mixer closed at full resonance' % loud(l))
    # full tracking: dial 0 (middle) puts the peak on the played note
    worst = 0
    for note in (53, 65, 77):
        s = plain(m2=0, mnoise=5, fres=10, fcut=5, fkb=5)
        s.on(note); s.run(0.2)
        l, _ = s.run(4.0)
        X = np.abs(np.fft.rfft(l * np.hanning(len(l))))
        fr = np.fft.rfftfreq(len(l), 1 / SR)
        X = np.convolve(X * X, np.ones(21) / 21, 'same')
        peak = fr[np.argmax(X)]
        worst = max(worst, abs(cents(peak, 87.3071 * 2 ** ((note - 41) / 12))))
    check(worst < 60, 'full keyboard tracking: resonance peak within %.0f cents of the note' % worst)


def t_sampler():
    for k, hz in ((0, 0.2), (5, 2.83), (10, 40.0)):
        s = plain(rate=k, o1range='HI', o1tune=3.1, o1wave='Tri')
        s.on(53)
        sec = 40 if k == 0 else 6
        last, times = None, []
        for i in range(int(sec / 0.005)):
            s.run(0.005)
            v = s.peek(2)
            if last is not None and v != last:
                times.append(i * 0.005)
            last = v
        got = (len(times) - 1) / (times[-1] - times[0])
        check(abs(got / hz - 1) < 0.03, 'S&H rate knob %g: %.3f Hz (want %.3f)' % (k, got, hz))


def t_modulator():
    fc, fm = 349.228, 87.307
    out = {}
    for mod in (0, 5, 7.5, 10):
        s = plain(o2col=0, modu=mod, o4oct='-1', o4col=10, cm4='CM 3', cm3='CM 2', o3oct='-1')
        # carrier = OSC 2 two octaves up, modulator = OSC 4 at the key
        s.set(o2oct='+1', o3tune=0, o4tune=0)
        s2 = s
        s2.on(53)
        s2.run(0.3)
        l, _ = s2.run(1.0)
        n = len(l)
        X = np.abs(np.fft.rfft(l * np.blackman(n)))
        def amp(hz):
            k = int(round(hz * n / SR))
            return X[k - 3:k + 4].max()
        c = amp(fc)
        side = amp(fc + 87.307)
        out[mod] = (c, side, loud(l))
    # modulator frequency here is OSC 4 at 87.3 Hz
    c0, s0, _ = out[0]
    print('     modulator 0 / .5 / .75 / 1: carrier %s, side %s, level %s' % (
        ' '.join('%.1f' % db(v[0] / c0) for v in out.values()), ' '.join('%.1f' % db(v[1] / c0) for v in out.values()),
        ' '.join('%.1f' % v[2] for v in out.values())))
    check(db(s0 / c0) < -60, 'modulator 0: no sidebands')
    check(abs(db(out[5][1] / out[5][0]) + 6) < 1.5, 'modulator 1/2: tremolo/AM, sidebands %.1f dB under the carrier (-6 = full AM)' % db(out[5][1] / out[5][0]))
    check(db(out[7.5][0] / out[7.5][1]) < -30, 'modulator 3/4: ring mod, carrier %.0f dB under the sidebands' % db(out[7.5][0] / out[7.5][1]))
    check(out[10][2] > out[7.5][2] + 2, 'modulator 1: overdriven, %.1f dB louder than 3/4' % (out[10][2] - out[7.5][2]))


def t_duo():
    s = plain()
    def keys():
        s.run(0.05)
        return (round(41 + 12 * s.peek(0)), round(41 + 12 * s.peek(1)))
    s.on(60); a = keys()
    s.on(72); b = keys()
    s.on(48); c = keys()
    s.on(65); d = keys()
    s.off(48); e = keys()
    s.off(72); f = keys()
    s.off(60, 65); g = keys()
    check([a, b, c, d, e, f, g] == [(60, 60), (60, 72), (48, 72), (48, 72), (60, 72), (60, 65), (65, 65)],
          'duophonic low/high: %s' % [a, b, c, d, e, f, g])
    s = plain(m3=10, m2=0, cm3='KB 2', o3col=0)
    s.on(53, 69); s.run(0.2)
    l, _ = s.run(1.0)
    check(abs(cents(freq(l), 440)) < 2, 'CM3 = KB 2: OSC 3 plays the high key (%.1f Hz)' % freq(l))
    s = plain()
    s.on(53); s.run(0.1); s.off(53); s.run(0.5)
    s2 = plain(glide=5)
    s2.on(41); s2.run(0.1); s2.on(65); s2.off(41); s2.run(0.25)
    mid = s2.peek(0)
    s2.run(0.4)
    check(0.7 < mid < 1.3 and abs(s2.peek(0) - 2) < 1e-3, 'glide 5 = 0.25 s per octave: %.2f octaves after 0.25 s, then %.2f' % (mid, s2.peek(0)))
    s3 = plain()
    s3.on(53); s3.run(0.2)
    lib_ = s3
    lib_.off(53); lib_.run(2.0)
    l, _ = lib_.run(1.0)
    check(np.abs(l).max() < 1e-4, 'silent after release: peak %.1e' % np.abs(l).max())


def t_envelopes():
    s = plain(a1=0, d1=6, s1=0, rel='On')
    s.on(53); s.run(0.02); s.off(53)
    l, _ = s.run(0.3)
    check(np.abs(l[int(.05 * SR):int(.1 * SR)]).max() > 0.02, 'sustain switch On: release at the decay rate')
    s = plain(a1=0, d1=6, s1=10, rel='Off')
    s.on(53); s.run(0.1); s.off(53)
    l, _ = s.run(0.3)
    check(np.abs(l[int(.1 * SR):]).max() < 2e-3, 'sustain switch Off: cut at once')
    s = plain(a1=6, s1=10, rel='On')
    s.on(53); s.run(0.005); s.off(53); s.run(0.15)
    check(s.peek(3) > 0.15, 'a short tap still runs the attack (%.2f)' % s.peek(3))


def t_matrix():
    n = len(spec.SOURCES)
    worst, silent_all = 0, []
    for d, label, _ in spec.DESTS:
        s = Syn(m4=7, mnoise=3, fres=8, modu=8, extlv=7, preamp=8, o1sens=10, o1cm='OSC4/EXT', cm2='KB1+MIX', fc2=4,
                mixlo=5, glide=3, space=4, velamp=3, **{'md_' + d: 100})
        s.on(48, 67)
        changed = False
        base = None
        for i in range(n):
            s.set(**{'mx_' + d: spec.SOURCES[i]})
            s.run(0.05)
            l, r = s.run(30.0 / n)
            x = np.abs(np.concatenate([l, r]))
            worst = max(worst, x.max() if np.isfinite(x).all() else 1e9)
    # every destination patched at once, many random patchings
    rng = np.random.default_rng(3)
    for k in range(60):
        s = Syn(program=int(rng.integers(len(PROGRAMS))), fres=10, extlv=8, preamp=10)
        s.set(**{'mx_' + d: spec.SOURCES[int(rng.integers(n))] for d, _, _ in spec.DESTS})
        s.set(**{'md_' + d: float(rng.choice([-100, 100])) for d, _, _ in spec.DESTS})
        s.on(int(rng.integers(20, 100)), int(rng.integers(20, 100)))
        l, r = s.run(2.0)
        x = np.abs(np.concatenate([l, r]))
        worst = max(worst, x.max() if np.isfinite(x).all() else 1e9)
    check(worst <= 0.98, 'matrix: %d destinations x %d sources, 30 s each, plus 60 full random patchings: peak %.3f, all finite' %
          (len(spec.DESTS), n, worst))


def t_routes():
    """Every destination must be able to change the sound from some source."""
    base = dict(m4=3, mnoise=2, modu=6, extlv=5, o1sens=6, o1cm='OSC4/EXT', cm2='KB1+MIX', fc2=-4, mixlo=-4, o1range='HI', fc1=-3,
                o1tune=3, glide=5, rate=8, fcut=5, fres=5, a2=4, s2=3)
    dead = []
    for d, label, _ in spec.DESTS:
        def play(src):
            s = Syn(**dict(base, mixlo=4) if d == 'shtrig' else dict(base, vca='ENV 2') if d == 'env2trig' else base)
            s.set(**{'mx_' + d: src})
            s.on(48); s.run(0.3); s.on(67); l, _ = s.run(1.0); s.off(48, 67); l2, _ = s.run(0.3)
            return np.concatenate([l, l2])
        a = play('Internal')
        diff = max(np.sqrt(np.mean((play(src) - a) ** 2)) for src in ('Env 1', 'Osc 3', 'S&H Clock', '-10 V'))
        if diff < 1e-3:
            dead.append(label)
    check(not dead, 'every matrix destination changes the sound: dead %s' % dead)


def t_alias():
    """Plain shapes high up: energy away from the harmonics."""
    for name, col in (('saw', 6.6667), ('square', 3.3333), ('double saw', 10)):
        worst = -200
        for note in (89, 101):
            s = plain(o2col=col)
            s.on(note); s.run(0.3)
            l, _ = s.run(1.0)
            n = len(l)
            X = np.abs(np.fft.rfft(l * np.blackman(n))) ** 2
            f = np.fft.rfftfreq(n, 1 / SR)
            f0 = 87.3071 * 2 ** ((note - 41) / 12)
            harm = np.abs(f - np.round(f / f0) * f0) < 8
            sel = (f > 30) & (f < 16000)
            worst = max(worst, 10 * np.log10(X[sel & ~harm].sum() / X[sel & harm].sum() + 1e-20))
        check(worst < -45, 'aliasing, %s at notes 89 and 101, below 16 kHz: %.0f dB' % (name, worst))
    # audio-rate FM and filter FM against the same patch rendered at 4x the host rate
    for name, kw in (('pitch FM from OSC 3', dict(mx_o2cv='Osc 3', md_o2cv=30, cm3='CM 2', o3tune=7)),
                     ('filter FM from OSC 1', dict(fc1=-4, o1range='HI', o1tune=8, fres=6, fcut=6))):
        spectra = []
        for sr in (SR, SR * 4):
            s = plain(sr=sr, o2col=6.6667, **kw) if False else Syn(sr=sr, m2=10, m3=0, fcut=10 if 'fc1' not in kw else 6, fc1=kw.get('fc1', 0), fkb=0,
                                                              o2col=6.6667, a1=0, s1=10, preamp=0)
            s.set(**kw)
            s.on(65); s.run(0.3)
            l, _ = s.run(1.0)
            n = len(l)
            X = np.abs(np.fft.rfft(l * np.hanning(n))) / n
            spectra.append(X[:12000])      # 1 Hz bins up to 12 kHz
        a, b = [np.array([np.sum(x[i:i + 100] ** 2) for i in range(0, 12000, 100)]) for x in spectra]
        err = 10 * np.log10(np.sum((np.sqrt(a) - np.sqrt(b)) ** 2) / np.sum(b) + 1e-20)
        check(err < -20, 'audio-rate %s: spectrum differs %.0f dB from a 4x-rate render (100 Hz bands, to 12 kHz)' % (name, err))


def t_low():
    """Low notes: stacked oscillators must add, not cancel."""
    worst = 99
    for c2, c3 in ((6.6667, 6.6667), (3.3333, 6.6667), (0, 6.6667), (0, 3.3333)):
        for note in (29, 36, 41):
            f0 = 87.3071 * 2 ** ((note - 41) / 12)
            vals = []
            for m3 in (0, 7):
                s = plain(m2=7, m3=m3, o2col=c2, o3col=c3, cm3='CM 2')
                for _ in range(3):
                    s.on(note); s.run(0.3); s.off(note); s.run(0.4)
                s.on(note); s.run(0.2)
                l, _ = s.run(2.0)
                X = np.abs(np.fft.rfft(l * np.hanning(len(l))))
                k = int(round(f0 * len(l) / SR))
                vals.append(X[k - 2:k + 3].max())
            worst = min(worst, db(vals[1] / vals[0]))
    check(worst > 3, 'low notes: a second oscillator adds at least %.1f dB to the fundamental' % worst)


def t_clicks():
    """A quiet held sine; every parameter is stepped. A lone step in the second difference is a click."""
    base = dict(vol=7)
    s = plain(o2col=0, space=0)
    s.on(53); s.run(0.5)
    bad = []
    for pid, p in spec.params.items():
        if pid in ('mxopen',):
            continue
        s = plain(o2col=0, fcut=8, o2tune=0)
        s.on(53); s.run(0.4)
        a = s.run(0.25)[0]
        v0 = None
        if p['choices']:
            new = p['choices'][(int(p['default']) + 1) % len(p['choices'])]
        else:
            new = p['lo'] if p['default'] > (p['lo'] + p['hi']) / 2 else p['hi']
        s.set(**{pid: new})
        b = s.run(0.25)[0]
        x = np.concatenate([a, b, s.run(0.1)[0]])
        dd = np.abs(np.diff(x, 2))
        edge = len(a)
        near = dd[edge - 100:edge + 900].max()
        usual = max(np.percentile(dd[:edge - 200], 99.9), np.percentile(dd[edge + 2000:], 99.9), 1e-6)
        if near > 6 * usual and near > 0.004:
            bad.append((pid, round(float(near), 4), round(float(near / usual), 1)))
    check(not bad, 'clicks on stepping each parameter of a held note: %s' % bad)
    bad = []
    from lib import lib
    for k in range(len(PROGRAMS)):
        s = plain(o2col=0)
        s.on(53); s.run(0.4)
        a = s.run(0.2)[0]
        lib.cz_program(s.h, k)
        b = s.run(0.4)[0]
        dd = np.abs(np.diff(np.concatenate([a, b]), 2))
        # a step bigger than anything in the old sound, the new sound's start and its steady state
        usual = max(dd[:len(a)].max(), dd[len(a) + 700:].max(), 0.004)
        got = dd[len(a):len(a) + 700].max()
        if got > 1.6 * usual:
            bad.append((PROGRAMS[k][0], round(float(got), 4), round(float(got / usual), 1)))
    check(not bad, 'preset pick fades out before swapping: %s' % bad)


def t_cpu():
    worst, name = 0, ''
    for k in range(len(PROGRAMS)):
        u = 1e9
        for _ in range(3):
            s = Syn(program=k)
            s.on(48, 67)
            t = time.perf_counter()
            s.run(2.0, block=512)
            u = min(u, (time.perf_counter() - t) / 2.0 * 100)
        if u > worst:
            worst, name = u, PROGRAMS[k][0]
    s = Syn(space=10, drift=10, **{'mx_' + d: 'Osc 3' for d, _, _ in spec.DESTS})
    s.on(48, 67)
    t = time.perf_counter()
    s.run(8.0)
    full = (time.perf_counter() - t) / 8.0 * 100
    check(worst < 5 and full < 5, 'CPU: worst program %.2f %% (%s), everything patched %.2f %% of one PC core' % (worst, name, full))


def t_programs():
    """Every program sounds from pads; renders to build/demos."""
    demos = ROOT / 'build' / 'demos'
    demos.mkdir(exist_ok=True)
    rows, quiet, hot = [], [], []
    for k, (name, _) in enumerate(PROGRAMS):
        s = Syn(program=k)
        s.run(0.05)
        out = []
        # bass line, then a two-note chord, then loud-then-quiet playing
        for note, dur, vel in ((29, .5, 1), (29, .25, 1), (41, .5, .8), (36, .5, .8)):
            s.on(note, vel=vel); out.append(s.run(dur)); s.off(note); out.append(s.run(.06))
        s.on(53, 60, vel=.9); out.append(s.run(2.0)); s.off(53, 60); out.append(s.run(1.0))
        s.on(65, vel=1); out.append(s.run(.5)); s.off(65); s.on(65, vel=.15); out.append(s.run(.8)); s.off(65); out.append(s.run(1.0))
        l = np.concatenate([o[0] for o in out])
        r = np.concatenate([o[1] for o in out])
        L, pk = loud(l), max(np.abs(l).max(), np.abs(r).max())
        dc = abs(np.mean(l))
        rows.append((name, L, pk, dc))
        with wave.open(str(demos / ('%02d_%s.wav' % (k, name.replace(' ', '_')))), 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((np.stack([l, r], 1).ravel() * 32767).astype('<i2').tobytes())
        if L < -30:
            quiet.append(name)
        if pk > 0.95 or dc > 0.02:
            hot.append((name, pk, dc))
    check(not quiet and not hot, '%d programs sound from pads (quiet %s, hot %s); loudest 400 ms %.1f .. %.1f dB' %
          (len(rows), quiet, hot, min(r[1] for r in rows), max(r[1] for r in rows)))
    for r in rows:
        print('     %-18s %6.1f dB peak %.2f' % r[:3])


def t_random():
    rng = np.random.default_rng(7)
    worst = 0
    ids = [k for k in spec.IDS if k != 'mxopen']
    for trial in range(200):
        s = Syn(sr=float(rng.choice([44100, 48000, 96000])))
        kw = {}
        for k in ids:
            p = spec.params[k]
            kw[k] = p['choices'][int(rng.integers(len(p['choices'])))] if p['choices'] else float(rng.choice([p['lo'], p['hi'], rng.uniform(p['lo'], p['hi'])]))
            if p['kind'] == 'int':
                kw[k] = float(round(kw[k]))
        s.set(**kw)
        s.on(int(rng.integers(0, 128)), int(rng.integers(0, 128)))
        l, r = s.run(0.4, block=int(rng.integers(1, 700)))
        x = np.abs(np.concatenate([l, r]))
        worst = max(worst, x.max() if np.isfinite(x).all() else 1e9)
    check(worst <= 0.98, '200 random settings at 44.1 / 48 / 96 kHz: peak %.3f, all finite' % worst)


def t_knobs():
    """Every parameter on a page changes the sound, given the setting it belongs to."""
    around = dict(m4=3, mnoise=2, modu=5, o1sens=6, o1cm='OSC4/EXT', cm2='KB1+MIX', cm3='KB2+MIX', fc1=-3, fc2=-3, mixlo=-3, mixup=2,
                  o1range='HI', fres=5, extlv=3, rate=8, glide=3, space=3, s1=6, s2=4, rel='On')
    special = {'fc2': {}, 'rate': dict(fc2=3), 'sync': dict(fc2=3), 'a2': dict(fc1=3), 'd2': dict(fc1=3), 's2': dict(fc1=3),
               'kfine': {}, 'bend': {}, 'velamp': {}, 'preamp': dict(extlv=6), 'ssize': dict(space=8), 'o1tune': {}, 'o1wave': {},
               'drift': {}, 'mixup': dict(o1cm='ENV 1'), 'vca': dict(a2=7)}
    dead = []
    for pid, p in spec.params.items():
        if pid.startswith(('mx_', 'md_')) or pid == 'mxopen':
            continue
        out = []
        values = p['choices'] if p['choices'] else [p['lo'], p['lo'] + 0.73 * (p['hi'] - p['lo'])]
        if p['kind'] == 'int':
            values = [float(round(v)) for v in values]
        for v in values[:2] if pid not in ('o1cm', 'cm3', 'cm4') else values[:3]:
            s = Syn(**dict(around, **special.get(pid, {}), **{pid: v}))
            if pid == 'bend':
                from lib import lib
                lib.cz_ctl(s.h, 2, 1.0)
            s.on(46, vel=.4); a = s.run(0.6)[0]; s.on(70); b = s.run(1.2)[0]; s.off(46, 70); c = s.run(0.5)[0]
            out.append(np.concatenate([a, b, c]))
        if max(np.sqrt(np.mean((x - out[0]) ** 2)) for x in out[1:]) < 1e-3:
            dead.append(pid)
    check(not dead, 'every knob and switch changes the sound: dead %s' % dead)


ALL = ['knobs', 'tuning', 'colour', 'filter', 'sampler', 'modulator', 'duo', 'envelopes', 'routes', 'matrix', 'alias', 'low', 'clicks', 'cpu', 'programs', 'random']
for name in (sys.argv[1:] or ALL):
    if name == 'build':
        continue
    if 't_' + name not in globals():
        sys.exit('unknown test ' + name)
    print('--', name)
    globals()['t_' + name]()
print('FAILED %d: %s' % (len(FAILS), FAILS) if FAILS else 'ALL CHECKS PASSED')
