"""Рисует все звуки игры кодом (numpy -> wav). Запуск: python3 tools/audio/make_sfx.py"""
import os
import wave
import numpy as np

SR = 22050
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "audio")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


def t(d):
    return np.arange(int(SR * d)) / SR


def env(n, a=0.005, r=0.1, curve=2.0):
    e = np.ones(n)
    na = max(1, int(a * SR))
    e[:na] = np.linspace(0, 1, na)
    nr = max(1, min(n, int(r * SR)))
    e[-nr:] *= np.linspace(1, 0, nr) ** curve
    return e


def decay(n, tau):
    return np.exp(-np.arange(n) / (tau * SR))


def noise(n):
    return rng.uniform(-1, 1, n)


def lp(x, k):
    """простой фильтр низких частот: скользящее среднее"""
    k = max(1, int(k))
    c = np.cumsum(np.insert(x, 0, 0.0))
    y = (c[k:] - c[:-k]) / k
    return np.concatenate([np.full(k - 1, y[0]), y])


def hp(x, k):
    return x - lp(x, k)


def sine(f, d, ph=0.0):
    return np.sin(2 * np.pi * f * t(d) + ph)


def sweep(f0, f1, d):
    tt = t(d)
    f = f0 * (f1 / f0) ** (tt / d)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def clip(x, g=1.0):
    return np.tanh(x * g)


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) + 1e-9
    return x / m * peak


def save(name, x, peak=0.9):
    x = norm(x, peak)
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def clang(f, d, partials=(1, 2.76, 5.4, 8.9), tau=0.12):
    n = int(SR * d)
    x = np.zeros(n)
    for i, p in enumerate(partials):
        x += sine(f * p, d, rng.uniform(0, 6)) * decay(n, tau / (1 + i * 0.7)) / (1 + i * 0.6)
    return x


# --- удары ---
for i, f in enumerate([520, 640, 410]):
    n = int(SR * 0.35)
    x = clang(f, 0.35) + 0.8 * noise(n) * decay(n, 0.01)
    save("hit_light%d" % i, x * env(n, 0.001, 0.05))
for i, f in enumerate([180, 140]):
    n = int(SR * 0.5)
    x = clang(f, 0.5, tau=0.2) + 0.9 * lp(noise(n), 6) * decay(n, 0.03) + 0.8 * sine(70, 0.5) * decay(n, 0.12)
    save("hit_heavy%d" % i, clip(x, 1.4) * env(n, 0.001, 0.08))
