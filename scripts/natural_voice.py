"""Natural voice, copied from the news reel (Santy, 1 Jan 2027: "use natural voices").
One recording per story, so the tone flows. The recording is then cut at the sentence ends and the pauses are set by us:
0.4 s after a sentence, 0.8 s after a question. The pictures follow the voice."""
import re, io, wave, numpy as np
spoken = lambda t: t   # the region reel already writes numbers as words
PACE = 1.05; PAUSE = .42; ASK = .8
sentences = lambda t: [s for s in re.split(r'(?<=[.?!])\s+', t.strip()) if s]
def weight(t): t = spoken(t); return len(re.sub(r'[\s\u0900-\u0903\u093c-\u094d.,?!]', '', t)) + .5 * len(re.findall(r'[\u093e-\u094c]', t)) + 3
def load(b):
    w = wave.open(io.BytesIO(b)); r = w.getframerate(); return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32), r
def cut(x, r, S):
    """Finds the silence that ends each sentence: longest silences closest to where the sentence length says they should be. None = unsure."""
    n = int(r * .01); e = np.array([np.sqrt((x[i:i + n] ** 2).mean()) for i in range(0, len(x) - n, n)]); D = len(e) * .01
    q = e < max(120, np.percentile(e, 90) * .04); C = []; s = None
    for i, v in enumerate(q):
        if v and s is None: s = i
        if not v and s is not None:
            if i - s >= 6 and s: C.append((s * .01, i * .01))
            s = None
    voiced = np.where(~q)[0]; first, last = voiced[0] * .01, (voiced[-1] + 1) * .01
    K = len(S) - 1; L = np.array([weight(t) for t in S]); L = L / L.sum() * D
    if len(C) < K: return None
    B = np.full((K + 1, len(C) + 1), 1e9); B[0, 0] = 0; back = {}
    for k in range(1, K + 1):
        for c in range(k, len(C) + 1):
            a, b = C[c - 1]
            for p in range(k - 1, c):
                if B[k - 1, p] >= 1e9: continue
                v = B[k - 1, p] + ((a - (C[p - 1][1] if p else first) - L[k - 1]) / (.25 + .18 * L[k - 1])) ** 2 - 6 * min(b - a, .35)
                if k == K: v += ((last - b - L[K]) / (.25 + .18 * L[K])) ** 2
                if v < B[k, c]: B[k, c] = v; back[k, c] = p
    o = []
    if K:
        c = int(np.argmin(B[K]))
        for k in range(K, 0, -1): o.insert(0, C[c - 1]); c = back[k, c]
    ends = [a for a, _ in o] + [last]; begins = [first] + [b for _, b in o]
    rate = [(b - a) / l for a, b, l in zip(begins, ends, L)]; m = np.median(rate)
    if any(not .5 < v / m < 1.9 for v in rate): return None
    out = []
    for a, b in zip(begins, ends):
        y = x[max(0, int((a - .03) * r)):int((b + .06) * r)].copy(); f = int(.015 * r); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f); out.append(y)
    return out
def record(text, synth, voice):
    """-> (list of sentence sounds, sample rate)"""
    S = sentences(text)
    for _ in range(3):
        x, r = load(synth(spoken(text), voice, pace=PACE)); o = cut(x, r, S)
        if o: return o, r
    print('sentence ends unclear, recording sentence by sentence:', text[:40]); o = []
    for s in S: x, r = load(synth(spoken(s), voice, pace=PACE)); o += cut(x, r, [s])
    return o, r
def join(P, S, r):
    """Sentences of one screen with our pauses -> (sound, start second of each sentence)"""
    o = []; at = []; t = 0
    for i, (y, s) in enumerate(zip(P, S)):
        at.append(t); o.append(y); t += len(y) / r
        if i < len(P) - 1: g = np.zeros(int((ASK if s.endswith('?') else PAUSE) * r), np.float32); o.append(g); t += len(g) / r
    return np.concatenate(o), at
