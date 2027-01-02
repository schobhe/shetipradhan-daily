# Puts the day's YouTube links of all region videos into the descriptions (Santy, 2 Jan 2027).
# region_post.py writes every link as https://youtu.be/@<region>; the real address is known only once YouTube has the video.
# usage: region_links.py POST.json LOG DAY   -> fills POST.json in place from "DAY region youtube ok ID" lines; prints how many links
import sys, re, json
MARK = '📍 सर्व विभागांचे व्हिडिओ पाहा:'
TOKEN = re.compile(r'https://youtu\.be/@([a-z]+)_*')
def links(log, day): return dict(re.findall(rf'^{re.escape(day)} (\w+) youtube ok ([\w-]{{11}})$', log, re.M))
def fill(text, ids):
    out = []
    for l in text.split('\n'):
        m = TOKEN.search(l)
        if m and m[1] not in ids: continue          # not on YouTube (yet): no dead link
        out.append(TOKEN.sub(lambda k: 'https://youtu.be/' + ids[k[1]], l))
    if MARK in out and not any('https://youtu.be/' in l for l in out): out.remove(MARK)
    return '\n'.join(out)
if __name__ == '__main__':
    p, log, day = sys.argv[1:4]; d = json.load(open(p, encoding='utf-8')); ids = links(open(log, encoding='utf-8').read(), day)
    for k in ('instagram', 'facebook', 'facebook_short', 'yt_description', 'yt_description_short'):
        if k in d: d[k] = fill(d[k], ids)
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print(len(ids), 'links:', ' '.join(sorted(ids)))
