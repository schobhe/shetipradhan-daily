# shetipradhan-daily

Daily onion & soybean mandi price reels for शेतीप्रधान | Shetipradhan.

- `videos/<date>.mp4` / `.jpg` — the day's reel and cover, served publicly so Instagram, YouTube and Facebook can fetch them.
- `scripts/fetch_prices.py` — fetches APMC prices from MSAMB (msamb.com) and merges them into a history CSV.
- `scripts/fetch_agmarknet.py` — fetches the same crops' Maharashtra prices from data.gov.in (Agmarknet) into `history/agmarknet_daily.csv`, as a backup record. Uses the `DATA_GOV_IN_API_KEY` secret, or the public demo key.
- `scripts/daily_post.py` — turns the CSV into the reel, cover and captions.
- `assets/bazarbhav/thumb_base.png` — the fixed thumbnail (Santy's market-yard picture, date left blank); the script writes the date and the price boards.
- `posted.txt` — one line per published day, with post IDs.

Data source: Maharashtra State Agricultural Marketing Board (MSAMB).

## Rules for the daily reel (Santy, 23 Dec 2026)
- The reel opens on the day's thumbnail for at least 2 seconds, with the voice saying the date over it, then goes straight to the first crop's prices. No other human clip and no title screen.
- Published every day at 6 PM India time, without asking Santy first.
- Price time = publish time. Fetch prices at the publish time and pass it as `--as-of HH:MM` (India time); the voice, closing screen and captions all use it.
- The thumbnail picture stays the same every day; the script updates the date, a big board with the day's biggest price move, and the other crops' prices.
- After the follow line, say what the page offers: daily bajarbhav, news analysis and other informative videos.
- Title on every platform: `<emoji> <crop> भाव घसरले/वाढले! <market> ₹<price> | <day month year> बाजारभाव` (year included). YouTube adds `#Shorts`; Instagram and Facebook captions open with it.
