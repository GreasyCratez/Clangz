// The Volume (parameter 0, in its own units) of every program, measured on the finished plugin so that this
// plugin matches the other GreasyCratez instruments. Applied last: it replaces the Volume the bank gives, so after a
// sound change measure again and write this file again; the bank's own level step no longer decides the Volume.
// Saved projects keep their own Volume. Programs that are not listed keep the bank's. MIT, (c) 2026 GreasyCratez.
#pragma once
#include <cstring>
#include <vector>

namespace gclev
{
struct Level { const char* name; float volume; };
static const Level kLevels[] = {
    {"Init", 4.51f},
    {"Cellar Bass", 6.18f},
    {"Tin Keys", 5.2f},
    {"Round Brass", 6.02f},
    {"Air Raid", 8.12f},
    {"Basement Door", 3.53f},
    {"Rubber Stair", 4.76f},
    {"Sub Kettle", 4.22f},
    {"Iron Pluck", 5.01f},
    {"Drain Pipe", 5.05f},
    {"Reed Lantern", 3.94f},
    {"Fifth Horn", 4.3f},
    {"Sharp Wire", 3.4f},
    {"Hollow Flute", 5.41f},
    {"Jaw Spring", 6.24f},
    {"Toy Clavier", 5.4f},
    {"Plectrum Box", 5.33f},
    {"Glass Chimes", 6.67f},
    {"Ring Temple", 5.45f},
    {"Cracked Bell", 5.87f},
    {"Anvil Choir", 5.13f},
    {"Slow Harbour", 4.19f},
    {"Two Sirens", 3.95f},
    {"Cold Turbine", 6.14f},
    {"Tremolo Tide", 4.78f},
    {"Undertow", 4.22f},
    {"Staircase", 4.25f},
    {"Burble Machine", 4.39f},
    {"Dice Melody", 4.66f},
    {"Surf Break", 7.08f},
    {"Far Thunder", 6.45f},
    {"Tin Snare", 7.33f},
    {"Skin Tom", 8.05f},
    {"Feedback Animal", 3.28f},
    {"Patch Storm", 5.46f},
    {"Seventeen Steps", 3.91f},
};

inline std::vector<float> level(const char* name, std::vector<float> v)
{
    for (const Level& l : kLevels)
        if (!v.empty() && std::strcmp(l.name, name) == 0) { v[0] = l.volume; break; }
    return v;
}
}