n = int(SR * 0.6)
save("hit_shield", clang(1250, 0.6, partials=(1, 1.5, 2.4, 3.9), tau=0.25) * env(n, 0.001, 0.2))
n = int(SR * 0.25)
save("swing", hp(lp(noise(n), 24), 140) * np.sin(np.linspace(0, np.pi, n)) ** 2, 0.55)
n = int(SR * 0.18)
save("spark", hp(noise(n), 8) * decay(n, 0.04))
n = int(SR * 0.9)
x = lp(noise(n), 40) * decay(n, 0.25) * 1.3 + sine(55, 0.9) * decay(n, 0.3) + 0.5 * hp(noise(n), 20) * decay(n, 0.05)
save("boom", clip(x, 1.6))
n = int(SR * 2.2)
x = lp(noise(n), 90) * decay(n, 0.7) * 1.4 + sweep(80, 28, 2.2) * decay(n, 0.9) + 0.4 * hp(noise(n), 25) * decay(n, 0.1)
save("boom_big", clip(x, 1.8))
n = int(SR * 0.8)
x = (sweep(220, 90, 0.8) * 0.6 + lp(noise(n), 3) * 0.3) * env(n, 0.01, 0.4)
save("door_open", x + 0.9 * clang(95, 0.8, tau=0.15) * decay(n, 0.1))
x = (sweep(90, 200, 0.8) * 0.6 + lp(noise(n), 3) * 0.3) * env(n, 0.01, 0.2)
x[-int(SR * 0.3):] += clang(110, 0.3, tau=0.1) * 1.2
save("door_close", x)
n = int(SR * 0.22)
save("button", (sine(880, 0.22) * decay(n, 0.05) + 0.4 * sine(1320, 0.22) * decay(n, 0.04)) * env(n, 0.001, 0.05))
n = int(SR * 0.15)
save("snap", (0.9 * hp(noise(n), 10) * decay(n, 0.01) + sine(300, 0.15) * decay(n, 0.02)))
x = np.concatenate([hp(noise(int(SR * 0.05)), 8) * np.hanning(int(SR * 0.05)) for _ in range(6)])
x = np.concatenate([x, clang(1000, 0.5, (1, 2, 3), 0.25)])
save("assemble", x)
n = int(SR * 0.2)
save("pickup", sweep(500, 1000, 0.2) * env(n, 0.002, 0.08))
n = int(SR * 0.18)
save("drop", (sine(120, 0.18) * decay(n, 0.04) + 0.5 * lp(noise(n), 8) * decay(n, 0.02)))
n = int(SR * 0.35)
x = clip(sweep(900, 180, 0.35) * 1.5, 2.0) * env(n, 0.002, 0.2)
save("shot", x)
n = int(SR * 0.45)
x = lp(noise(n), 30) * decay(n, 0.1) + sine(75, 0.45) * decay(n, 0.12) + 0.4 * sine(150, 0.45) * decay(n, 0.1)
save("hurt", clip(x * 1.5, 2))
x = np.concatenate([sine(f, 0.12) * env(int(SR * 0.12), 0.005, 0.05) for f in (523, 659, 784, 1046)])
save("heal", x)
n = int(SR * 0.5)
save("break", clip(hp(noise(n), 6) * decay(n, 0.07) * 1.5 + sine(110, 0.5) * decay(n, 0.1), 1.5))
n = int(SR * 0.5)
z = hp(noise(n), 5) * (np.sign(np.sin(2 * np.pi * 90 * t(0.5))) * 0.6 + 0.4) * env(n, 0.003, 0.15)
save("zap", clip(z * 1.5 + sine(700, 0.5) * 0.3 * decay(n, 0.2), 1.8))
n = int(SR * 0.7)
save("foam", hp(lp(noise(n), 3), 10) * env(n, 0.03, 0.4) * 1.5)
n = int(SR * 0.12)
save("tick", sine(1800, 0.12) * decay(n, 0.02))
n = int(SR * 0.9)
save("magnet", (sweep(120, 700, 0.9) * 0.7 + 0.3 * sweep(60, 350, 0.9)) * env(n, 0.05, 0.3))
n = int(SR * 0.7)
save("slam", clip(sine(48, 0.7) * decay(n, 0.25) * 2.0 + lp(noise(n), 40) * decay(n, 0.1), 1.5))
x = np.concatenate([sine(1100, 0.18) * env(int(SR * 0.18), 0.003, 0.05), np.zeros(int(SR * 0.04))] * 2)
save("alarm", x)
n = int(SR * 1.6)
f = 55 + 12 * np.sin(2 * np.pi * 6 * t(1.6))
x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.6 * np.sign(np.sin(2 * np.pi * np.cumsum(f * 2.01) / SR))
x = lp(x, 4) * env(n, 0.15, 0.6) + 0.4 * lp(noise(n), 30)
save("roar", clip(x, 1.3))
n = int(SR * 0.5)
save("windup", sweep(200, 900, 0.5) * env(n, 0.05, 0.1) * 0.7)
n = int(SR * 0.45)
save("buzz_dive", clip(sweep(300, 1400, 0.45), 2) * env(n, 0.02, 0.1) * 0.6)
n = int(SR * 0.4)
save("rev", clip(sine(160, 0.4) + 0.5 * sine(320, 0.4) + 0.3 * hp(noise(n), 8), 2) * env(n, 0.02, 0.1))
n = int(SR * 0.9)
save("death", clip(sweep(600, 40, 0.9) * decay(n, 0.5) + hp(noise(n), 5) * decay(n, 0.08), 1.8))
n = int(SR * 1.4)
x = sweep(500, 60, 1.4) * decay(n, 0.7)
x[: int(SR * 0.4)] += np.sin(2 * np.pi * 220 * t(0.4)) * 0.3
save("lose", clip(x, 1.5))
x = np.concatenate([sine(f, 0.2) * env(int(SR * 0.2), 0.005, 0.1) for f in (392, 523, 659, 784, 1046)])
save("win", x)

