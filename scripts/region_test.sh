#!/usr/bin/env bash
# Makes the five region reels WITH voice for Santy to hear (his yes, 1 Jan 2027). Publishes nothing: no upload, no Meta or YouTube call.
# usage: region_test.sh prep | make REGION | finish      (run from a checkout of branch all-markets, in this order)
set -uo pipefail; cd "$(dirname "$0")/.."; RUN=${RUN_DIR:-/tmp/regions}; DAY=$(TZ=Asia/Kolkata date +%F); mkdir -p "$RUN" test
case "$1" in
 prep) python3 -c "import numpy, scipy" 2>/dev/null || pip install --break-system-packages -q numpy scipy
       git fetch -q --depth 1 origin market-data && git show FETCH_HEAD:all_markets.csv > "$RUN/early.csv" && [ -s "$RUN/early.csv" ] && cp "$RUN/early.csv" docs/all_markets.csv   # prices collected through the day
       python3 -I scripts/fetch_markets.py docs/all_markets.csv "$RUN/all.csv" && cp "$RUN/all.csv" docs/all_markets.csv ;;
 make) M=$(( 10#$(TZ=Asia/Kolkata date +%M) / 5 * 5 )); AS=$(TZ=Asia/Kolkata date +%H):$(printf %02d $M)
       python3 scripts/region_post.py "$2" docs/all_markets.csv "$RUN/$2" --report-date "$DAY" --as-of "$AS" || exit 1
       python3 scripts/check_region.py "$RUN/$2"; for x in mp4:video.mp4 jpg:cover.jpg json:post.json report.json:REPORT.json; do cp "$RUN/$2/${x#*:}" "test/$2.${x%%:*}"; done
       python3 -c "import json;d=json.load(open('test/$2.json'));print('MADE','$2',d['date'],'voice',d['voice'],d['speaker'],d['duration'],'s')" ;;
 finish) N=$(python3 -c "import json,glob;print(sum(bool(json.load(open(f)).get('voice')) for f in glob.glob('test/*.json') if 'report' not in f))"); echo "$DAY voices=$N" > test/LAST; [ "$N" = 5 ] && echo "$DAY" > test/DONE
       git add test docs/all_markets.csv; git -c user.name=shetipradhan-bot -c user.email=actions@users.noreply.github.com commit -qm "Region reels with voice for review $DAY"; git push origin HEAD:all-markets && echo "PUSHED $(git rev-parse HEAD) voices=$N" ;;
esac
