# Turn one day of data.gov.in (Agmarknet) rows into the price file daily_post.py reads, with Marathi market and
# variety names, for a reel made with `daily_post.py --source agmarknet` on a day MSAMB has too few markets.
# usage: python3 -I agmarknet_reel_prices.py history/agmarknet_daily.csv <YYYY-MM-DD> <out.csv>
# Only the APMC markets named below are kept (private trading societies are left out), in this order per crop:
# the reel shows the first six that reported, and the first one leads the narration.
import csv, sys
MARKETS = {
 'onion': [('APMC Pune', 'पुणे'), ('APMC Satara', 'सातारा'), ('APMC Rahata', 'राहाता'), ('Junnar(Alephata)', 'जुन्नर-आळेफाटा'),
           ('APMC Chattrapati Sambhajinagar', 'छत्रपती संभाजीनगर'), ('APMC Mangal Wedha', 'मंगळवेढा'),
           ('APMC Parner', 'पारनेर'), ('Junnar(Narayangaon)', 'जुन्नर-नारायणगाव'), ('Junnar(Otur)', 'जुन्नर-ओतूर'),
           ('Pune(Pimpri)', 'पुणे-पिंपरी'), ('Pune(Manjri)', 'पुणे-मांजरी'), ('Pune(Khadiki)', 'पुणे-खडकी'),
           ('Pune(Moshi)', 'पुणे-मोशी'), ('APMC Ramtek', 'रामटेक'), ('APMC Bhusaval', 'भुसावळ')],
 'soybean': [('APMC Udgir', 'उदगीर'), ('APMC Devani', 'देवणी'), ('APMC Sillod', 'सिल्लोड'), ('APMC Katol', 'काटोल'),
             ('APMC Buldhana', 'बुलढाणा'), ('APMC Rahuri', 'राहुरी'), ('APMC Paithan', 'पैठण'), ('APMC Mandhal', 'मांढळ')],
 'cotton': [('APMC Varora', 'वरोरा'), ('APMC Katol', 'काटोल'), ('APMC Mandhal', 'मांढळ'), ('APMC Kinwat', 'किनवट')],
 'tur': [('APMC Udgir', 'उदगीर'), ('APMC Devani', 'देवणी'), ('APMC Sillod', 'सिल्लोड'), ('APMC Buldhana', 'बुलढाणा'),
         ('APMC Katol', 'काटोल'), ('APMC Paithan', 'पैठण')],
}
VARIETY = {'Red': 'लाल', 'Local': 'लोकल', 'Yellow': 'पिवळा', 'Unhali': 'उन्हाळी', 'Desi': 'देशी', 'Chinchwad': 'चिंचवड'}
src, day, out = sys.argv[1:4]
got = {}
for r in csv.DictReader(open(src, encoding='utf-8')):
    if r['date'] == day and r['modal']: got.setdefault((r['crop'], r['market']), r)   # first variety per market
rows, skipped = [], sorted({m for c, m in got if m not in dict(MARKETS.get(c, []))})
for crop, markets in MARKETS.items():
    for en, mr in markets:
        r = got.get((crop, en))
        if r: rows.append(dict(date=day, crop=crop, market=mr, variety=VARIETY.get(r['variety'], '---'), arrival='',
                               min=r['min'], max=r['max'], modal=r['modal']))
with open(out, 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['date', 'crop', 'market', 'variety', 'arrival', 'min', 'max', 'modal'])
    w.writeheader(); w.writerows(rows)
print(len(rows), 'rows;', {c: sum(r['crop'] == c for r in rows) for c in MARKETS}, '; not mapped:', skipped)
