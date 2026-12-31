// cz_engine.h - Clangz sound engine (no framework dependency, so tests/probe.cpp can drive it).
//
// Signal flow (one duophonic voice, run at 4x the host rate):
//   keys -> KB1 (lowest held) and KB2 (highest held) -> glide -> CM switches -> OSC 2 -> OSC 3 -> OSC 4
//   OSC 1 stands apart. Pitch bus = (Env1 | Osc1) + (Osc4 | Sampler), added where a CM switch says MIX.
//   OSC 2 + 3 + 4 + noise -> 12 dB state variable filter (LP..BP..HP)
//     cutoff = tune + (Osc1 | Env2) + (Osc4 | Sampler) + keyboard tracking (KB1 | KB2)
//   -> Modulator (tremolo .. ring mod .. overdrive, moved by OSC 4) -> amp (Env1 | Env2)
//   -> + preamp (Ext Level) -> down to host rate -> DC block -> space -> volume.
// The patch matrix gives every input a source menu. Every patched signal is read one 4x sample late, so any
// feedback loop is legal, and every signal is clamped, so no loop can run away.
//
// SPDX-License-Identifier: MIT
#pragma once
#include "cz_params.h"
#include <cmath>
#include <cstdint>
#include <cstring>
#include <algorithm>

namespace cz {

inline float lim(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }
// 2^x, 5th order on the fraction: under 0.001 cent of error, no libm in the loop.
inline float exp2f_fast(float x)
{
    x = lim(x, -30.f, 30.f);
    int i = (int)(x + 64.f) - 64;           // floor without a libm call
    float f = x - (float)i;
    float p = 1.f + f * (0.69314718f + f * (0.24022651f + f * (0.05550411f + f * (0.00961813f + f * (0.00133336f + f * 0.00015403f)))));
    union { uint32_t u; float f; } s;
    s.u = (uint32_t)(i + 127) << 23;
    return p * s.f;
}
inline float softclip(float v)
{
    v = lim(v, -3.f, 3.f);
    return v * (27.f + v * v) / (27.f + 9.f * v * v);
}
// Polynomial step correction for a jump at phase 0 (t = phase, d = phase step).
inline float blep(float t, float d)
{
    if (t < d) { float a = t / d; return a + a - a * a - 1.f; }
    if (t > 1.f - d) { float a = (t - 1.f) / d; return a * a + a + a + 1.f; }
    return 0.f;
}
inline float frac(float x) { return x - (float)(int)x; }
// All shapes have their fundamental in the same phase (+sin), so stacked oscillators add, not cancel.
inline float sawW(float p, float d) { return -(2.f * p - 1.f - blep(p, d)); }
inline float pulseW(float p, float d, float w)
{
    float y = p < w ? 1.f : -1.f;
    y += blep(p, d);
    y -= blep(frac(p + 1.f - w), d);
    return y;
}
inline float triW(float p) { float q = frac(p + 0.25f); return 1.f - 4.f * std::fabs(q - 0.5f); }

// OSC 2 and 3: continuous triangle (0) -> square (1/3) -> saw (2/3) -> double saw (1).
inline float colourSaw(float c, float p, float d)
{
    float s = c * 3.f;
    if (s <= 1.f) { float a = triW(p); return a + s * (pulseW(p, d, 0.5f) * 0.8f - a); }
    if (s <= 2.f) { float a = pulseW(p, d, 0.5f) * 0.8f; return a + (s - 1.f) * (sawW(p, d) - a); }
    float a = sawW(p, d);
    return a + (s - 2.f) * (sawW(frac(p * 2.f), d * 2.f) - a);
}
// OSC 4: square (0) -> blend -> triangle (1). No saw.
inline float colourTri(float c, float p, float d)
{
    float a = pulseW(p, d, 0.5f) * 0.8f;
    return a + c * (triW(p) - a);
}
inline float colourOne(int w, float p, float d)
{
    switch (w) {
    case 0: return pulseW(p, d, 0.2f) * 0.8f;
    case 1: return pulseW(p, d, 0.5f) * 0.8f;
    case 2: return triW(p);
    case 3: return sawW(p, d);
    default: return -sawW(p, d);
    }
}

struct Env {
    float level = 0;
    int stage = 0;          // 0 idle, 1 attack, 2 decay/sustain, 3 release
    void on() { stage = 1; }
    // aStep: linear-to-1.25 one-pole coefficient; d: decay coefficient. A short tap still finishes its attack.
    float run(bool gate, float aStep, float d, float sus, bool releaseOn, float cut)
    {
        if (stage == 1) {
            level += aStep * (1.3f - level);
            if (level >= 1.f) { level = 1.f; stage = 2; }
        } else if (stage == 2) {
            if (!gate) stage = 3;
            else level += d * (sus - level);
        } else if (stage == 3) {
            if (gate) stage = 1;
            level -= (releaseOn ? d : cut) * level;
            if (level < 1e-5f) { level = 0; if (stage == 3) stage = 0; }
        }
        return level;
    }
};

// Linear-phase half-band decimator by 2 (windowed sinc, built in prepare).
template <int N> struct Half {       // N = number of nonzero side taps (one side)
    float k[N], buf[8 * N] = {};
    int pos = 0;
    void init()
    {
        const int half = 2 * N - 1;
        float sum = 0;
        for (int i = 0; i < N; ++i) {
            const int n = 2 * i + 1;
            const double x = 3.14159265358979 * n;
            const double w = 0.42 + 0.5 * std::cos(3.14159265358979 * n / (half + 1)) + 0.08 * std::cos(2 * 3.14159265358979 * n / (half + 1));
            k[i] = (float)(std::sin(x * 0.5) / x * w);
            sum += k[i];
        }
        for (int i = 0; i < N; ++i) k[i] *= 0.25f / sum;
        clear();
    }
    void clear() { std::memset(buf, 0, sizeof(buf)); pos = 0; }
    float run(float a, float b)
    {
        const int size = 4 * N;      // the history is mirrored so reads need no wrapping
        buf[pos] = buf[pos + size] = a;
        pos = (pos + 1) % size;
        buf[pos] = buf[pos + size] = b;
        pos = (pos + 1) % size;
        const float* h = buf + pos;  // oldest .. newest
        const int c = size / 2;
        float y = 0.5f * h[c];
        for (int i = 0; i < N; ++i) y += k[i] * (h[c - 1 - 2 * i] + h[c + 1 + 2 * i]);
        return y;
    }
};

// Small four-line feedback delay room. Off (and cleared) when Space is 0.
struct Room {
    static const int kSize = 8192;
    float line[4][kSize] = {};
    float lp[4] = {};
    int w = 0, len[4] = {1301, 1913, 2467, 3089};
    bool dirty = false;
    void clear() { std::memset(line, 0, sizeof(line)); std::memset(lp, 0, sizeof(lp)); dirty = false; }
    void run(float x, float fb, float& l, float& r)
    {
        float o[4];
        for (int i = 0; i < 4; ++i) { o[i] = line[i][(w - len[i]) & (kSize - 1)]; lp[i] += 0.45f * (o[i] - lp[i]); o[i] = lp[i]; }
        const float s = 0.5f * (o[0] + o[1] + o[2] + o[3]);
        for (int i = 0; i < 4; ++i) line[i][w] = x + fb * (o[i] - s) + 1e-18f;
        w = (w + 1) & (kSize - 1);
        l = 0.5f * (o[0] - o[1] + o[2]);
        r = 0.5f * (o[1] - o[2] + o[3]);
        dirty = true;
    }
};

struct Engine {
    float host = 44100.f, os = 176400.f;
    int over = 4;
    float target[kNumParams];       // plain values from the host
    float now[kNumParams];          // smoothed (continuous) or applied (choices)

