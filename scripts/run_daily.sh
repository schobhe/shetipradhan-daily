#!/usr/bin/env bash
# Daily Shetipradhan price reel without Claude (GitHub Actions). Same steps as the Claude daily task:
# fetch MSAMB prices -> update the price page -> make the reel (Ritu voice) -> automatic checks -> publish to
# Instagram, YouTube and Facebook -> log in posted.txt.
# PUBLISH=true publishes; anything else is a dry run (fetch, render and checks only, nothing committed or posted).
# Secrets (env): DATA_GOV_IN_API_KEY (optional), SARVAM_API_KEY, YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN, META_PAGE_TOKEN, FB_PAGE_ID, IG_USER_ID
set -uo pipefail
cd "$(dirname "$0")/.."
REPO=$(pwd); RUN=${RUN_DIR:-/tmp/run}; SKILL="$REPO/vendor/reelkit"; PLAYLIST=PLPxf0q8zHUU8
DAY=$(TZ=Asia/Kolkata date +%F)
ASOF=$(TZ=Asia/Kolkata date +%H):$(printf %02d $((10#$(TZ=Asia/Kolkata date +%M) / 5 * 5)))  # price time said in the reel = publish time
rm -rf "$RUN"; mkdir -p "$RUN"
say() { echo "== $*"; }
fail() { echo "FAILED: $*"; exit 1; }
commit_push() {  # message, files...
  local msg=$1; shift
  git add "$@" && git -c user.name="shetipradhan-bot" -c user.email="actions@users.noreply.github.com" commit -q -m "$msg" || return 0
  for i in 1 2 3; do git pull -q --rebase && git push -q origin HEAD:main && return 0; sleep 5; done
  fail "git push failed"
}

# A: prices
MSAMB=ok
python3 -I scripts/fetch_prices.py docs/prices.csv "$RUN/prices.csv" || { sleep 120; python3 -I scripts/fetch_prices.py docs/prices.csv "$RUN/prices.csv"; } || { echo "MSAMB price fetch failed twice"; MSAMB=down; rm -f "$RUN/prices.csv"; }
AGM="$RUN/agmarknet_daily.csv"  # data.gov.in backup copy; never blocks the reel
timeout 600 python3 -I scripts/fetch_agmarknet.py history/agmarknet_daily.csv "$AGM" || { echo "agmarknet fetch failed (skipped)"; rm -f "$AGM"; }
DIST="$RUN/district_prices.csv"
[ $MSAMB = ok ] && python3 -I scripts/fetch_districts.py docs/district_prices.csv "$DIST" || { echo "district fetch failed (reel without districts)"; rm -f "$DIST"; }
[ $MSAMB = down ] || python3 -I - "$RUN/prices.csv" docs/prices.csv "$DAY" <<'EOF' || fail "price checks failed"
import csv, sys, datetime
new = list(csv.DictReader(open(sys.argv[1], encoding='utf-8'))); old = list(csv.DictReader(open(sys.argv[2], encoding='utf-8')))
assert list(new[0].keys()) == ['date','crop','market','variety','arrival','min','max','modal'], 'header'
assert len(new) >= len(old), 'fewer rows than before'
latest = max(r['date'] for r in new)
assert (datetime.date.fromisoformat(sys.argv[3]) - datetime.date.fromisoformat(latest)).days <= 4, 'data too old'
rng = {'onion': (300, 15000), 'soybean': (3000, 12000), 'cotton': (4000, 15000), 'tur': (4000, 15000)}
bad = [r for r in new if r['modal'] and not rng[r['crop']][0] <= float(r['modal']) <= rng[r['crop']][1]]
assert not bad, f'{len(bad)} prices out of range'
print('price checks ok, latest', latest)
EOF
if [ "${PUBLISH:-}" = "true" ]; then
  [ $MSAMB = ok ] && cp "$RUN/prices.csv" docs/prices.csv; [ -f "$DIST" ] && cp "$DIST" docs/district_prices.csv
  [ -f "$AGM" ] && cp "$AGM" history/agmarknet_daily.csv
  commit_push "Prices $DAY" docs/prices.csv docs/district_prices.csv $([ -f history/agmarknet_daily.csv ] && echo history/agmarknet_daily.csv)
fi

# B: reel
if [ "${PUBLISH:-}" = "true" ] && grep -q "^$DAY " posted.txt; then say "$DAY already posted; nothing to do"; exit 0; fi
DARGS=(); [ -f "$DIST" ] && DARGS=(--districts "$DIST")
# Backup (Santy, 1 Jan 2027): MSAMB down, or up without any price for today -> Agmarknet, named as the source in the reel. docs/prices.csv stays MSAMB only.
if [ $MSAMB = down ] || ! grep -q "^$DAY," "$RUN/prices.csv"; then
  if [ -f "$AGM" ] && python3 -I scripts/agmarknet_prices.py "$AGM" docs/prices.csv "$RUN/prices_agm.csv" "$DAY"; then
    say "using Agmarknet prices today"; mv "$RUN/prices_agm.csv" "$RUN/prices.csv"; DARGS=(--source agmarknet)
  elif [ $MSAMB = down ]; then fail "MSAMB is down and Agmarknet has too few prices for $DAY"; fi
fi
python3 scripts/daily_post.py "$RUN/prices.csv" "$RUN/out" "$SKILL" --report-date "$DAY" --as-of "$ASOF" "${DARGS[@]}" \
  || fail "reel script failed"
REPORTED=$(python3 -I -c "import json;print(json.load(open('$RUN/out/post.json'))['date'])")
[ "$REPORTED" = "$DAY" ] || { say "no new market day today (latest $REPORTED); nothing to post"; exit 0; }
if ! python3 -I scripts/checks.py "$RUN/out" "$DAY"; then
  say "first render failed checks; trying once more"
  python3 scripts/daily_post.py "$RUN/prices.csv" "$RUN/out" "$SKILL" --report-date "$DAY" --as-of "$ASOF" "${DARGS[@]}" || fail "reel script failed"
  python3 -I scripts/checks.py "$RUN/out" "$DAY" || fail "reel failed automatic checks; not published"
fi
[ "${PUBLISH:-}" = "true" ] || { say "dry run: reel made and checked, not published"; exit 0; }

cp "$RUN/out/video.mp4" "videos/$DAY.mp4"; cp "$RUN/out/cover.jpg" "videos/$DAY.jpg"
commit_push "Daily price reel $DAY" "videos/$DAY.mp4" "videos/$DAY.jpg"
SHA=$(git rev-parse HEAD); RAW="https://raw.githubusercontent.com/${GITHUB_REPOSITORY:-schobhe/shetipradhan-daily}/$SHA/videos/$DAY"
for i in $(seq 1 12); do curl -sfI "$RAW.mp4" >/dev/null && break; sleep 5; done
git pull -q --rebase; grep -q "^$DAY " posted.txt && { say "$DAY was posted meanwhile; stop"; exit 0; }

PJ="$RUN/out/post.json"; RC=0
IG=$(python3 -I scripts/meta_publish.py instagram "$PJ" "$RAW.mp4" "$RAW.jpg") || RC=1; echo "instagram: $IG"
YT=$(python3 -I scripts/yt_upload.py upload-post "$PJ" "$RUN/out/video.mp4" "$RUN/out/cover.jpg" "$PLAYLIST") || RC=1; echo "youtube: $YT"
FB=$(python3 -I scripts/meta_publish.py facebook "$PJ" "$RAW.mp4") || RC=1; echo "facebook: $FB"
FBV=$(python3 -I -c "import json,sys;print(json.loads(sys.argv[1] or '{}').get('id') or '')" "$FB")
[ -n "$FBV" ] && { python3 -I scripts/meta_publish.py thumbnail "$FBV" "$RUN/out/cover.jpg" || echo "facebook thumbnail not set (reel is published)"; }
id() { python3 -I -c "import json,sys;d=json.loads(sys.argv[1] or '{}');print(d.get('$2') or ('failed' if 'error' in d else 'none'))" "$1"; }
echo "$DAY instagram=$(id "$IG" id) facebook=$(id "$FB" id) youtube=$(id "$YT" video_id) via=actions voice=true" >> posted.txt
commit_push "Posted $DAY" posted.txt
[ $RC = 0 ] || fail "one or more platforms failed (see log above)"
say "published $DAY"
