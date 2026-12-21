#!/usr/bin/env python3
"""Synthesizes the LCARS sound effects as WAV files (stdlib only).

Usage: make_sounds.py OUTPUT_DIR
To use your own sounds instead, drop files named like these (any of .oga .ogg .wav .flac)
into OUTPUT_DIR/custom/ — they take priority.
"""
import math, os, random, struct, sys, wave

RATE = 22050
random.seed(1701)


def env(i, n, attack=0.01, release=0.05):
    t, d = i / RATE, n / RATE
    a = min(1.0, t / attack) if attack else 1.0
    r = min(1.0, (d - t) / release) if release else 1.0
    return max(0.0, min(a, r))


def tone(freq, dur, vol=0.5, shape="sine", attack=0.01, release=0.05, freq_end=None, vibrato=0.0):
    n = int(dur * RATE)
    out, ph = [], 0.0
    for i in range(n):
        f = freq if freq_end is None else freq + (freq_end - freq) * i / n
        if vibrato:
            f *= 1 + vibrato * math.sin(2 * math.pi * 6 * i / RATE)
        ph += 2 * math.pi * f / RATE
        if shape == "sine":
            s = math.sin(ph)
        elif shape == "square":
            s = 0.6 if math.sin(ph) >= 0 else -0.6
        elif shape == "saw":
            s = 0.8 * (((ph / (2 * math.pi)) % 1.0) * 2 - 1)
        else:  # soft: sine plus a little 3rd harmonic
            s = 0.8 * math.sin(ph) + 0.2 * math.sin(3 * ph)
        out.append(s * vol * env(i, n, attack, release))
    return out


def noise(dur, vol=0.3, lp_start=0.05, lp_end=0.05, attack=0.2, release=0.5):
    """Filtered white noise with a moving one-pole low-pass (a whoosh)."""
    n = int(dur * RATE)
    out, y = [], 0.0
    for i in range(n):
        k = lp_start + (lp_end - lp_start) * i / n
        y += k * (random.uniform(-1, 1) - y)
        out.append(y * vol * 4 * env(i, n, attack, release))
    return out


def silence(dur):
    return [0.0] * int(dur * RATE)


def mix(*tracks):
    n = max(len(t) for t in tracks)
    return [sum(t[i] for t in tracks if i < len(t)) for i in range(n)]


def cat(*parts):
    out = []
    for p in parts:
        out += p
    return out


def shimmer(dur, base, vol=0.25, rising=True):
    """Many detuned partials with fast tremolo (a transporter-like sparkle)."""
    n = int(dur * RATE)
    parts = [(base * r, random.uniform(0, 6.28), random.uniform(9, 23))
             for r in (1, 1.5, 2, 2.5, 3, 4, 5, 6)]
    out = []
    for i in range(n):
        t = i / RATE
        sweep = (1 + 0.6 * i / n) if rising else (1.6 - 0.6 * i / n)
        s = sum(math.sin(2 * math.pi * f * sweep * t + p) * (0.5 + 0.5 * math.sin(2 * math.pi * tr * t))
                for f, p, tr in parts) / len(parts)
        out.append(s * vol * env(i, n, 0.3, 0.6))
    return mix(out, noise(dur, vol * 0.25, 0.3, 0.6, 0.3, 0.6))


def write(path, samples):
    peak = max(1e-9, max(abs(s) for s in samples))
    g = min(1.0, 0.9 / peak)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(s * g * 32767)) for s in samples))