    // keys
    bool held[128] = {}, pedalHeld[128] = {};
    bool pedal = false;
    int lowNote = 41, highNote = 41, numHeld = 0;
    float vel = 0, wheel = 0, press = 0, bend = 0;
    bool gateWas = false, played = false;
    // pitch state (octaves above low F, 87.3 Hz)
    float kb1 = 2.f, kb2 = 2.f;

    float ph[4] = {};
    float o1 = 0, o2 = 0, o3 = 0, o4 = 0;
    Env env1, env2;
    float ic1 = 0, ic2 = 0;
    float shHold = 0, shOut = 0, shPhase = 0, shPulse = 0;
    bool trigWas = false, envTrigWas = false, env2Was = false;
    float src[kNumSources] = {};
    Half<4> h1, h2;                  // 4x -> 2x
    Half<16> last;                   // 2x -> 1x
    float dcX = 0, dcY = 0, dcR = 0.999f;
    float driftVal[4] = {}, driftTo[4] = {};
    int driftCount = 0;
    Room room;
    uint32_t rng = 0x1234567u;
    float dip = 1.f;
    bool swapping = false;
    float spaceNow = 0;
    // picks made once per control block
    float incScale = 1.f;
    int ctl = 0;
    double bpm = 120;

    float noise()
    {
        rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5;
        return (float)(int32_t)rng * (1.f / 2147483648.f);
    }