# --- лифт: гул, 4 секунды, зацикленный ---
d = 4.0
n = int(SR * d)
tt = t(d)
x = sine(48, d) * 0.7 + sine(96.5, d) * 0.3 + lp(noise(n), 60) * 1.2
x += 0.25 * np.sin(2 * np.pi * 3 * tt) * lp(noise(n), 12)
x = x * (0.8 + 0.2 * np.sin(2 * np.pi * 0.5 * tt))
k = int(SR * 0.1)
x[:k] = x[:k] * np.linspace(0, 1, k) + x[-k:] * np.linspace(1, 0, k)
save("lift_loop", x[:-k] if False else x, 0.5)


# --- музыка: два зацикленных куска ---
def music(bpm, bars, root, minor, hits, pad_gain, name, bass_pat):
    beat = 60.0 / bpm
    d = beat * 4 * bars
    n = int(SR * d)
    x = np.zeros(n)
    tt = t(d)
    for i in range(bars):
        r = root * 2 ** (minor[i % len(minor)] / 12)
        seg = slice(int(i * 4 * beat * SR), int((i + 1) * 4 * beat * SR))
        m = seg.stop - seg.start
        ts = np.arange(m) / SR
        pad = (np.sin(2 * np.pi * r * ts) + 0.5 * np.sin(2 * np.pi * r * 1.5 * ts) + 0.4 * np.sin(2 * np.pi * r * 2.0 * ts + 0.3))
        pad *= env(m, 0.4, 0.4) * pad_gain
        x[seg] += pad
        for b in range(16):
            if bass_pat[b % len(bass_pat)]:
                s0 = seg.start + int(b * beat / 4 * SR)
                ln = int(0.18 * SR)
                if s0 + ln > n:
                    ln = n - s0
                ts2 = np.arange(ln) / SR
                x[s0:s0 + ln] += np.sin(2 * np.pi * r / 2 * ts2) * decay(ln, 0.08) * 0.8
    for h in hits:
        for i in range(bars * 4):
            pos = int((i * beat + h * beat) * SR)
            ln = int(0.08 * SR)
            if pos + ln < n:
                x[pos:pos + ln] += hp(noise(ln), 6) * decay(ln, 0.015) * 0.35
    for i in range(bars * 4):
        pos = int(i * beat * SR)
        ln = int(0.22 * SR)
        if pos + ln < n:
            x[pos:pos + ln] += np.sin(2 * np.pi * 52 * np.arange(ln) / SR * (1 + 0.5 * decay(ln, 0.04))) * decay(ln, 0.07) * (0.9 if name == "music_fight" else 0.5)
    k = int(SR * 0.05)
    x[:k] *= np.linspace(0, 1, k)
    x[-k:] *= np.linspace(1, 0, k)
    save(name, x, 0.45)


music(70, 6, 55.0, [0, 0, 3, 5, 3, 0], [], 0.25, "music_calm", [1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0])
music(128, 4, 55.0, [0, 0, 1, 0], [0.5, 1.5, 2.5, 3.5], 0.18, "music_fight", [1, 0, 1, 0, 1, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1, 1])
print("готово:", len(os.listdir(OUT)), "файлов")
