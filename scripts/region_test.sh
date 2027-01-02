#!/usr/bin/env bash
# Makes the five region reels WITH voice. Posting is a separate step (REGIONS.md). Publishes nothing: no upload, no Meta or YouTube call.
# usage: region_test.sh prep | make REGION | finish      (run from a checkout of branch all-markets, in this order)
set -uo pipefail; cd "$(dirname "$0")/.."; RUN=${RUN_DIR:-/tmp/regions}; DAY=$(TZ=Asia/Kolkata date +%F); mkdir -p "$RUN" test
case "$1" in
 # The time on the reels is the time the prices were collected, the same for all five, never the time a reel is made or posted (Santy, 2 Jan 2027)
 prep) rm -f "$RUN/asof" test/LAST test/DONE; for r in nashik pune konkan marathwada vidarbha; do rm -f test/$r.{mp4,jpg,json,report.json}; done   # never post yesterday's reel again
       T=$(TZ=Asia/Kolkata date +%H:%M); M=$(( 10#${T#*:} / 5 * 5 )); AS="$DAY ${T%:*}:$(printf %02d $M)"
       python3 -c "import numpy, scipy" 2>/dev/null || pip install --break-system-packages -q numpy scipy
       git fetch -q --depth 1 origin market-data && git show FETCH_HEAD:all_markets.csv > "$RUN/early.csv" && [ -s "$RUN/early.csv" ] && cp "$RUN/early.csv" docs/all_markets.csv   # prices collected through the day
       python3 -I scripts/fetch_markets.py docs/all_markets.csv "$RUN/all.csv" && cp "$RUN/all.csv" docs/all_markets.csv && echo "$AS" > "$RUN/asof" && echo "PRICES UNTIL $AS" ;;
 make) read -r D AS < "$RUN/asof" 2>/dev/null; [ "${D:-}" = "$DAY" ] && [ -n "${AS:-}" ] || { echo "no prices collected today: run prep first"; exit 1; }
       for try in 1 2; do python3 scripts/region_post.py "$2" docs/all_markets.csv "$RUN/$2" --report-date "$DAY" --as-of "$AS" || exit 1
         C=$(python3 scripts/check_region.py "$RUN/$2"); echo "$C"; [[ ( $C == *"wrong cut"* || $C == *"script-only numbers"* ) && $try = 1 ]] || break; echo "voice cut at the wrong place, or a number heard differently: making $2 once more"; done
       for x in mp4:video.mp4 jpg:cover.jpg json:post.json report.json:REPORT.json; do cp "$RUN/$2/${x#*:}" "test/$2.${x%%:*}"; done
       python3 -c "import json;d=json.load(open('test/$2.json'));print('MADE','$2',d['date'],'voice',d['voice'],d['speaker'],d['duration'],'s')" ;;
 finish) N=$(python3 -c "import json,glob;print(sum(bool(json.load(open(f)).get('voice')) for f in glob.glob('test/*.json') if 'report' not in f))"); echo "$DAY voices=$N" > test/LAST; [ "$N" = 5 ] && echo "$DAY" > test/DONE
       git add test docs/all_markets.csv; git -c user.name=shetipradhan-bot -c user.email=actions@users.noreply.github.com commit -qm "Region reels with voice for review $DAY"; git push origin HEAD:all-markets && echo "PUSHED $(git rev-parse HEAD) voices=$N" ;;
esac