    static bool discrete(int i) { return kParams[i].kind == 2; }

    Engine()
    {
        for (int i = 0; i < kNumParams; ++i) target[i] = now[i] = kParams[i].def;
    }

    void prepare(double sr)
    {
        host = (float)sr;
        over = sr > 60000 ? 2 : 4;
        os = host * (float)over;
        h1.init(); h2.init(); last.init();
        dcR = 1.f - 6.2831853f * 8.f / host;
        const float scale = host / 44100.f;
        const int base[4] = {1301, 1913, 2467, 3089};
        for (int i = 0; i < 4; ++i) room.len[i] = std::min(Room::kSize - 1, (int)(base[i] * scale));
        reset();
    }

    void reset()
    {
        std::memset(held, 0, sizeof(held)); std::memset(pedalHeld, 0, sizeof(pedalHeld));
        pedal = false; numHeld = 0; gateWas = false; vel = wheel = press = bend = 0; played = false;
        env1 = Env(); env2 = Env();
        ic1 = ic2 = 0; shHold = shOut = shPhase = shPulse = 0; o1 = o2 = o3 = o4 = 0;
        kb1 = kb2 = 2.f;
        std::memset(src, 0, sizeof(src));
        h1.clear(); h2.clear(); last.clear(); dcX = dcY = 0;
        room.clear();
        for (int i = 0; i < kNumParams; ++i) now[i] = seen[i] = target[i];
        newProgram = false;
        dip = 1.f; swapping = false; ctl = 0; mute = 0; spaceNow = now[p_space];
        for (int i = 0; i < 4; ++i) ph[i] = 0;
    }

    // ---- notes -------------------------------------------------------------------------------------------------
    void scan()
    {
        numHeld = 0;
        int lo = -1, hi = -1;
        for (int n = 0; n < 128; ++n)
            if (held[n] || pedalHeld[n]) { if (lo < 0) lo = n; hi = n; ++numHeld; }
        if (lo >= 0) { lowNote = lo; highNote = hi; }        // released keys leave the last voltages behind
    }
    void noteOn(int n, float v)
    {
        const bool silent = env1.level <= 0 && env2.level <= 0;
        const bool first = numHeld == 0;
        held[n & 127] = true; pedalHeld[n & 127] = false;
        scan();
        if (first) {
            vel = v;
            // From silence the three keyboard oscillators start together, so unisons and octaves add.
            if (silent) { ph[1] = ph[2] = ph[3] = 0; ic1 = ic2 = 0; }
            // the very first key has no earlier voltage to glide from
            if (!played || now[p_glide] <= 0) { kb1 = keyOct(lowNote); kb2 = keyOct(highNote); }
            played = true;
        }
    }
    void noteOff(int n)
    {
        n &= 127;
        if (held[n] && pedal) pedalHeld[n] = true;
        held[n] = false;
        scan();
    }
    void sustain(bool down)
    {
        pedal = down;
        if (!down) { std::memset(pedalHeld, 0, sizeof(pedalHeld)); scan(); }
    }
    void allOff() { std::memset(held, 0, sizeof(held)); std::memset(pedalHeld, 0, sizeof(pedalHeld)); numHeld = 0; }

