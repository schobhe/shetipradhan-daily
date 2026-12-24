# Central government channels for authentic agriculture news

Research date: 24 December 2026.

**Evidence labels used on every finding**
- **[OPENED]** = I fetched the page, API, repository or data file myself.
- **[SEARCH]** = seen only through the search tool's reading/summary of the page; the page itself was not opened.
- **[OLD]** = older than about 3 months.

**Important limit.** This session's network does not allow pib.gov.in, agriwelfare.gov.in, dahd.gov.in, dgft.gov.in, apeda.gov.in, egazette.gov.in, newsonair.gov.in, ddnews.gov.in or cotcorp.org.in. The fetch tool failed on PIB for the same reason. That is OUR network rule; it is NOT evidence that those sites are down or block bots. Of the government sites tried, only enam.gov.in and api.data.gov.in opened. To measure PIB volume, public GitHub projects that poll PIB every day were downloaded and their saved data counted.

## Which channels are primary sources, and which are usable?

### Takeaway
PIB is the one backbone: agriculture, fisheries, animal husbandry, food, fertiliser, commerce/APEDA, textiles and Cabinet releases all appear there. The data.gov.in Agmarknet price API is the only machine-readable source confirmed working today. DGFT and the Gazette are for confirming legal/export rules. Akashvani and DD News are good secondary cues. The other bodies are occasional checks, not daily feeds.

### Cited Findings

**Source table**

| Source (URL) | Primary? | Languages | Farm items / frequency seen | Collection | Verdict |
|---|---|---|---|---|---|
| PIB national, https://www.pib.gov.in/allRel.aspx?reg=3&lang=1 | Yes | English, Hindi, Urdu on the Delhi page | about 36 releases/day overall; farm-related on most working days (count below) | RSS + listing page | **Core, daily** |
| PIB Mumbai, region code 1, https://www.pib.gov.in/allRel.aspx?reg=1&lang=1 (URL built from the code list, not tested) | Yes | Marathi, English | Marathi farm releases exist; rate not measurable | Listing page by hand; @PIBMumbai on X | **Core for Marathi wording; check by hand** |
| data.gov.in Agmarknet API | Yes (Agriculture Ministry) | English | Daily; 9,509 rows when checked 24 Dec | API | **Core, daily (prices)** |
| Akashvani, https://newsonair.gov.in/ | Government broadcaster, secondary to ministries | English, Hindi, Marathi bulletins | At least 4 farm stories 5-19 Dec | RSS page exists, untested; bulletin files | **Good second source** |
| DD News / DD India, https://ddnews.gov.in/en/ , https://ddindia.co.in/tag/farmers/ | Government broadcaster, secondary | English (Hindi not checked) | At least 5 farm stories in Dec | Web page | **Good second source** |
| DGFT, https://www.dgft.gov.in/CP/?opt=notification | Yes (legal text) | not checked | A few relevant notices a month at most | PDF list | **Check daily, use rarely** |
| APEDA mirror, https://apeda.gov.in/dgft-notifications | Mirror of DGFT | English | as DGFT | Web list | Cross-check |
| eGazette, https://egazette.gov.in/RecentUploads.aspx?Category=6 | Yes (final legal text) | not checked | Rate not measured | PDF list | Confirmation only |
| Crop Weather Watch Group, https://desagri.gov.in/ | Yes | English | Weekly (Mondays) | PDFs | **Weekly sowing item** |
| NABARD, https://www.nabard.org/news.aspx | Yes for own news | English seen | 2 items seen in early Dec | Web page | Weekly check |
| e-NAM, https://enam.gov.in/dashboard/live_price | Yes | 12+ languages in menu, incl. Marathi | Prices, not news | Dashboard | Optional |
| CCI, NAFED, FCI, Food and Consumer Affairs own sites | Yes | - | No recent news pages surfaced | - | Follow via PIB |
| DD Kisan / Krishi Darshan (YouTube) | Broadcaster | Hindi | Programmes, not a news wire | Video | Not for news |

