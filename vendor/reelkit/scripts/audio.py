"""Audio for reels: original background music synthesised to the reel's timeline (royalty-free),
sound effects from timeline events, narration track, ducking mix, loudness and muxing."""
import json, subprocess
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 44100
def _f(x, kind, fc, o=2): return sosfilt(butter(o, fc, kind, fs=SR, output='sos'), x)
def _ff(*a): subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *a], check=True)
def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)

PROGS = {  # chord progressions (MIDI notes) per mood
    'intro': [[57, 60, 64], [53, 57, 60], [48, 55, 60, 64], [55, 59, 62]],
    'groove': [[57, 60, 64], [53, 57, 60], [48, 55, 60, 64], [55, 59, 62]],
    'dark': [[57, 60, 64], [52, 55, 59], [53, 57, 60], [50, 57, 62]],
    'bright': [[48, 55, 60, 64], [55, 59, 62], [57, 60, 64], [53, 57, 60]],
}

def make_music(tl, path, bpm=84, seed=7):
    """tl: Reel.timeline(). Moods per scene pick chords; drums play from the first non-intro scene."""
    rng = np.random.default_rng(seed)
    starts, total, moods = tl['starts'], tl['total'], tl['moods']
    N = int(SR * total); BEAT = 60 / bpm; BAR = 4 * BEAT
    L = np.zeros(N); Rr = np.zeros(N)
    t_axis = np.arange(N) / SR
    def add(sig, start, gain=1.0, pan=0.0):
        i = int(start * SR)
        if i >= N: return
        sig = sig[:N - i]; l = np.cos((pan + 1) * np.pi / 4) * 1.414; r = np.sin((pan + 1) * np.pi / 4) * 1.414
        L[i:i + len(sig)] += sig * gain * l; Rr[i:i + len(sig)] += sig * gain * r
    def env(n, a, r):
        e = np.ones(n); na, nr = int(a * SR), int(r * SR)
        if na: e[:na] = np.linspace(0, 1, na)
        if nr: e[-nr:] *= np.linspace(1, 0, nr)
        return e
    def mood_at(t):
        m = moods[0]
        for s, mm in zip(starts, moods):
            if t >= s: m = mm
        return m
    groove_from = next((s for s, m in zip(starts, moods) if m != 'intro'), starts[min(1, len(starts) - 1)])
    snare_from = next((s for s, m in list(zip(starts, moods))[1:] if m != 'intro' and s > groove_from), groove_from)
    bars = int(np.ceil(total / BAR)); plan = [PROGS[mood_at(b * BAR)][b % 4] for b in range(bars)]
    # pad
    for b, ch in enumerate(plan):
        for k, m in enumerate(ch):
            n = int((BAR + 0.8) * SR); t = np.arange(n) / SR; s = np.zeros(n)
            for det in (-0.07, 0.0, 0.08): s += 2 * ((mtof(m) * (1 + det / 100 * 12) * t) % 1) - 1
            add(_f(s, 'low', 900) * (0.85 + 0.15 * np.sin(2 * np.pi * 0.25 * t)) * env(n, 0.6, 0.8), b * BAR, 0.045, (k - 1) * 0.4)
    # plucked arpeggio with echo
    arp = np.zeros(N)
    for b, ch in enumerate(plan):
        notes = [m + 12 for m in ch] + [ch[1] + 24]
        for i, p in enumerate([0, 1, 2, 3, 2, 1, 2, 3]):
            j = int((b * BAR + i * BEAT / 2) * SR); n = int(0.9 * SR); t = np.arange(n) / SR; f = mtof(notes[p % len(notes)])
            sig = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)) * np.exp(-t * 5.5) * env(n, 0.004, 0.05)
            sig = sig[:max(0, N - j)]; arp[j:j + len(sig)] += sig
    echo = np.zeros(N); d = int(BEAT * 0.75 * SR); echo[d:] += arp[:-d] * 0.35; echo[2 * d:] += arp[:-2 * d] * 0.15
    L += (arp + _f(echo, 'low', 3000)) * 0.04; Rr += (arp * 0.8 + _f(echo, 'low', 3000) * 1.3) * 0.04
    # bass + drums
    def kick():
        n = int(0.35 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * np.cumsum(45 + 80 * np.exp(-t * 28)) / SR) * np.exp(-t * 9)
    K = kick()
    Hh = _f(rng.standard_normal(int(0.06 * SR)), 'high', 7000) * np.exp(-np.arange(int(0.06 * SR)) / SR * 70)
    nS = int(0.25 * SR); tS = np.arange(nS) / SR
    Sn = (_f(rng.standard_normal(nS), 'band', [1200, 6000]) * 0.7 + np.sin(2 * np.pi * 190 * tS) * 0.5) * np.exp(-tS * 16)
    end_drums = tl['body'] - 0.5
    for b, ch in enumerate(plan):
        root = min(ch) - 12
        while root > 45: root -= 12
        for beat in (0, 2.5):
            t0 = b * BAR + beat * BEAT
            if groove_from <= t0 < end_drums:
                n = int(BEAT * 1.4 * SR); t = np.arange(n) / SR
                add((np.sin(2 * np.pi * mtof(root) * t) + 0.2 * np.sin(4 * np.pi * mtof(root) * t)) * np.exp(-t * 2.2) * env(n, 0.01, 0.1), t0, 0.16)
        for i in range(8):
            t0 = b * BAR + i * BEAT / 2
            if not (groove_from <= t0 < end_drums): continue
            if i in (0, 5): add(K, t0, 0.32)
            if i in (2, 6) and t0 >= snare_from: add(Sn, t0, 0.09, 0.1)
            add(Hh, t0, 0.035 if i % 2 else 0.02, 0.35)
    # riser + boom into the groove
    if groove_from > 1.5:
        rs = max(0.2, groove_from - 4.5); n = int((groove_from - rs) * SR); t = np.arange(n) / SR; x = rng.standard_normal(n); out = np.zeros(n)
        for k in range(0, n, 2048):
            fc = 300 + (t[k] / (groove_from - rs)) ** 2 * 7000; out[k:k + 2048] = _f(x[k:k + 2048], 'band', [max(100, fc * 0.5), min(fc, 18000)], 1)
        add(out * (t / (groove_from - rs)) ** 2, rs, 0.12)
        n = int(2.5 * SR); t = np.arange(n) / SR
        add(np.sin(2 * np.pi * np.cumsum(38 + 60 * np.exp(-t * 6)) / SR) * np.exp(-t * 1.6), groove_from, 0.35)
    fade = np.interp(t_axis, [0, 0.5, total - 2.5, total], [0, 1, 1, 0])
    m = np.tanh(np.stack([L, Rr], 1) * fade[:, None] * 1.6) / 1.6
    m /= np.max(np.abs(m)) / 0.89
    wavfile.write(path, SR, (m * 32767).astype(np.int16)); return path