    // Keys per octave: MIDI note 41 (low F) is 0 octaves; every key is 1/keys of an octave.
    float keysPerOctave() const { return now[p_kpo] * (1.f + 0.02f * now[p_kfine]); }
    float keyOct(int n) const { return (float)(n - 41) / keysPerOctave(); }

    // ---- knob laws ---------------------------------------------------------------------------------------------
    static float attackSeconds(float k) { return 0.002f * std::pow(1500.f, k * 0.1f); }        // 2 ms .. 3 s
    static float decaySeconds(float k) { return 0.005f * std::pow(1600.f, k * 0.1f); }         // 5 ms .. 8 s
    static float shRate(float k) { return 0.2f * std::pow(200.f, k * 0.1f); }                   // 0.2 .. 40 Hz
    static float osc1Hz(float k, bool hi) { return (hi ? 5.f : 0.05f) * std::pow(400.f, k * 0.1f); }
    static float glideSecPerOct(float k) { return k * k * 0.01f; }
    static float resQ(float k) { return 0.7f * std::pow(57.f, k * 0.1f); }
    static float syncBeats(int i) { static const float b[9] = {0, 4, 2, 1, 2.f / 3, 0.5f, 1.f / 3, 0.25f, 0.125f}; return b[i]; }

    // ---- control rate ------------------------------------------------------------------------------------------
    struct Ctl {
        float f1, base2, base3, base4, o4lo;
        float aA1, aD1, aA2, aD2, cut, sus1, sus2, relCut;
        float m2, m3, m4, mn, q_k, resGain, fdial, fm, modu, extlv, preg, velg;
        float shInc, glideStep, md[kNumDests];
        int mx[kNumDests];
    } c;

