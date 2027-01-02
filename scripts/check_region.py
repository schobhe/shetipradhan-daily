# Listens to a finished region reel's voice clips (Sarvam speech-to-text) and compares them with the script.
# usage: python3 check_region.py OUT_DIR  -> prints one line per clip and REPORT.json in OUT_DIR; exit 1 when the reel must not be posted
import sys, os, re, json, glob, uuid, difflib, subprocess, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bhav_lib as L
O = sys.argv[1]; pj = json.load(open(os.path.join(O, 'post.json'), encoding='utf-8')); bad, warn, res = [], [], []
NUM = set(L._MR) | set(L._SHE.values()) | {'हजार', 'लाख', 'शंभर'}
words = lambda t: re.findall(r'[\u0900-\u097f]+', t)
def digits(t): return re.sub(r'[\d,०-९]+', lambda m: L.mrnum(int(m.group().translate(str.maketrans('०१२३४५६७८९', '0123456789')).replace(',', '') or 0)), t)
def stt(path):
    b = uuid.uuid4().hex; body = b''.join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in (('model', 'saarika:v2.5'), ('language_code', 'mr-IN')))
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + open(path, 'rb').read() + f'\r\n--{b}--\r\n'.encode()
    h = {'Content-Type': f'multipart/form-data; boundary={b}'}
    if os.environ.get('SARVAM_API_KEY'): h['api-subscription-key'] = os.environ['SARVAM_API_KEY']
    return json.load(urllib.request.urlopen(urllib.request.Request('https://api.sarvam.ai/speech-to-text', data=body, headers=h), timeout=90))['transcript']
if not pj.get('voice'): bad.append('no voice')
else:
    for i, line in enumerate(pj['lines']):
        d = os.path.join(O, 'voice', f'part{i}'); os.makedirs(d, exist_ok=True); [os.remove(f) for f in glob.glob(d + '/*')]
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(O, 'voice', f'{i}.wav'), '-ar', '16000', '-ac', '1', '-f', 'segment', '-segment_time', '25', d + '/%d.wav'], check=True)
        try: t = digits(' '.join(stt(f) for f in sorted(glob.glob(d + '/*.wav'))))
        except Exception as e: warn.append(f'line {i}: could not be checked ({e})'); continue
        a, b = ''.join(words(line)), ''.join(words(t)); q = difflib.SequenceMatcher(None, a, b, False).ratio()
        wa, wb = {w for w in words(line) if w in NUM}, {w for w in words(t) if w in NUM}
        res.append(dict(line=i, match=round(q, 2), script=line, heard=t)); print(f'line {i}: {q:.0%} | {t}')
        if q < .7: bad.append(f'line {i} does not match ({q:.0%})')
        elif q < .85 or (wa - wb and wb - wa): warn.append(f'line {i} ({q:.0%}): script-only numbers {sorted(wa - wb)}, heard {sorted(wb - wa)}')
    for x, y in zip(res, res[1:]):   # a recording cut at the wrong pause: words of one screen are heard on the one before or after it (2 Jan 2027)
        if y['line'] != x['line'] + 1: continue
        a, b, ha, hb = words(x['script']), words(y['script']), words(x['heard']), words(y['heard'])
        if (b[0] in ha[-3:] and b[0] not in a[-4:]) or (a[-1] in hb[:3] and a[-1] not in b[:4]): bad.append(f"wrong cut between line {x['line']} and {y['line']}")
if not 30 <= pj['duration'] <= 175: bad.append(f"length {pj['duration']} s")
json.dump(dict(region=pj['region'], speaker=pj.get('speaker'), duration=pj['duration'], bad=bad, warn=warn, lines=res), open(os.path.join(O, 'REPORT.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('BAD: ' + '; '.join(bad) if bad else 'ok', '| LISTEN: ' + '; '.join(warn) if warn else ''); sys.exit(bool(bad))
