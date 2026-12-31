// C interface to the engine, for tests/test.py (ctypes).
#include "../src/cz_engine.h"
#include "mpc_plugin.h"
#define X extern "C" __declspec(dllexport)
X void* cz_new(double sr) { auto* e = new cz::Engine(); e->prepare(sr); return e; }
X void cz_del(void* e) { delete (cz::Engine*)e; }
X int cz_index(const char* id) { for (int i = 0; i < kNumParams; ++i) if (!std::strcmp(kParams[i].id, id)) return i; return -1; }
X void cz_set(void* e, int i, float v) { ((cz::Engine*)e)->target[i] = v; }
X void cz_program(void* e, int k) { auto* g = (cz::Engine*)e; for (int i = 0; i < kNumParams; ++i) g->target[i] = kPrograms[k][i]; }
X void cz_reset(void* e) { ((cz::Engine*)e)->reset(); }
X void cz_on(void* e, int n, float v) { ((cz::Engine*)e)->noteOn(n, v); }
X void cz_off(void* e, int n) { ((cz::Engine*)e)->noteOff(n); }
X void cz_ctl(void* e, int what, float v) { auto* g = (cz::Engine*)e; if (what == 0) g->wheel = v; else if (what == 1) g->press = v; else if (what == 2) g->bend = v; else g->sustain(v > 0.5f); }
X void cz_run(void* e, float* l, float* r, int n) { mpc::ScopedDenormalsOff off; ((cz::Engine*)e)->process(l, r, n); }
X float cz_peek(void* e, int what) { auto* g = (cz::Engine*)e; switch (what) { case 0: return g->kb1; case 1: return g->kb2; case 2: return g->shHold; case 3: return g->env1.level; case 4: return g->env2.level; default: return g->ic1 + g->ic2; } }
