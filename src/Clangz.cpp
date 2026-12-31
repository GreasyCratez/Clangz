// Clangz - a duophonic semi-modular synthesizer for the MPC, by GreasyCratez.
// Signal flow and patch points: cz_engine.h. Parameters and programs: tools/spec.py, tools/programs.py.
//
// SPDX-License-Identifier: MIT
#include "mpc_plugin.h"
#include "gc_levels.h"
#include "gc_preset_report.h"
#include "cz_engine.h"

#include <memory>

namespace {

class Clangz : public mpc::Plugin {
public:
    Clangz() : mpc::Plugin(makeInfo()), eng_(new cz::Engine())
    {
        for (int i = 0; i < kNumParams; ++i) {
            const ParamDef& d = kParams[i];
            mpc::Param p;
            if (d.kind == 2) {
                std::vector<std::string> names(d.choices, d.choices + d.numChoices);
                p = mpc::choiceParam(d.id, d.name, names, (int)d.def);
            } else if (d.kind == 1) {
                p = mpc::intParam(d.id, d.name, (int)d.lo, (int)d.hi, (int)d.def, d.unit);
            } else {
                p = mpc::floatParam(d.id, d.name, d.lo, d.hi, d.def, d.unit, d.digits);
            }
            if (i == p_mxopen) p.automatable = false;
            addParam(p);
        }
        for (int k = 0; k < kNumPrograms; ++k)
            addProgram(kProgramNames[k], gclev::level(kProgramNames[k], std::vector<float>(kPrograms[k], kPrograms[k] + kNumParams)));
    }

    void prepare(double sampleRate, int) override { pull(); eng_->prepare(sampleRate); }
    void reset() override { pull(); eng_->reset(); }

    void parameterChanged(int index, float) override
    {
        // A pick from a source list closes the list (the host is told on the next audio block).
        if (index >= kMxFirst && index < kMxFirst + kNumDests && getInt(p_mxopen) == index - kMxFirst + 1)
            picked_.store(true, std::memory_order_release);
    }

    void process(mpc::ProcessContext& ctx) override
    {
        pull();
        if (picked_.exchange(false, std::memory_order_acq_rel)) closeList();
        if (ctx.transport.valid && ctx.transport.tempoValid && ctx.transport.bpm > 1) eng_->bpm = ctx.transport.bpm;
        float* left = ctx.outputs[0];
        float* right = ctx.outputs[1];
        int at = 0;
        for (int m = 0; m <= ctx.numMidiEvents; ++m) {
            const int until = m < ctx.numMidiEvents ? mpc::clamp(ctx.midi[m].sampleOffset, at, ctx.numFrames) : ctx.numFrames;
            if (until > at) eng_->process(left + at, right + at, until - at);
            at = until;
            if (m < ctx.numMidiEvents) handle(ctx.midi[m]);
        }
    }

    bool formatValue(int index, float v, std::string& out) override
    {
        char b[32];
        const char* fmt = nullptr;
        float x = v;
        if (index == p_o1tune) { x = cz::Engine::osc1Hz(v, getInt(p_o1range) == 1); fmt = x < 10 ? "%.2f Hz" : "%.0f Hz"; }
        else if (index == p_rate) { x = cz::Engine::shRate(v); fmt = x < 10 ? "%.2f Hz" : "%.1f Hz"; }
        else if (index == p_a1 || index == p_a2) { x = cz::Engine::attackSeconds(v); fmt = x < 1 ? "%.0f ms" : "%.2f s"; if (x < 1) x *= 1000; }
        else if (index == p_d1 || index == p_d2) { x = cz::Engine::decaySeconds(v); fmt = x < 1 ? "%.0f ms" : "%.2f s"; if (x < 1) x *= 1000; }
        else if (index == p_fmode) {
            if (v < 0.05f) { out = "LP"; return true; }
            if (v > 9.95f) { out = "HP"; return true; }
            if (std::fabs(v - 5.f) < 0.05f) { out = "BP"; return true; }
            x = v < 5 ? v * 20.f : (v - 5.f) * 20.f;
            fmt = v < 5 ? "BP %.0f%%" : "HP %.0f%%";
        }
        if (!fmt) return false;
        std::snprintf(b, sizeof(b), fmt, (double)x);
        out = b;
        return true;
    }

private:
    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo i;
        i.name = "Clangz";
        i.vendor = "GreasyCratez";
        i.uniqueId = MPC_FOURCC('C', 'l', 'g', 'z');
        i.version = 1010;
        i.isInstrument = true;
        i.numInputs = 0;
        i.numOutputs = 2;
        return i;
    }
    void pull()
    {
        for (int i = 0; i < kNumParams; ++i) eng_->target[i] = get(i);
    }
    void closeList()
    {
        if (getInt(p_mxopen) != 0) { set(p_mxopen, 0.f); notifyHostParameterChanged(p_mxopen); }
    }
    void handle(const mpc::MidiEvent& e)
    {
        if (e.isNoteOn()) eng_->noteOn(e.note(), e.velocity() / 127.f);
        else if (e.isNoteOff()) eng_->noteOff(e.note());
        else if (e.isPitchBend()) eng_->bend = e.pitchBend() / 8192.f;
        else if (e.status() == 0xD0) eng_->press = e.data[1] / 127.f;
        else if (e.status() == 0xA0) eng_->press = e.data[2] / 127.f;
        else if (e.isController()) {
            if (e.controller() == 1) eng_->wheel = e.controllerValue() / 127.f;
            else if (e.controller() == 64) eng_->sustain(e.controllerValue() >= 64);
            else if (e.isAllNotesOff()) eng_->allOff();
        }
    }

    std::unique_ptr<cz::Engine> eng_;
    std::atomic<bool> picked_{false};
};

} // namespace

GC_PLUGIN_ENTRY(Clangz)
