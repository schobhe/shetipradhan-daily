# Region reels: made and posted every day at 5 PM
Santy, 2 Jan 2027, 17:29 IST, after watching the first five with voice: "Now post all the videos for today and also post without my approval from tomorrow onwards. Good job!" So from 3 Jan 2027 the 5 PM run makes the five reels, checks them and posts them by itself. Shetipradhan accounts only.

## MAKE (5 PM run)
1. W = /home/user/regions, a worktree of branch `all-markets` at its newest commit: in the daily repo `git fetch --depth 50 origin all-markets`, then `git worktree add --force -B all-markets /home/user/regions FETCH_HEAD`. If `test/LAST` starts with today's date (India) and says voices=5, today's set exists: skip to step 4.
2. In W, each in the foreground with a 600000 ms timeout: `bash scripts/region_test.sh prep` (if it fails, once more; if it fails again, stop and say so), then one at a time `bash scripts/region_test.sh make` with konkan, nashik, pune, marathwada, vidarbha, then `bash scripts/region_test.sh finish`. A region that fails or has no voice: once more, then go on.
3. Look at the cover and three frames of each video (ffmpeg, scale 360): right region and date, prices present, nothing broken. Do not edit scripts.
4. Note the commit SHA that `finish` printed after PUSHED (or `git log -1 --format=%H -- test/LAST` when today's set already existed). In the daily run go straight on to POST; do not wait for a reply.

## POST
Which regions: in the daily run, every region made today that has a voice, has today's date, has no BAD in its check, and looked right in MAKE step 3. In a run started with `POST REGIONS`, exactly the regions named there.
- A LISTEN note alone never stops a reel: `make` has already recorded it once more, and the speech check often mishears. Post it and put the note in the final message.
- Never leave a region out silently. For each region not posted, say which and the plain reason (too few markets reported, no voice, BAD and its text, broken picture).
- A region whose newest prices are not from today is not posted; on Sundays and holidays that can be some or all of them.
1. W as in MAKE step 1. Check `python3 -I scripts/meta_publish.py check`. If Meta fails, stop, post nothing and say so. Never look for or print a key.
2. Every description carries the YouTube links of all the regions (Santy, 2 Jan 2027; the voice says so), so YouTube goes first. Each call in the foreground with a 600000 ms timeout, one region per call, and finish a step for all the regions before the next step:
   a. `bash scripts/region_publish.sh <date> <sha> youtube <region>`
   b. `bash scripts/region_publish.sh <date> <sha> social <region>` (Instagram and Facebook)
   c. `bash scripts/region_publish.sh <date> <sha> links <region>` for every region that is on YouTube that day, also ones posted earlier (puts the links into the YouTube descriptions; safe to repeat)
   If a region fails on YouTube, go on with the others: its link is then left out. Everything is posted once and logged in `test/posted.txt`. If a call is cut off, run nothing again by hand: the log then says `trying` or `unknown`, and Santy should look at the profile. Never delete log lines. No Windsor for region reels.
3. Final message, short and in plain English, sent to his phone: how many of the five were posted, then for each region and platform, the link or the plain error, and how many region links the descriptions carry. Then any LISTEN notes.
