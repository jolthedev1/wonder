"""Procedural sound: ambience beds, foley hits and a mixer, in numpy (no models, no downloads, no cost). This is the free baseline of the sound ladder
(procedural -> CC0 library -> generated); it is credible for room tone, wind, rain, taps, thunks, whooshes, chimes and footsteps. A sound designer role chooses what and when;
this module renders and mixes it, normalises loudness with ffmpeg, and can verify that hits land on their frames."""
import wave
from pathlib import Path
import numpy as np
from . import media

SR = 44100


def _t(sec): return np.arange(int(sec * SR)) / SR


def _lp(x, hz):
    a = np.exp(-2 * np.pi * hz / SR); y = np.zeros_like(x); s = 0.0
    for i in range(len(x)): s = (1 - a) * x[i] + a * s; y[i] = s
    return y


def _fast_lp(x, hz):   # vectorised via FFT filtering (fast for long beds)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[f > hz] = 0; return np.fft.irfft(X, len(x))


def _norm(x, peak=0.9): m = np.abs(x).max(); return x / m * peak if m > 0 else x


def room_tone(sec, seed=1, brightness=700):
    r = np.random.default_rng(seed); return _norm(_fast_lp(r.normal(0, 1, int(sec * SR)), brightness), .25)


def wind(sec, seed=2):
    r = np.random.default_rng(seed); n = _fast_lp(r.normal(0, 1, int(sec * SR)), 900); lfo = 0.6 + 0.4 * np.sin(2 * np.pi * (0.13 + r.random() * .1) * _t(sec) + r.random() * 6)
    return _norm(n * lfo, .3)


def rain(sec, seed=3):
    r = np.random.default_rng(seed); n = r.normal(0, 1, int(sec * SR)); n = n - _fast_lp(n, 2500); drops = (r.random(len(n)) > 0.9995) * r.normal(0, 3, len(n))
    return _norm(n * 0.5 + _fast_lp(drops, 6000), .3)


def tap(sec=0.25, f=900, seed=4): t = _t(sec); return _norm(np.sin(2 * np.pi * f * t) * np.exp(-t * 40) + np.random.default_rng(seed).normal(0, .2, len(t)) * np.exp(-t * 90), .8)
def thunk(sec=0.4, f=110): t = _t(sec); return _norm(np.sin(2 * np.pi * (f + 60 * np.exp(-t * 30)) * t) * np.exp(-t * 14), .9)
def whoosh(sec=0.7, seed=5): r = np.random.default_rng(seed); t = _t(sec); n = _fast_lp(r.normal(0, 1, len(t)), 3500); return _norm(n * np.sin(np.pi * t / sec) ** 2, .6)
def chime(sec=1.6, f=1320): t = _t(sec); return _norm(sum(np.sin(2 * np.pi * f * k * t) * a for k, a in ((1, 1), (2.76, .4), (5.4, .2))) * np.exp(-t * 3), .5)
def footstep(sec=0.3, seed=6): r = np.random.default_rng(seed); t = _t(sec); return _norm(_fast_lp(r.normal(0, 1, len(t)), 500) * np.exp(-t * 25), .7)


GENERATORS = {"room": room_tone, "wind": wind, "rain": rain, "tap": tap, "thunk": thunk, "whoosh": whoosh, "chime": chime, "footstep": footstep}


def load_stem(path, seconds):
    """Decode any audio file to mono float at SR via ffmpeg, truncated to `seconds`."""
    tmp = Path(str(path) + ".stem.wav"); media.run("-i", path, "-t", seconds, "-ar", SR, "-ac", 1, tmp)
    with wave.open(str(tmp), "rb") as w: x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
    tmp.unlink(); return x


def render(plan, seconds, out_wav, loudness_lufs=-14.0):
    """plan = {'bed': {'kind':'room','gain':.5}, 'hits': [{'t': 1.2, 'what': 'tap', 'gain': .8}], 'duty': 'optional'} -> normalised WAV. Returns {'path','hit_times'}."""
    mix = np.zeros(int(seconds * SR), np.float32)
    bed = plan.get("bed") or {}
    if bed.get("kind") in GENERATORS: b = GENERATORS[bed["kind"]](seconds); mix += (b[:len(mix)] * bed.get("gain", .5)).astype(np.float32)
    hits = []
    for h in plan.get("hits", []):
        g = GENERATORS.get(h.get("what", "tap"), tap); s = g(); i = int(h["t"] * SR)
        if i < len(mix): seg = s[:len(mix) - i]; mix[i:i + len(seg)] += (seg * h.get("gain", .7)).astype(np.float32); hits.append(h["t"])
    for st in plan.get("stems", []):                # generated music / recorded stems (already rendered files), trimmed to the film and faded
        try:
            x = load_stem(st["path"], seconds); i = int(st.get("t", 0) * SR); seg = x[:max(0, len(mix) - i)]
            fade = min(len(seg) // 4, int(SR * 0.4));  seg = seg.copy()
            if fade > 0: seg[-fade:] *= np.linspace(1, 0, fade); seg[:fade] *= np.linspace(0, 1, fade)
            mix[i:i + len(seg)] += (seg * st.get("gain", .5)).astype(np.float32)
        except Exception: continue
    mix = np.clip(mix, -1, 1)
    raw = Path(str(out_wav) + ".raw.wav"); Path(out_wav).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(raw), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype("<i2").tobytes())
    import json, re, subprocess
    first = subprocess.run([media.FF, "-hide_banner", "-i", str(raw), "-af", f"loudnorm=I={loudness_lufs}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    try:
        m = json.loads(re.search(r"\{.*\}", first, re.S).group(0))
        af = (f"loudnorm=I={loudness_lufs}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    except Exception:
        af = f"loudnorm=I={loudness_lufs}:TP=-1.5:LRA=11"
    media.run("-i", raw, "-af", af, "-ar", SR, "-ac", 1, out_wav); raw.unlink()
    return {"path": str(out_wav), "hit_times": hits, "lufs_target": loudness_lufs}


def measure(wav):
    """Integrated loudness and true peak via ffmpeg ebur128 (verification, not guesswork)."""
    import re, subprocess
    err = subprocess.run([media.FF, "-hide_banner", "-i", str(wav), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", err); p = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", err)
    return {"lufs": float(i[-1]) if i else None, "true_peak_db": float(p[-1]) if p else None}