    void control(int n)
    {
        // A changed switch or menu (also a new program) fades out, then everything is swapped at once: no clicks.
        // Five or more settings moving in one instant is a new program, not a hand.
        int moved = 0;
        for (int i = 0; i < kNumParams; ++i)
            if (seen[i] != target[i]) { seen[i] = target[i]; ++moved; }
        if (moved >= 5) newProgram = true;
        bool changed = newProgram;
        for (int i = 0; i < kNumParams && !changed; ++i)
            if (discrete(i) && now[i] != target[i]) changed = true;
        bool hold = false;
        if (changed) {
            const bool silent = env1.level <= 0 && env2.level <= 0 && dip >= 1.f;
            if (dip <= 0.f || silent) {
                for (int i = 0; i < kNumParams; ++i) if (discrete(i)) now[i] = target[i];
                if (!silent) { for (int i = 0; i < kNumParams; ++i) now[i] = target[i]; snapGain = true; mute = 96; }
                swapping = false;
                newProgram = false;
            } else { swapping = true; hold = true; }
        } else swapping = false;
        const float a = 1.f - std::exp(-(float)n / (0.006f * host));
        for (int i = 0; i < kNumParams && !hold; ++i) {
            if (discrete(i)) continue;
            if (kParams[i].kind == 1) { now[i] = target[i]; continue; }
            now[i] += a * (target[i] - now[i]);
            if (std::fabs(target[i] - now[i]) < 1e-4f) now[i] = target[i];
        }
        const float* p = now;
        // drift: each oscillator wanders a few cents
        driftCount -= n;
        if (driftCount <= 0) { driftCount = (int)(host * 0.4f); for (int i = 0; i < 4; ++i) driftTo[i] = noise(); }
        for (int i = 0; i < 4; ++i) driftVal[i] += (float)n / host * 1.5f * (driftTo[i] - driftVal[i]);
        const float cents = p[p_drift] * 0.8f;
        const float tuneOct = p[p_tune] / 1200.f + bend * p[p_bend] / 12.f;
        float dr[4];
        for (int i = 0; i < 4; ++i) dr[i] = driftVal[i] * cents / 1200.f + tuneOct;
        const float inv = 1.f / os;
        c.f1 = osc1Hz(p[p_o1tune], p[p_o1range] > 0.5f) * exp2f_fast(dr[0]) * inv;
        c.base2 = 87.3071f * exp2f_fast((p[p_o2oct] - 1.f) + p[p_o2tune] / 12.f + dr[1]) * inv;
        c.base3 = 87.3071f * exp2f_fast((p[p_o3oct] - 1.f) + p[p_o3tune] / 12.f + dr[2]) * inv;
        const bool lo = (int)p[p_o4oct] == 0;
        const bool manual = (int)p[p_cm4] != 0;          // Manual and MIX ignore the keyboard chain
        if (lo) c.base4 = 2.f * exp2f_fast(p[p_o4tune] / 12.f * 4.32f + (manual ? 0.f : -2.f) + dr[3]) * inv;
        else c.base4 = (manual ? 261.6256f : 87.3071f) * exp2f_fast(((int)p[p_o4oct] - 2) + p[p_o4tune] / 12.f + dr[3]) * inv;

        c.aA1 = 1.f - std::exp(-1.466f / (attackSeconds(p[p_a1]) * os));
        c.aA2 = 1.f - std::exp(-1.466f / (attackSeconds(p[p_a2]) * os));
        c.aD1 = 1.f - std::exp(-4.6f / (decaySeconds(p[p_d1]) * os));
        c.aD2 = 1.f - std::exp(-4.6f / (decaySeconds(p[p_d2]) * os));
        c.relCut = 1.f - std::exp(-4.6f / (0.006f * os));
        c.sus1 = p[p_s1] * 0.1f; c.sus2 = p[p_s2] * 0.1f;
        c.m2 = p[p_m2] * 0.1f; c.m2 *= c.m2; c.m3 = p[p_m3] * 0.1f; c.m3 *= c.m3;
        c.m4 = p[p_m4] * 0.1f; c.m4 *= c.m4; c.mn = p[p_mnoise] * 0.1f; c.mn *= c.mn * 1.6f;
        const float res = p[p_fres] * 0.1f;
        c.q_k = 1.f / resQ(p[p_fres]);
        c.resGain = 1.f / (1.f + 3.f * res * res);
        c.fdial = 9.143f + (p[p_fcut] * 0.1f - 0.5f) * 9.644f;          // log2(565.7 Hz) at the middle
        c.fm = p[p_fmode] * 0.1f;
        c.modu = p[p_modu] * 0.1f;
        c.extlv = p[p_extlv] * 0.1f;
        c.preg = p[p_preamp] * 0.1f;
        c.velg = 1.f - p[p_velamp] * 0.1f * (1.f - vel);
        float hz = shRate(p[p_rate]);
        const int sync = (int)p[p_sync];
        if (sync > 0) hz = (float)(bpm / 60.0) / syncBeats(sync);
        c.shInc = lim(hz, 0.01f, 200.f) * inv;
        for (int d = 0; d < kNumDests; ++d) {
            c.mx[d] = (int)p[kMxFirst + d];
            c.md[d] = p[kMdFirst + d] * 0.01f;
        }
    }

    enum Dest { D_O1, D_O2, D_O3, D_O4, D_SEQ, D_BUS, D_MIX, D_FIN, D_FCV, D_SHT, D_ENVT, D_ENV2T, D_MODIN, D_MODSRC, D_VCACV, D_OUTX, D_PRE, D_GLIDE };
    enum Src { S_INT, S_GATE, S_KBCV, S_PLUS, S_MINUS, S_BUS, S_O1, S_O2, S_O3, S_O4, S_NOISE, S_MIX, S_FCV, S_FOUT, S_SHCLK, S_SH, S_ENV1, S_ENV2, S_VCA, S_PRE, S_VEL, S_WHEEL, S_PRESS };

