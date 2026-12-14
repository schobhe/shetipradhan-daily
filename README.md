# shetipradhan-daily

Daily onion & soybean mandi price reels for शेतीप्रधान | Shetipradhan.

- `videos/<date>.mp4` / `.jpg` — the day's reel and cover, served publicly so Instagram, YouTube and Facebook can fetch them.
- `scripts/fetch_prices.py` — fetches APMC prices from MSAMB (msamb.com) and merges them into a history CSV.
- `scripts/daily_post.py` — turns the CSV into the reel, cover and captions.
- `posted.txt` — one line per published day, with post IDs.

Data source: Maharashtra State Agricultural Marketing Board (MSAMB).
