# shetipradhan-daily

Daily onion & soybean mandi price reels for शेतीप्रधान | Shetipradhan.

- `videos/<date>.mp4` / `.jpg` — the day's reel and cover, served publicly so Instagram, YouTube and Facebook can fetch them.
- `scripts/fetch_prices.py` — fetches APMC prices from MSAMB (msamb.com) and merges them into a history CSV.
- `scripts/fetch_agmarknet.py` — fetches the same crops' Maharashtra prices from data.gov.in (Agmarknet) into `history/agmarknet_daily.csv`, as a backup record. Uses the `DATA_GOV_IN_API_KEY` secret, or the public demo key.
- `scripts/agmarknet_prices.py` — backup for a day when MSAMB is down or has no price for today: makes the reel's price file from the Agmarknet record (the same four crops); `daily_post.py --source agmarknet` then names Agmarknet on screen and in the captions and leaves out the district sections. Its output is never saved as `docs/prices.csv`.
- `scripts/daily_post.py` — turns the CSV into the reel, cover and captions.
- `assets/bazarbhav/thumb_base.png` — the fixed thumbnail (Santy's market-yard picture, date left blank); the script writes the date and the price boards.
- `posted.txt` — one line per published day, with post IDs.

Data source: Maharashtra State Agricultural Marketing Board (MSAMB).

## Publishing rule for every video made here (Santy, 24 Dec 2026)
Daily reels, explainers and any other video use the same steps. Windsor is only the backup.
1. Commit the video and cover, and use raw.githubusercontent.com links pinned to that commit.
2. `python3 -I scripts/meta_publish.py check`. If it fails, use Windsor for Instagram and Facebook and say why.
3. `meta_publish.py instagram POST.json VIDEO_URL COVER_URL`, then `meta_publish.py facebook POST.json VIDEO_URL`, then `meta_publish.py thumbnail VIDEO_ID COVER.jpg`. POST.json needs `instagram`, `facebook`, `title` and `voice` (true = AI voice, which turns on Instagram's AI label).
4. An error with `"published": "no"`: nothing went out, so Windsor may post it once. `"published": "unknown"`, or a run cut off part-way: never post again before checking the profile.
5. YouTube: `yt_upload.py`.
6. The Meta key is a network secret for graph.facebook.com in the cloud environment. Never look for it, print it or commit it.

## Rules for the daily reel (Santy, 23 Dec 2026)
- No human clip and no title screen: the reel opens on the news board (`hook_board`) with the day's biggest price move, readable from frame 0, and the voice says that news first. The board is also the thumbnail and stays on screen for at least 4.5 seconds, so Facebook and YouTube Shorts can take their thumbnail from the video. That crop's prices come next.
- Published every day at 6 PM India time, without asking Santy first.
- Price time = publish time. Fetch prices at the publish time and pass it as `--as-of HH:MM` (India time); the voice, closing screen and captions all use it.
- The thumbnail is the same news board as the opening: red when the price fell, green when it rose, amber when steady. `--cover photo` brings back the market-yard picture.
- Name (Santy, 2 Jan 2027, once for all): the price video is **शेतीप्रधान बाजारभाव**, the news video **शेतीप्रधान बातम्या**. On the board it is one line beside the logo. Instagram's profile grid covers two corners, so no text goes there: the reel sign top right (x 880 to 1020, y 300 to 445) and the views bottom left (y 1555 and below).
- The headline is the biggest like-for-like move (same variety) among each crop's 3 busiest markets and its well-known market.
- After the follow line, say what the page offers: daily bajarbhav, news, and technical videos on water resources engineering and natural resource management (every video ends this way; Santy, 27 Dec 2026). Say and write "जल अभियांत्रिकी", not "जलसंपदा अभियांत्रिकी".
- Facebook thumbnail: set automatically right after publishing with `meta_publish.py thumbnail VIDEO_ID COVER.jpg` (needs the Page token; Windsor has no thumbnail option).
- Title on every platform: `<emoji> <crop> भाव घसरले/वाढले! <market> ₹<price> | <day month year> बाजारभाव` (year included). YouTube adds `#Shorts`; Instagram and Facebook captions open with it.
- Trend lines follow the price (Santy, 1 Jan 2027): green where it rose, red where it fell, grey where it stayed the same, in the reel (`spark`) and on the page (`sparkline`). Never colour a trend line by crop or market.
- The date is large everywhere (Santy, 1 Jan 2027), because this is a daily series: a full-width yellow date band on the news board and thumbnail, and a yellow date box at the top of every other screen.
- Every item shows its own picture (Santy, 1 Jan 2027): `assets/icons/<slug>.png`, chosen by MSAMB commodity name through `assets/icons/map.json`. All 195 MSAMB commodities have one. `scripts/make_icons.py` makes them (Microsoft Fluent Emoji, MIT, where a correct picture exists; our own drawings for the rest). The picture must be the right crop: never a look-alike (the old cloud for cotton and rice sheaf for tur were wrong).
- Prices are always one bajar samiti's own (Santy, 1 Jan 2027), never an average over a district or several markets, because markets in the same district differ. `fetch_districts.py` reads every market and sub-market of Ahilyanagar and Pune by its MSAMB code; change and trend compare a market only with itself. The single price shown is MSAMB's "सर्वसाधारण दर" for that market (the rate most of that day's lots sold at), with its low-high range on the crop cards; call it सर्वसाधारण भाव, not सरासरी भाव.