    inline bool patched(int d) const { return c.mx[d] != S_INT; }
    inline float jack(int d) const { return patched(d) ? src[c.mx[d]] * c.md[d] : 0.f; }

    float tick()
    {
        const bool key = numHeld > 0;
        // glide: constant rate (seconds per octave)
        float g = now[p_glide];
        const bool glideOn = patched(D_GLIDE) ? jack(D_GLIDE) > 0.5f : now[p_glidesw] > 0.5f;
        const float t1 = keyOct(lowNote), t2 = keyOct(highNote);
        if (g > 0.01f && glideOn) {
            const float step = 1.f / (glideSecPerOct(g) * os + 1.f);
            kb1 += lim(t1 - kb1, -step, step);
            // With OSC 3 on the high key (KB 2) the glide acts on the low key only.
            if ((int)now[p_cm3] == 0) kb2 = kb1 + (t2 - t1);
            else kb2 = t2;
        } else { kb1 = t1; kb2 = t2; }

        // envelopes
        bool gate1 = key;
        if (patched(D_ENVT)) gate1 = jack(D_ENVT) > (envTrigWas ? 0.05f : 0.1f);
        envTrigWas = gate1;
        bool gate2 = gate1;
        if (patched(D_ENV2T)) gate2 = jack(D_ENV2T) > (env2Was ? 0.45f : 0.5f);
        if (gate1 && !gateWas) env1.on();
        if (gate2 && !env2Was) env2.on();
        gateWas = gate1; env2Was = gate2;
        const bool relOn = now[p_rel] > 0.5f;
        const float e1 = env1.run(gate1, c.aA1, c.aD1, c.sus1, relOn, c.relCut);
        const float e2 = env2.run(gate2, c.aA2, c.aD2, c.sus2, relOn, c.relCut);

        // sampler clock
        shPhase += c.shInc;
        bool take = false;
        if (shPhase >= 1.f) { shPhase -= 1.f; take = true; }
        const float clk = shPhase < 0.5f ? 1.f : 0.f;
        if (patched(D_SHT)) {
            const bool hi = jack(D_SHT) > (trigWas ? 0.0f : 0.1f);
            take = hi && !trigWas;
            trigWas = hi;
        }
        if (take) shHold = o1;
        shOut += 0.02f * (shHold - shOut);          // about 0.3 ms of slew

        // pitch bus
        const float mu = now[p_mixup] * 0.2f, ml = now[p_mixlo] * 0.2f;
        const float upper = mu < 0 ? -mu * o1 : mu * e1;
        const float lowerIn = patched(D_BUS) ? jack(D_BUS) : o4;
        const float lower = ml < 0 ? -ml * lowerIn : ml * shOut;
        const float bus = lim((upper + lower) * 2.f, -4.f, 4.f);          // full = 2 octaves

        // the CM chain
        const int cm2 = (int)now[p_cm2], cm3 = (int)now[p_cm3], cm4 = (int)now[p_cm4], cm1 = (int)now[p_o1cm];
        const float cv2 = kb1 + (cm2 == 1 ? bus : 0.f);
        const float cv3 = cm3 == 0 ? cv2 : kb2 + (cm3 == 2 ? bus : 0.f);
        const float cv4 = cm4 == 0 ? cv3 : (cm4 == 2 ? bus : 0.f);
        float cv1;
        if (cm1 == 0) cv1 = cv2 - 1.5f;
        else cv1 = now[p_o1sens] * 0.2f * (cm1 == 1 ? e1 : (patched(D_O1) ? jack(D_O1) : o4));
        const float seq = jack(D_SEQ) * 2.f;

        const float nyq = 0.2f;
        const float d1 = lim(c.f1 * exp2f_fast(cv1), 1e-7f, nyq);
        const float d2 = lim(c.base2 * exp2f_fast(cv2 + jack(D_O2) * 2.f), 1e-7f, nyq);
        const float d3 = lim(c.base3 * exp2f_fast(cv3 + jack(D_O3) * 2.f + seq), 1e-7f, nyq);
        const float d4 = lim(c.base4 * exp2f_fast(cv4 + jack(D_O4) * 2.f + seq), 1e-7f, nyq);
        const float n1 = colourOne((int)now[p_o1wave], ph[0], d1);
        const float n2 = colourSaw(now[p_o2col] * 0.1f, ph[1], d2);
        const float n3 = colourSaw(now[p_o3col] * 0.1f, ph[2], d3);
        const float n4 = colourTri(now[p_o4col] * 0.1f, ph[3], d4);
        ph[0] = frac(ph[0] + d1); ph[1] = frac(ph[1] + d2); ph[2] = frac(ph[2] + d3); ph[3] = frac(ph[3] + d4);

        // filter input mixer
        const float nz = noise();
        const float extIn = patched(D_MIX) ? jack(D_MIX) : nz;
        float mix = (c.m2 * n2 + c.m3 * n3 + c.m4 * n4 + c.mn * extIn) * 0.55f;
        const float x = patched(D_FIN) ? lim(jack(D_FIN), -2.f, 2.f) : softclip(mix);

        // filter control mixer
        const float f1 = now[p_fc1] * 0.2f, f2 = now[p_fc2] * 0.2f, fk = now[p_fkb] * 0.2f;
        const float c2in = patched(D_FCV) ? jack(D_FCV) : o4;
        float cut = c.fdial + (f1 < 0 ? -f1 * 3.f * o1 : f1 * 6.f * e2) + (f2 < 0 ? -f2 * 3.f * c2in : f2 * 3.f * shOut);
        cut += (fk < 0 ? -fk * (kb1 - 2.696f) : fk * (kb2 - 2.696f));
        cut = lim(cut, 4.32f, 14.f);                                    // 20 Hz .. 16 kHz
        const float w = 3.14159265f * exp2f_fast(cut) / os;
        const float w2 = w * w;
        const float gg = w * (1.f + w2 * (0.3333333f + w2 * 0.1333333f));
        const float a1 = 1.f / (1.f + gg * (gg + c.q_k));
        const float a2 = gg * a1, a3 = gg * a2;
        const float in = x * c.resGain;
        const float v3 = in - ic2;
        const float v1 = a1 * ic1 + a2 * v3;
        const float v2 = ic2 + a2 * ic1 + a3 * v3;
        ic1 = 2.f * v1 - ic1;
        ic2 = 2.f * v2 - ic2;
        // drives into saturation instead of running away
        ic1 = 4.f * softclip(ic1 * 0.25f);
        ic2 = lim(ic2, -4.f, 4.f);
        const float lp = v2, bp = v1, hp = in - c.q_k * v1 - v2;
        float fo = c.fm <= 0.5f ? lp + (bp - lp) * (c.fm * 2.f) : bp + (hp - bp) * (c.fm * 2.f - 1.f);
        fo = 1.6f * softclip(fo * 0.625f);

        // modulator: off -> tremolo -> ring -> ring into overdrive
        float car = patched(D_MODSRC) ? lim(jack(D_MODSRC), -1.f, 1.f) : lim(o4 * 1.15f, -1.f, 1.f);
        float mo = patched(D_MODIN) ? lim(jack(D_MODIN), -2.f, 2.f) : fo;
        const float mk = c.modu;
        if (mk > 0) {
            const float depth = lim(mk * 2.f, 0.f, 1.f);
            const float ring = lim((mk - 0.5f) * 4.f, 0.f, 1.f);
            const float am = 1.f - depth + depth * (0.5f + 0.5f * car);
            mo *= am + ring * (car - am);
            if (mk > 0.75f) {
                const float dr = (mk - 0.75f) * 4.f;
                mo = mo * (1.f - dr) + dr * 1.2f * softclip(mo * (1.f + dr * 6.f));
            }
        }

        // amp shaper
        const float amp = patched(D_VCACV) ? lim(jack(D_VCACV), 0.f, 1.f) : (now[p_vca] > 0.5f ? e2 : e1);
        const float out = mo * amp * c.velg;
        const float pin = patched(D_PRE) ? jack(D_PRE) : out;
        const float pre = softclip(pin * (1.f + c.preg * c.preg * 30.f)) / (1.f + c.preg * 0.6f);
        const float ext = patched(D_OUTX) ? jack(D_OUTX) : pre;
        float y = out + ext * c.extlv * c.extlv;

        // what the jacks will carry next sample
        o1 = n1; o2 = n2; o3 = n3; o4 = n4;
        src[S_GATE] = gate1 ? 1.f : 0.f;
        src[S_KBCV] = lim((kb1 - 2.f) * 0.5f, -1.f, 1.f);
        src[S_PLUS] = 1.f; src[S_MINUS] = -1.f;
        src[S_BUS] = bus * 0.5f;
        src[S_O1] = n1; src[S_O2] = n2; src[S_O3] = n3; src[S_O4] = n4;
        src[S_NOISE] = nz;
        src[S_MIX] = lim(mix, -1.5f, 1.5f);
        src[S_FCV] = (cut - 9.143f) * 0.2f;
        src[S_FOUT] = lim(fo, -1.6f, 1.6f);
        src[S_SHCLK] = clk;
        src[S_SH] = shOut;
        src[S_ENV1] = e1; src[S_ENV2] = e2;
        src[S_VCA] = lim(out, -1.6f, 1.6f);
        src[S_PRE] = pre;
        src[S_VEL] = vel; src[S_WHEEL] = wheel; src[S_PRESS] = press;
        return y;
    }