def make_sfx(tl, path, seed=3):
    rng = np.random.default_rng(seed); N = int(tl['total'] * SR) + SR
    L = np.zeros(N); Rt = np.zeros(N)
    def put(sig, t, g, pan=0.0):
        i = int(max(t, 0) * SR); sig = sig[:N - i]
        L[i:i + len(sig)] += sig * g * np.cos((pan + 1) * np.pi / 4) * 1.414; Rt[i:i + len(sig)] += sig * g * np.sin((pan + 1) * np.pi / 4) * 1.414
    def whoosh(d=0.7):
        n = int(d * SR); t = np.arange(n) / SR; x = rng.standard_normal(n); out = np.zeros(n)
        for k in range(0, n, 1024):
            u = t[k] / d; fc = 400 + 3500 * np.sin(np.pi * min(u / 0.75, 1) * 0.5) ** 2 * (1 if u < 0.75 else (1 - (u - 0.75) / 0.25) * 0.7 + 0.3)
            out[k:k + 1024] = _f(x[k:k + 1024], 'band', [fc * 0.5, fc * 1.6], 1)
        return out * np.where(t < 0.7 * d, (t / (0.7 * d)) ** 2, np.exp(-(t - 0.7 * d) * 14))
    def pop_():
        n = int(0.09 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * (520 + 900 * t / 0.09) * t) * np.exp(-t * 55)
    def click():
        n = int(0.05 * SR); t = np.arange(n) / SR; return (np.sin(2 * np.pi * 1600 * t) * 0.6 + _f(rng.standard_normal(n), 'high', 3000) * 0.4) * np.exp(-t * 120)
    def impact():
        n = int(1.6 * SR); t = np.arange(n) / SR
        return np.sin(2 * np.pi * np.cumsum(40 + 90 * np.exp(-t * 9)) / SR) * np.exp(-t * 3) + _f(rng.standard_normal(n), 'low', 2500) * np.exp(-t * 25) * 0.5
    def thunder():
        n = int(3.2 * SR); t = np.arange(n) / SR
        x = _f(np.cumsum(rng.standard_normal(n)) * 0.02, 'band', [30, 400]); am = _f(np.abs(rng.standard_normal(n)), 'low', 6) * 8
        y = x * am * (1 - np.exp(-t * 6)) * np.exp(-t * 1.1); return y / (np.max(np.abs(y)) + 1e-9)
    def rainn(d):
        n = int(d * SR); t = np.arange(n) / SR
        x = _f(rng.standard_normal(n), 'band', [600, 6000]) * (0.7 + 0.3 * _f(np.abs(rng.standard_normal(n)), 'low', 4) * 4)
        return x * np.minimum(1, np.minimum(t / 0.6, (d - t) / 0.8)).clip(0, 1)
    def chime():
        n = int(2.2 * SR); t = np.arange(n) / SR; s = np.zeros(n)
        for k, (fr, a) in enumerate([(1046.5, 1), (1568, 0.7), (2093, 0.4), (784, 0.5)]):
            tt = np.clip(t - k * 0.09, 0, None); s += a * np.sin(2 * np.pi * fr * tt) * np.exp(-tt * 2.5) * (t >= k * 0.09)
        return s / 2
    for e in tl['events']:
        k = e[0]
        if k == 'whoosh': put(whoosh(), e[1], 0.32)
        elif k == 'pop': put(pop_(), e[1], 0.10, rng.uniform(-0.3, 0.3))
        elif k == 'click': put(click(), e[1], 0.20)
        elif k == 'impact': put(impact(), e[1], 0.42)
        elif k == 'thunder': put(thunder(), e[1], 0.30, -0.2)
        elif k == 'rain' and e[2] > e[1] + 0.5: put(rainn(e[2] - e[1]), e[1], 0.05)
        elif k == 'chime': put(chime(), e[1], 0.22)
    m = np.stack([L, Rt], 1)[:int(tl['total'] * SR)]
    wavfile.write(path, SR, (np.clip(m, -1, 1) * 32767).astype(np.int16)); return path