**PIB**
- PIB's page (saved copy, Nov 2026) has region codes 3 = Delhi, 1 = Mumbai, 48 = National, plus ministry, day, month and year filters. Ministry codes: Agriculture 27; Fisheries, Animal Husbandry and Dairying 1340; Consumer Affairs, Food and Public Distribution 39; Chemicals and Fertilizers 41; Commerce 16; Cooperation 1440; Food Processing 40; Textiles 19; Cabinet 61; CCEA 63; Cabinet Committee on Price 71. [OPENED, saved copy] — [pib-daily repository](https://github.com/RaviTeja269/pib-daily)
- PIB Mumbai says it issues all its press releases in Marathi for regional media. [SEARCH] [OLD] — [PIB Mumbai workshop release](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2137443)
- Marathi farm examples: kharif 2026-27 MSP Cabinet decision, 13 May 2026. [SEARCH] [OLD] — [PIB Marathi](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2260692&reg=3&lang=2); Maharashtra agriculture minister meets Union minister on rain damage, 27 March 2026. [SEARCH] [OLD] — [PIB Marathi](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2246319&reg=3&lang=2)
- A December 2026 Maharashtra-specific PIB release: BHASHINI and the state's Nanaji Deshmukh Krishi Sanjivani project sign an MoU for voice advisory, starting with Marathi, Bhili and English. [SEARCH] — [PIB](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2348873&lang=1&reg=1)
- @PIBMumbai is the "PIB in Maharashtra" account on X. [SEARCH] — [X](https://x.com/pibmumbai)
- PIB publishes New India Samachar as a fortnightly Marathi PDF; the 1-15 May 2026 issue was found. Useful for Marathi terms, too slow for news. [SEARCH] [OLD] — [Magazine PDF](https://newindiasamachar.pib.gov.in/WriteReadData/Magazine/2026/May/M202605019.pdf)

**Mandi prices**
- The API "Current Daily Price of Various Commodities from Various Markets (Mandi)" answered at research time: last updated 2026-12-24 06:00 UTC, 9,509 records, with 24/12/2026 arrivals; publisher listed as the Agriculture Ministry. [OPENED] — [data.gov.in resource](https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070)
- This project already uses it: 236 Maharashtra rows for 22 Dec and 161 for 23 Dec 2026 in history/agmarknet_daily.csv. The script notes that data.gov.in does not answer Python's default User-Agent. [OPENED, local file]
- e-NAM home and live-price pages open. Trap: https://enam.gov.in/web/dashboard/live_price returns the home page with a "200 OK"; the real page is https://enam.gov.in/dashboard/live_price. Price rows load by script and were not tested. [OPENED] — [e-NAM](https://enam.gov.in/dashboard/live_price)

**Export and import rules**
- DGFT's list ran to 12 December 2026. [SEARCH] — [DGFT notifications](https://www.dgft.gov.in/CP/?opt=notification)
- Relevant recent notices: 54/2026-27 (12 Dec, raw sugar import policy) and 47/2026-27 (9 Nov, rice export conditions). [SEARCH, third-party summaries; official text not read] — [RASP International](https://raspinternational.in/dgft-updates/)
- Notice 45/2026-27 (19 Oct) extended duty-free raw sugar imports to 31 Dec 2026. [SEARCH, third party] — [TaxGuru](https://taxguru.in/dgft/duty-free-raw-sugar-import-deadline-extended-31-december-2026.html)
- A public tracker was reading the Gazette's recent-uploads page from GitHub and recorded gazettes in December, with 0 consecutive failures on 22 Dec 2026. [OPENED] — [egazette-tracker](https://github.com/anjorkhopade-ux/egazette-tracker)

**Broadcasters**
- Akashvani: National Krishi Uday Expo (19 Dec) — [link](https://newsonair.gov.in/2nd-edition-of-national-krishi-uday-expo-2026-begins-in-madhya-pradesh/); 11 crore Farmer IDs (updated 17 Dec) — [link](https://newsonair.gov.in/centre-achieves-target-of-creating-11-crore-farmer-ids-across-the-country/); arecanut farmers (9 Dec) — [link](https://newsonair.gov.in/union-minister-shivraj-singh-chouhan-holds-meeting-with-delegation-of-arecanut-farmers-from-karnataka-in-new-delhi/); soil health entrepreneurs (5 Dec) — [link](https://newsonair.gov.in/agriculture-minister-shivraj-singh-chouhan-launches-initiative-to-develop-one-lakh-soil-health-entrepreneurs-at-vidisha-in-madhya-pradesh/). [SEARCH]
- Akashvani Marathi bulletins are posted as downloadable text: Pune at 07:10 and 18:00 (latest seen 12 Nov 2026) — [Pune](https://newsonair.gov.in/bulletins-city/pune/); Mumbai several times a day (latest seen 31 Oct 2026) — [Mumbai](https://newsonair.gov.in/bulletins-city/mumbai/); a national Marathi 08:30 bulletin dated 5 Dec 2026 — [text bulletins](https://newsonair.gov.in/bulletins-category/nsd-text/). General news, not farm-only. [SEARCH]
- DD News/DD India: record 378.5 million tonne foodgrain output (22 Dec) — [DD News](https://ddnews.gov.in/en/india-records-all-time-high-foodgrain-production-of-378-5-million-tonnes-in-2025-26/); onion mandi prices down 41% (Dec) — [DD India](https://ddindia.co.in/2026/12/onion-prices-decline-41-in-mandis-as-kharif-arrivals-increase/). [SEARCH]
- Krishi Darshan episodes found on YouTube were dated January to May 2026; no 2026 DD Kisan news bulletin was found. [SEARCH] [OLD] — [example](https://www.youtube.com/watch?v=vHA0uUx2a3U)

**Other bodies**
- Crop Weather Watch Group meets every Monday and reviews sowing, weather and reservoirs; weekly minutes and data are listed. [SEARCH; latest date not confirmed] — [CFCC division](https://desagri.gov.in/divisions-cell/crop-forecast-coordination-centre-cfcc/), [sitemap](https://desagri.gov.in/sitemap/)
- NABARD's home page showed a Rural Economic Conditions survey (2 Dec 2026) and an artisans item (7 Dec 2026). [SEARCH] — [NABARD](https://www.nabard.org/EngDefault.aspx)
- For agriwelfare.gov.in, one recent document surfaced (mechanisation guidelines, Aug 2026) and no dated news page. [SEARCH] — [PDF](https://agriwelfare.gov.in/Documents/SMAM_2026F_Operational_Guidelines_Revision.pdf)

### Inferences
- PIB is where each ministry's news lands, so separate daily polling of ministry sites adds little.
- For a rule that affects sales (export duty, stock limit, MSP), use PIB for the news and DGFT or the Gazette for exact terms.
- Akashvani Marathi bulletins could help with natural Marathi wording.

### Gaps
- No Marathi PIB farm release from October-December 2026 was found by search. This may be a search weakness; the PIB Mumbai page must be checked by hand before relying on it daily.
- No official PIB email list, WhatsApp channel or API was confirmed.
- CCI 2026-27 procurement in Maharashtra: no official late-2026 figure found. NAFED and FCI: no recent news pages found.
- Whether the ministries' own sites have working RSS was not established.

## How many agriculture items appear per day or week, with recent examples?

### Takeaway
A conservative count found clear farm stories on 18 of the 30 days from 24 November to 23 December 2026, usually 1-3 stories, with 4-6 on busy days. Sundays and Mondays are often empty. The true number is higher because the archive used misses releases.

### Cited Findings
- The archive holds 1,544 PIB releases for 11 Nov-24 Dec 2026 (43 daily files; 3 Dec missing), about 36 a day. A title keyword search in Hindi and English matched 75, before removing Hindi/English duplicates and false matches. [OPENED, own count] — [pib-daily data](https://github.com/RaviTeja269/pib-daily/tree/main/site/data)
- Days with zero title matches: 15, 16, 19, 21, 22, 23, 29, 30 Nov; 1, 16, 20, 21, 24 Dec (24 Dec was only a part-day). [OPENED, own count] — [same data](https://github.com/RaviTeja269/pib-daily/tree/main/site/data)
- The archive is incomplete. It shows no farm item on 16 Dec, yet PIB posted the Animal Husbandry year-end review that day. [SEARCH] — [PIB 2350248](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2350248&reg=48&lang=2). It also lacks a 23 Dec release setting up a committee on sugarcane farmers and the sugar sector, which another project captured. [OPENED] — [India Development Dashboard](https://github.com/Subhadeep998/India-Development-Dashboard)

**Dated examples, 25 Nov-23 Dec 2026.** Titles read in the archive [OPENED]; full releases not opened. Links are to PIB.

| Date | Story | PIB ID |
|---|---|---|
| 23 Dec | Fertiliser availability adequate for rabi 2026-27 | [2353533](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2353533) |
| 22 Dec | Rabi nutrient-based subsidy rates; steps for timely fertiliser supply; urea investment policy | [2353395](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2353395), [2353439](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2353439), [2353464](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2353464) |
| 22 Dec | ICAR monthly review (search summary says pink bollworm in cotton was raised) | [2353340](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2353340) |
| 19 Dec | Two seizures of diverted or smuggled subsidised urea | [2351770](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2351770), [2351768](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2351768) |
| 18 Dec | APEDA: GI-tagged rice from West Bengal exported to the US | [2351104](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2351104) |
| 15 Dec | Agriculture minister on farmers' interests in trade deal | [2349937](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2349937) |
| 9 Dec | Cabinet approves copra MSP for 2027 season | [2347524](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2347524) |
| 5 Dec | Four new climate-resilient wheat varieties for peninsular and central India; seven new BARC crop varieties | [2345739](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2345739), [2345909](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2345909) |
| 4 Dec | Onion mandi prices fall as kharif arrivals rise | [2345589](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2345589) |
| 28 Nov | Stock limits on raw jute | [2343067](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2343067) |
| 27 Nov | Fisheries secretary's event at the animal and fishery sciences university, Nagpur | [2342631](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2342631) |
| 26 Nov | Final 2025-26 and first advance kharif 2026-27 crop estimates | [2341768](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2341768) |

- The 4 Dec onion story was widely carried: all-India wholesale average fell from Rs 4,656 to Rs 2,745 per quintal in a month (about 41%), with a 26% November fall at Lasalgaon reported. [SEARCH] — [Upstox](https://upstox.com/news/business-news/latest-updates/onion-wholesale-prices-crash-41-in-a-month-as-fresh-kharif-supplies-flood-mandis/article-204506/)
- The PIB listing also showed, around 18-22 Dec, MSP procurement of over 3 lakh tonnes of pulses and oilseeds for Uttar Pradesh and Chhattisgarh, and new risks (wild animals, flooding) under crop insurance. [SEARCH] — [PIB listing](https://www.pib.gov.in/allrelease.aspx?reg=3&lang=1), [Legacy IAS summary, 23 Dec](https://www.legacyias.com/pib-summaries-23-december-2026/)

### Inferences
- The 18-of-30 figure is my editorial reading of titles. Counted: 25, 26, 27, 28 Nov; 2, 4, 5, 6, 9, 10, 12, 13, 15, 16, 18, 19, 22, 23 Dec (16 Dec counted from search). Days with only marginal items (24 Nov; 7, 8, 11, 17 Dec) were excluded.
- Many releases are ministerial visits, speeches or meetings, with little a farmer can use. "Farmer-actionable" stories are fewer than the raw count.
- Few items are Maharashtra-specific; most need a "what this means here" line.
- December may be busier than usual because Parliament replies and year-end reviews appear then. Budget and MSP seasons will also be busy; other months may be thinner.
- Fisheries and animal husbandry appear on roughly a handful of days a month.

### Gaps
- Exact counts by ministry were not possible: the archive marks every release's ministry as "Unknown".
- No comparable count could be made for Akashvani, DD News, DGFT or the Gazette.

## Is there an official RSS feed, API or stable page, and what is broken or blocked?

### Takeaway
PIB's national RSS works for some cloud users today but is fragile: 20 items only, mostly Hindi in practice, titles only, no usable Mumbai feed seen, and "403 forbidden" for some GitHub-hosted users. An automated collector needs an alarm, because failures look like "no news today".

### Cited Findings

**Feeds and addresses**
- PIB feed directory: https://www.pib.gov.in/ViewRss.aspx?reg=3&lang=1 ; national feed: https://www.pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3 [SEARCH for directory] — [ViewRss](https://www.pib.gov.in/ViewRss.aspx?reg=3&lang=1)
- In a saved diagnostic (Nov 2026), the national feed returned 200 with 20 items. The feeds for Regid=1 (Mumbai's code) and Regid=2 returned 200 but **zero items**. [OPENED] — [diagnostic report](https://github.com/RaviTeja269/pib-daily/blob/main/debug/report.txt)
- In the same test, Lang=1 (English) and Lang=2 (Hindi) returned the same items, and the ones listed were Hindi. [OPENED] — [same report](https://github.com/RaviTeja269/pib-daily/blob/main/debug/report.txt). Another developer reports that the address without "www" redirects the English feed to Hindi, and that adding www and &reg=3 fixes it. [OPENED, Oct 2026] — [ad-apps-builds PR 9](https://github.com/hemantpatle153-ops/ad-apps-builds/pull/9)
- A PIB Marathi feed page exists at https://www.pib.gov.in/ViewRss.aspx?reg=1&lang=9 (Lang=9, Regid=1). [SEARCH; whether it delivers items is unknown] — [ViewRss Marathi](https://www.pib.gov.in/ViewRss.aspx?reg=1&lang=9)
- The feed carries no article text, so keyword filters see only titles. [OPENED] — [INDIA_PIB-monitor](https://github.com/lundonhong-hub/INDIA_PIB-monitor)

**Blocking reports conflict**
- Works: INDIA_PIB-monitor, set to run every 15 minutes on GitHub, had new release IDs saved on 24 Dec 2026; its author says PIB rejects the default program identity with a 403. [OPENED] — [repository](https://github.com/lundonhong-hub/INDIA_PIB-monitor)
- Works: pib-daily was also still collecting on 24 Dec 2026. [OPENED] — [repository](https://github.com/RaviTeja269/pib-daily)
- Fails: 403 from GitHub's servers on 25 Oct 2026; feed switched off. [OPENED] — [netra-india-observatory PR 73](https://github.com/krunal6649/netra-india-observatory/pull/73)
- Fails: PIB RSS disabled on 2 Nov 2026 after repeated errors from GitHub; the author kept monitoring the PIB website from a phone (Termux) instead. [OPENED] — [news-bot PR 86](https://github.com/uunivpt/news-bot/pull/86)
- One developer says program identities naming Chrome or a bot are blocked while plain "Mozilla/5.0" passes. [OPENED] — [PR 9](https://github.com/hemantpatle153-ops/ad-apps-builds/pull/9). This conflicts with INDIA_PIB-monitor, which succeeds with a Chrome identity. So the cause is unproven.

**Silent failures**
- pib-daily-tracker has 129 daily digests from 5 Aug to 24 Dec 2026, and all 129 say no press releases were published, which is false. [OPENED, own count] — [repository](https://github.com/27anushkasingh/pib-daily-tracker)
- PolicyDhara's health check (21 Dec 2026) shows "200 OK" and exactly 73 links for every PIB ministry page listed, including Agriculture, Fisheries and Cabinet, marks them undated, and last rated them healthy on 27 Oct. [OPENED] — [source_health.json](https://github.com/Varnasr/PolicyDhara/blob/main/data/source_health.json)

**Other feeds**
- Akashvani has an RSS page at https://newsonair.gov.in/rss-feeds/ ; the copy seen had August 2026 items. [SEARCH; current status unknown] — [RSS page](https://newsonair.gov.in/rss-feeds/)
- An existing dashboard finds PIB, DD News and Akashvani items through Google News searches such as "site:pib.gov.in". It picked up good PIB items on 23-24 Dec, but listed old stories (for example the kharif MSP decision of May) as 24 Dec. [OPENED] — [India Development Dashboard](https://github.com/Subhadeep998/India-Development-Dashboard)

### Inferences
- The identical 73 links strongly suggest that a simple web address with a ministry code does NOT filter PIB's list; the filter probably needs the page's own form. Do not build on "?MinId=27" links without testing.
- The feed holds only 20 items against about 36 releases a day, so it must be read many times a day. One daily read will miss items.
- Google News is usable as a backup finder only. The date must be read on the PIB page itself.
- A practical method: poll the PIB feed hourly, pick farm titles by Hindi and English keywords, open each release to confirm date and ministry, and send an alert if a normal weekday shows zero PIB releases of any kind.
- If PIB refuses automated access, the fallback is a two-minute manual check on a phone of the PIB listing and @PIBMumbai, not a technical workaround.

### Gaps
- No source confirmed a formal block on foreign IP addresses; the 403 reports are anecdotal.
- PIB, DGFT, Gazette, Akashvani and DD News were not tested from this project's own GitHub or cloud setup. A one-time test is needed before building.
- Whether PIB Mumbai's Marathi list works in automation is unknown.

## Is there enough for daily, or only alternate-day?

### Takeaway
Central policy news alone supports an alternate-day reel comfortably, not a guaranteed daily one. A daily slot is realistic only if quiet days are filled with mandi prices or non-central sources.

### Cited Findings
- Clear farm stories on 18 of 30 days (24 Nov-23 Dec 2026), a minimum figure. [OPENED, own count] — [pib-daily data](https://github.com/RaviTeja269/pib-daily/tree/main/site/data)
- Longest run of archive zero-match days: three (21-23 Nov and 29 Nov-1 Dec). [OPENED, own count] — [same data](https://github.com/RaviTeja269/pib-daily/tree/main/site/data)
- Mandi price data is refreshed daily and was live on 24 Dec 2026. [OPENED] — [data.gov.in](https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070)

### Inferences
- Recommended start: alternate-day, 2-4 items per reel, drawn from the previous 2-3 days of PIB. Even the three-day gaps can be bridged by using one held-back evergreen or price item.
- Move to daily only after about a month of logging shows few empty days. Avoid promising Sunday and Monday editions.
- Busy days (4 Dec, 5 Dec, 22 Dec) provide surplus non-urgent items, such as new varieties or schemes, to hold for quiet days.
- Suggested order of trust: PIB release or DGFT/Gazette text first; Akashvani/DD News as second confirmation; private news only as a pointer back to the official release.

### Gaps
- One month was measured, partly during a Parliament session. A quieter month could be thinner.

## Addendum: NITI Aayog (24 Dec 2026)
- [SEARCH] No agriculture report dated Nov-Dec 2026 surfaced. Earlier 2026 items: Net Zero agriculture scenarios (Feb 2026, https://niti.gov.in/sites/default/files/2026-02/Scenarios-Towards-Viksit-Bharat-and-Net-Zero-Sectoral-Insights-Agriculture.pdf), natural farming toolkit (Mar 2026). Periodic reports, not a news feed.