    void process(float* left, float* right, int frames)
    {
        int done = 0;
        while (done < frames) {
            if (ctl <= 0) { control(8); ctl = 8; }
            const int n = std::min(frames - done, ctl);
            const float dipStep = 1.f / (0.004f * host);
            const float vol = now[p_vol] * 0.1f;
            const float gain = vol * vol * 3.6f;
            const float space = now[p_space] * 0.1f;
            const float fb = 0.45f + now[p_ssize] * 0.048f;
            if (snapGain) { gainNow = gain; snapGain = false; }
            if (space <= 0 && spaceNow <= 1e-4f && room.dirty) room.clear();
            for (int i = 0; i < n; ++i) {
                float y;
                if (over == 4) {
                    const float a = tick(), b = tick(), cc = tick(), d = tick();
                    const float u = h1.run(a, b), v = h2.run(cc, d);
                    y = last.run(u, v);
                } else {
                    const float a = tick(), b = tick();
                    y = last.run(a, b);
                }
                dcY = y - dcX + dcR * dcY + 1e-20f; dcX = y;
                y = dcY - 1e-20f;
                if (swapping) dip = std::max(0.f, dip - dipStep);
                else if (mute > 0) --mute;                 // the new sound first passes the decimators
                else dip = std::min(1.f, dip + dipStep);
                gainNow += 0.004f * (gain - gainNow);
                spaceNow += 0.002f * (space - spaceNow);
                y *= dip;
                float l = y, r = y;
                if (spaceNow > 1e-4f) {
                    float rl, rr;
                    room.run(y * 0.5f, fb, rl, rr);
                    l = y * (1.f - 0.3f * spaceNow) + rl * spaceNow * 1.4f;
                    r = y * (1.f - 0.3f * spaceNow) + rr * spaceNow * 1.4f;
                }
                l *= gainNow; r *= gainNow;
                // clean up to -6 dB, then a soft ceiling under full scale
                left[done + i] = ceilingSoft(l);
                right[done + i] = ceilingSoft(r);
            }
            done += n; ctl -= n;
        }
    }
    static float ceilingSoft(float v)
    {
        const float a = std::fabs(v);
        if (a <= 0.5f) return v;
        const float over = (a - 0.5f) / 0.47f;
        const float y = 0.5f + 0.47f * over / (1.f + over);
        return v < 0 ? -y : y;
    }
    float gainNow = 1.7f;
    bool snapGain = false, newProgram = false;
    float seen[kNumParams] = {};
    int mute = 0;
};

} // namespace cz