def voice_track(tl, path):
    """Place each narration clip at its scene start + lead. Clips: any format ffmpeg reads."""
    n = int(tl['total'] * SR); vt = np.zeros(n)
    for i, clip in enumerate(tl['clips'] or []):
        _ff('-i', clip, '-ar', str(SR), '-ac', '1', '/tmp/_clip.wav')
        _, x = wavfile.read('/tmp/_clip.wav'); x = x.astype(float) / 32768
        j = int((tl['starts'][i] + tl['lead']) * SR); k = min(len(x), n - j); vt[j:j + k] += x[:k]
    wavfile.write(path, SR, (np.clip(vt, -1, 1) * 32767).astype(np.int16)); return path

def _read(path, n):
    _, x = wavfile.read(path); x = x.astype(float) / 32768
    if x.ndim == 1: x = np.stack([x, x], 1)
    y = np.zeros((n, 2)); k = min(n, len(x)); y[:k] = x[:k]; return y

def finish(reel, video_mp4, out_mp4, work_dir, music=True, sfx=True):
    """Music + SFX + narration (if attached) -> ducked mix at -14 LUFS -> muxed MP4."""
    from pathlib import Path
    from scipy.ndimage import maximum_filter1d
    w = Path(work_dir); w.mkdir(parents=True, exist_ok=True)
    tl = reel.timeline(); json.dump(tl, open(w / 'timeline.json', 'w'), ensure_ascii=False)
    n = int(tl['total'] * SR)
    mus = np.zeros((n, 2)); fx = np.zeros((n, 2)); v = np.zeros((n, 2))
    if music:
        make_music(tl, str(w / 'music_raw.wav')); _ff('-i', str(w / 'music_raw.wav'), '-af', 'loudnorm=I=-21:TP=-3:LRA=11', '-ar', str(SR), str(w / 'music.wav'))
        mus = _read(str(w / 'music.wav'), n)
    if sfx: make_sfx(tl, str(w / 'sfx.wav')); fx = _read(str(w / 'sfx.wav'), n)
    if tl['clips']:
        voice_track(tl, str(w / 'voice_raw.wav')); _ff('-i', str(w / 'voice_raw.wav'), '-af', 'loudnorm=I=-16:TP=-2:LRA=11', '-ar', str(SR), str(w / 'voice.wav'))
        v = _read(str(w / 'voice.wav'), n)
    hop = 441; vm = v[:, 0]
    env = np.array([np.sqrt(np.mean(vm[i:i + hop] ** 2)) for i in range(0, n, hop)])
    act = maximum_filter1d((env > 0.02).astype(float), 25)
    def duck(db):
        g = np.empty_like(act); d = 10 ** (db / 20); cur = 1.0
        for i, a in enumerate(act):
            tgt = d if a else 1.0; cur += (tgt - cur) * (0.35 if tgt < cur else 0.04); g[i] = cur
        return np.repeat(g, hop)[:n][:, None]
    mixd = mus * duck(-9) + fx * duck(-4) + v
    if not np.any(mixd): mixd[:] = 0
    wavfile.write(str(w / 'mix_pre.wav'), SR, (np.clip(mixd, -1, 1) * 32767).astype(np.int16))
    _ff('-i', str(w / 'mix_pre.wav'), '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', str(SR), str(w / 'mix.wav'))
    _ff('-i', str(video_mp4), '-i', str(w / 'mix.wav'), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
        '-shortest', '-movflags', '+faststart', str(out_mp4))
    return out_mp4
