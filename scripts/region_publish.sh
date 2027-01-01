#!/usr/bin/env bash
# Posts reviewed region reels to Instagram, Facebook and YouTube (Shetipradhan only). Run ONLY after Santy has said "post" for them.
# usage: region_publish.sh YYYY-MM-DD SHA REGION...     SHA = the all-markets commit whose test/ folder Santy reviewed; the date is checked against it
# test/posted.txt gets "trying" before every publish call and the result after it, so a cut-off run never posts the same thing twice.
set -uo pipefail; cd "$(dirname "$0")/.."; DAY=$1; SHA=$2; shift 2; LOG=test/posted.txt; W=$(mktemp -d); PLAYLIST=PLPxf0q8zHUU8; RC=0; touch $LOG
save() { git add $LOG; git -c user.name=shetipradhan-bot -c user.email=actions@users.noreply.github.com commit -qm "Region reels: $1" || return 0
         for i in 1 2 3; do git pull -q --rebase origin all-markets && git push -q origin HEAD:all-markets && return 0; sleep 4; done; echo "LOG NOT PUSHED"; return 1; }
git pull -q --rebase origin all-markets || { echo "cannot update the log; nothing posted"; exit 1; }
git cat-file -e "$SHA^{commit}" 2>/dev/null || git fetch -q origin "$SHA" || { echo "unknown commit $SHA; nothing posted"; exit 1; }
for R in "$@"; do
  case $R in nashik|pune|konkan|marathwada|vidarbha) ;; *) echo "$R: unknown region"; RC=1; continue;; esac
  for x in mp4 jpg json; do git show "$SHA:test/$R.$x" > "$W/$R.$x" || { echo "$R: $x missing"; RC=1; continue 2; }; done
  python3 -I -c "import json,sys;d=json.load(open(sys.argv[1]));sys.exit(not(d['voice'] is True and d['region']==sys.argv[2] and d['date']==sys.argv[3]))" "$W/$R.json" "$R" "$DAY" || { echo "$R: no voice, or its prices are not from $DAY; not posted"; RC=1; continue; }
  RAW="https://raw.githubusercontent.com/schobhe/shetipradhan-daily/$SHA/test/$R"
  for P in instagram facebook youtube; do
    grep -q "^$DAY $R $P " $LOG && { echo "$R $P: already posted or tried, skipped: $(grep "^$DAY $R $P " $LOG | tail -1)"; continue; }
    echo "$DAY $R $P trying" >> $LOG; save "$DAY $R $P" || { echo "stopped: the log could not be saved, so $P was not posted"; exit 1; }
    case $P in instagram) O=$(python3 -I scripts/meta_publish.py instagram "$W/$R.json" "$RAW.mp4" "$RAW.jpg");;
               facebook) O=$(python3 -I scripts/meta_publish.py facebook "$W/$R.json" "$RAW.mp4");;
               youtube) O=$(python3 scripts/yt_upload.py upload-post "$W/$R.json" "$W/$R.mp4" "$W/$R.jpg" $PLAYLIST);; esac
    S=$(python3 -I -c "
import json,sys
try: d=json.loads(sys.argv[1].strip().splitlines()[-1])
except Exception: d={}
i=d.get('id') or d.get('video_id'); print('ok '+str(i) if i else 'failed' if d.get('published')=='no' else 'unknown')" "$O")
    sed -i "s|^$DAY $R $P trying\$|$DAY $R $P $S|" $LOG; echo "$R $P: $S $O"; [[ $S == ok* ]] || RC=1
    [ $P = facebook ] && [[ $S == ok* ]] && { python3 -I scripts/meta_publish.py thumbnail "${S#ok }" "$W/$R.jpg" || echo "$R: Facebook thumbnail not set"; }
  done; save "$DAY $R done"
done; exit $RC