SOUNDS = {
    # menu feedback (very short)
    "beep-move": lambda: tone(1320, 0.035, 0.25, "soft", 0.003, 0.02),
    "beep-enter": lambda: cat(tone(990, 0.04, 0.3, "soft", 0.003, 0.02), tone(1480, 0.05, 0.3, "soft", 0.003, 0.03)),
    "beep-back": lambda: cat(tone(1480, 0.04, 0.3, "soft", 0.003, 0.02), tone(990, 0.05, 0.3, "soft", 0.003, 0.03)),
    "beep-select": lambda: cat(tone(1175, 0.05, 0.3, "soft", 0.003, 0.02), tone(1568, 0.05, 0.3, "soft", 0.003, 0.02),
                               tone(2093, 0.08, 0.3, "soft", 0.003, 0.05)),
    "beep-error": lambda: tone(220, 0.18, 0.35, "square", 0.005, 0.05),
    # ship states
    "red-alert": lambda: cat(*[cat(tone(520, 0.55, 0.45, "saw", 0.02, 0.08, freq_end=1180), silence(0.12)) for _ in range(3)]),
    "yellow-alert": lambda: cat(tone(880, 0.25, 0.4, "soft", 0.01, 0.1), tone(660, 0.35, 0.4, "soft", 0.01, 0.2),
                                silence(0.1), tone(880, 0.25, 0.4, "soft", 0.01, 0.1), tone(660, 0.35, 0.4, "soft", 0.01, 0.2)),
    "warp": lambda: mix(noise(2.2, 0.35, 0.01, 0.45, 0.6, 0.5),
                        tone(80, 2.2, 0.35, "soft", 0.8, 0.4, freq_end=320),
                        cat(silence(1.4), tone(300, 0.8, 0.25, "sine", 0.05, 0.6, freq_end=1800))),
    "cloak": lambda: mix(shimmer(1.6, 520, 0.3, rising=False), tone(400, 1.6, 0.2, "sine", 0.1, 1.0, freq_end=90)),
    "impulse": lambda: mix(noise(1.2, 0.2, 0.05, 0.3, 0.3, 0.6),
                           tone(320, 1.2, 0.3, "soft", 0.05, 0.6, freq_end=110)),
    "all-stop": lambda: cat(tone(440, 0.2, 0.35, "soft", 0.01, 0.1, freq_end=330),
                            tone(330, 0.45, 0.35, "soft", 0.01, 0.35, freq_end=165)),
    "decloak": lambda: mix(shimmer(1.4, 520, 0.3), tone(90, 1.4, 0.2, "sine", 0.6, 0.3, freq_end=400)),
    "night": lambda: cat(tone(784, 0.4, 0.3, "sine", 0.02, 0.3), tone(659, 0.4, 0.3, "sine", 0.02, 0.3),
                         tone(523, 0.9, 0.3, "sine", 0.02, 0.8)),
    "stand-down": lambda: cat(tone(659, 0.15, 0.35, "soft", 0.01, 0.08), tone(784, 0.15, 0.35, "soft", 0.01, 0.08),
                              tone(1047, 0.35, 0.35, "soft", 0.01, 0.25)),
    # tactical
    "shields-up": lambda: mix(tone(180, 1.0, 0.35, "saw", 0.05, 0.3, freq_end=720), noise(1.0, 0.15, 0.05, 0.3, 0.1, 0.4)),
    "shields-down": lambda: mix(tone(720, 0.9, 0.3, "saw", 0.05, 0.3, freq_end=160), noise(0.9, 0.12, 0.3, 0.05, 0.1, 0.4)),
    "transporter": lambda: shimmer(2.6, 640, 0.35),
    "countdown": lambda: tone(1000, 0.12, 0.4, "square", 0.002, 0.03),
    "destruct": lambda: cat(*[tone(f, 0.25, 0.45, "square", 0.005, 0.05) for f in (440, 440, 330)]),
    "abort": lambda: cat(tone(523, 0.12, 0.35, "soft", 0.01, 0.05), tone(659, 0.12, 0.35, "soft", 0.01, 0.05),
                         tone(784, 0.3, 0.35, "soft", 0.01, 0.2)),
    # operations
    "hail": lambda: cat(tone(1400, 0.18, 0.35, "sine", 0.02, 0.02, freq_end=2200), tone(2200, 0.5, 0.35, "sine", 0.0, 0.05),
                        tone(2200, 0.35, 0.35, "sine", 0.0, 0.25, freq_end=1300)),
    "computer": lambda: cat(tone(1760, 0.06, 0.3, "soft", 0.003, 0.03), silence(0.03), tone(2349, 0.09, 0.3, "soft", 0.003, 0.05)),
    "report": lambda: cat(*[tone(f, 0.07, 0.3, "soft", 0.003, 0.03) for f in (1568, 1319, 1760, 2093)]),
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(os.path.join(out, "custom"), exist_ok=True)
    for name, fn in SOUNDS.items():
        write(os.path.join(out, name + ".wav"), fn())
    print(f"{len(SOUNDS)} sounds written to {out}")
