# GreasyCratez Clangz 0.1.1

![Clangz](docs/screenshots/clangz.png)

A duophonic semi-modular synthesizer for MPC standalones: four oscillators that all push each other, a filter that
morphs from low-pass to band-pass to high-pass, and a patch matrix with menus in place of cables.
Modelled on a 1970s American suitcase synthesizer. Original code and art; not affiliated with or endorsed by anyone.

**Status: 0.1.1, tested on an MPC Key 61 (MPC OS 3.11.0.12).** Not tried on other MPC models. Nobody has compared it
with the original, so nothing here says it sounds like it.

## Install
Copy the folder `GreasyCratez - VST - Clangz` into a `VST2 Plugins` folder on a drive. The MPC needs MPC OS 3.10.1 or later
and Preferences > Enhancements (Beta) > Enable Enhancements and External Plugin Support. It is an instrument: it does
not run on the MPC Sample.

## Playing it
- **Two keys at once:** the lowest held key is KB 1, the highest is KB 2. OSC 2 follows KB 1; with CM 3 on *KB 2*
  OSC 3 follows the top key. One filter and one amp: it is duophonic, not polyphonic.
- **Envelopes** start when the first key goes down. Playing legato does not restart them.
- **The oscillator chain:** OSC 2 drives OSC 3 (CM 3 = CM 2), OSC 3 drives OSC 4 (CM 4 = CM 3). OSC 1 stands apart.
- **Bus knobs** (middle = nothing): left or right chooses what bends pitch where a CM switch says *MIX*.
- **Modulator:** 0 off, half = tremolo (fast OSC 4 = AM), three quarters = ring mod, full = overdriven ring.
- **Preamp / Ext:** there is no audio input on a plugin, so the preamp is an overdrive that listens to the amp.
  *Ext Level* mixes it in.
- **Keys / Octave** 12 to 60: each key is that fraction of an octave, counted from the low F (MIDI 41).
- Mod wheel, velocity, pressure, pitch bend and sustain pedal work. Wheel and pressure only do something when patched.

## Pages
Every page has vertical columns of four knobs; each column is one Q-Link column.
- **PLAY:** mixer, filter, output and the main switches. The printed diagram shows the signal path: solid lines carry
  sound, dashed lines only control. It does not move.
- **The jacks along the top** (every page) are the panel's 18 patch inputs, drawn empty; PATCH 3 shows which are patched.
- **OSC, PITCH, SHAPE, MIX:** everything else on the synth.
- **PATCH 1 / 2 / 3** (press the same key again): the patch matrix. PATCH 3 lists all 18 inputs; a lamp lights on each patched one.

Osc 1 is blue, 2 orange, 3 yellow, 4 teal on every page. Double tap a knob for the large dial, or for the list on a source.
The panel uses plain names. *PITCH FROM* is CM 1 to CM 4, *KEY 1 / KEY 2* are KB 1 / KB 2, *BUS* is MIX, *DRIVE* is Preamp / Ext,
*RING MOD* is Modulator, *RELEASE* is Sustain Sw. The MPC's own parameter lists still show the old names.

## The matrix
Each of 18 inputs has a source (23 choices) and an amount (-100 to +100 %). *Internal* = as wired. Some inputs
behave as the cables did, so they act only when the panel listens to them:
- **OSC 1 CV** only with CM 1 on *OSC4/EXT* and Sens up.
- **Mod Bus Ext** and **Filter CV Ext** replace OSC 4 on the *O4* side of their bus knob.
- **Mixer Ext** replaces the noise (turn Noise / Ext up). **Filter In** replaces the mixer.
- **Mod Source** replaces OSC 4 as the modulator. **Env 2 Trig** fires ENV 2 above half level.
Loops are allowed: a patched signal is read one sample (at 4x rate) late and every signal is clamped.

## CPU
About 4 % of one PC core at 44.1 kHz (4x oversampled). No MPC CPU figure is claimed.

## Rebuild
`python tools/build_all.py` (after a change to `tools/panel/Clangz/layout.py` run `python tools/make_skin.py --render` first; Blender 5.1). `python tools/level.py` re-levels the
programs, `python tests/test.py` measures the engine.

## Changes

- 0.1.1: factory preset volumes evened out, so this plugin matches the other GreasyCratez instruments. Saved projects keep their volume. Tested on the MPC Key 61 (MPC OS 3.11.0.12).
- 0.1.0: first public release.

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord). Made something with it? We love being tagged:
[X @GreasyCratez](https://x.com/GreasyCratez) · [Instagram @greasy.wtf](https://instagram.com/greasy.wtf) ·
[Reddit u/GreasyCratez](https://www.reddit.com/user/GreasyCratez/),
or post it in #show-and-tell on [Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez) and [mpcplug.com](https://mpcplug.com).
The plugins are free. [Leave a tip](https://ko-fi.com/greazy).
