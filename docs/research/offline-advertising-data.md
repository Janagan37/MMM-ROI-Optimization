# Offline advertising data: how it is collected and how to get it

Research date: 23 December 2026. India first, with global references.

**Evidence marks used below**
- **[P]** the source page was opened and read.
- **[S]** taken from a search summary of the source; verify on the page before relying on it.
- **[G]** general industry practice or my recommendation, not a sourced fact.

## Summary

1. **India's TV ratings are currently dark.** BARC India stopped publishing viewership estimates from 1 July 2026 under a Ministry of Information and Broadcasting (MIB) directive, and they had not resumed in late December [S] ([Storyboard18](https://www.storyboard18.com/media-and-entertainment/barc-india-to-release-channel-playout-data-from-december-7-ws-l-116009.htm)). Subscribers can get airing (playout) data from 7 December 2026, without any audience figures [S].
2. **I found no free source of campaign-level offline spend by advertiser.** Free material is aggregate (industry reports, government rates, company accounts). Campaign-level data is commercial, or your own.
3. **Three different things get called "data":** what ran (airings, insertions, sites), what it cost (rate card or invoice), and who saw it (a survey or panel *estimate*). Store them separately.
4. **For measuring your own marketing, your invoices, media plans and sales are the best data there is.** External sources mainly add competitor activity and audience estimates.
5. **Recommended start:** collect your own offline plans weekly by region, buy one ad-monitoring subscription for competitors, and use geo holdouts to prove effect.

## 1. Who produces offline data, by channel

| Channel | What ran (occurrence) | Cost | Audience (estimate) | Location and timing | Frequency |
|---|---|---|---|---|---|
| Television | TAM AdEx (ad seconds); BARC playout and SpotTrek; own audio/video fingerprint monitoring | Agency invoice; rate cards; DD rate card | BARC panel (**suspended**) | Channel, programme, time of airing; market | Spot logs |
| Newspaper | TAM AdEx (column-centimetres) | Invoice; publisher or CBC rates | IRS readership (being revived); circulation from ABC or PRGI | Edition, city, date | Insertion count |
| Magazine | TAM AdEx print (magazine coverage to confirm) | Invoice; rate cards | IRS; ABC circulation | Issue date | Insertion count |
| Radio | TAM AdEx (ad seconds, with RCS India); fingerprint monitoring | Invoice; Akashvani and CBC rate cards | RAM diary panel (TAM); Akashvani's own surveys | Station, city, daypart | Spot logs |
| Outdoor | Vendor site lists; photo proof; OpenStreetMap for some structures | Vendor quote; CBC outdoor rates | RoadStar (mobile GPS model); Geopath (US); Route (GB) | Site coordinates, flight dates | Modelled contacts per person |
| Transit | Operator tenders and contracts; vendor proof | Tender value; vendor quote | Ridership or passenger traffic as a proxy | Route, station, airport, contract period | Trips as a proxy [G] |
| Cinema | Cinema ad networks' play logs | Network quote; CBC panel | Ticket sales or admissions | Screen, city, show week | Shows played |
| Events and promotions | Organiser records; your lead capture | Your invoices | Registrations, footfall counts | Venue, dates | Event count |
| Direct mail and print material | Your print and dispatch records | Print and postage invoices | Delivered pieces (not reads) | PIN code, drop date | Drops per household |

Sources for these rows: TAM AdEx measures TV in ad seconds across 600+ channels, print in column-centimetres, and radio in ad seconds across 122+ stations with RCS India [S] ([TV](https://indiantelevision.com/television/news-channel-ad-volumes-fall-just-7-per-cent-in-january-to-july-2026-says-tam-adex/), [print](https://www.exchange4media.com/media-print-news/print-ad-space-sees-modest-2-decline-in-jan-jul-tam-adex-157955.html), [radio](https://www.afaqs.com/news/media/radio-ad-volumes-rise-12-in-jan-jul-2026-tam-adex-12548523)). RAM uses a digital mobile diary [S] ([MediaNews4U](https://www.medianews4u.com/tam-media-unveils-ram-in-a-new-avatar/)). RoadStar estimates reach, frequency and impressions from anonymised mobile GPS data [S] ([Exchange4media](https://www.exchange4media.com/out-of-home-news/roadstars-ooh-currency-ambition-hinges-on-groupm-omnicom-buy-in-155661.html)).

### How each measure is derived [G]
- **Spend:** invoice (actual), then agency media plan (planned), then rate card × volume (notional). Rate-card totals overstate real spend because rates are negotiated.
- **Reach and impressions:** a panel or survey sample is weighted to the population. Impressions = people exposed × average exposures. Circulation is copies, not readers. Passenger numbers are not ad viewers.
- **Duration and location:** from the insertion order, confirmed by proof of performance (spot logs, tear sheets, geotagged photos, play logs).
- **Frequency:** impressions ÷ reach. Without a reach estimate you only have a count of insertions.
- **History:** monitoring firms keep archives and sell them; agencies keep plans and invoices; industry reports give annual totals.
- **How datasets are maintained:** monitoring firms record media and match ads to a brand and category library; audience bodies run recurring field surveys or panels, usually funded and governed by the industry that uses them.

## 2. Providers

"Not stated" means the pages or summaries I saw did not say. No prices are listed because none of the providers below published one that I saw.

### India

| Provider | Channels | Data | API | Access | History | Limits |
|---|---|---|---|---|---|---|
| [TAM Media Research](https://tamindia.com/) (AdEx, RAM) | TV, print, radio, digital; RAM for radio | Ad volumes by advertiser, brand, category; radio listening | None stated [P] | Paid; free summary PDFs | "Subscribe to get full access of our Archived reports" [P] | Volumes, not actual spend |
| [BARC India](https://www.barcindia.co.in/) | TV | Playout, SpotTrek; ratings suspended | None found | Subscription; [advertiser pricing policy](https://barcindia.co.in/policy-updates/pricing-policy-advertisers-and-others-fy-25-26.pdf) (not read) | Public page shows week 24 of 2026 [P] | No current audience data |
| [MRUC India](https://mruc.net/) (IRS) | Print, digital readership | Readership estimates | None stated [P] | Subscription and user licence [P] | Past studies; last full release early 2020, revival phased [S] ([afaqs](https://www.afaqs.com/news/media/irs-returns-with-phased-rollout-and-enhanced-media-measurement-12788987)) | No current edition found |
| [Audit Bureau of Circulations](https://auditbureau.org/) | Newspapers, magazines | Audited circulation, six-monthly | None stated | Certificates go to members [S] ([Wikipedia](https://en.wikipedia.org/wiki/Audit_Bureau_of_Circulations_(India))) | Not stated | Member access; the `www` address has a certificate error [P] |
| [PRGI, "Press in India"](https://prgi.gov.in/press-in-india) | Registered periodicals | Titles, language, frequency, self-declared circulation | None stated [P] | Free PDF ([2023-24 Vol I](https://prgi.gov.in/sites/default/files/2026-04/press_in_india_2023-24_vol_i_compressed_0.pdf)) | Several annual editions | **PRGI does not verify circulation** [S] |
| RoadStar (IOAA) | Outdoor | Modelled reach, frequency, impressions | Not stated | Commercial | Not stated | Adoption and independent validation unsettled [S] ([Exchange4media](https://www.exchange4media.com/out-of-home-news/2026inreview-indias-ooh-industry-finds-growth-but-the-question-of-returns-persists-161550.html)) |
| [Central Bureau of Communication](https://cbcindia.gov.in/media-wise-rate/) | TV, radio, print, outdoor, cinema | **Government** rate cards, empanelled agencies | None stated [P] | Free PDFs | Current cards | Government rates, not commercial market rates |
| [The Media Ant](https://www.themediaant.com/) | Many, including offline | Indicative inventory and rates | None stated [P] | Free to consult; rates "negotiable" [P] | Not stated | Marketplace figures; check reuse terms |
| Cinema networks: UFO Moviez, Qube, PVR INOX | Cinema | Screen networks and ad sales | Not stated | Buyers and agencies | Not stated | No public rate card found [S] ([Storyboard18](https://www.storyboard18.com/media-and-entertainment/cbc-extends-digital-cinema-agency-panel-validity-till-end-2026-ws-l-102444.htm)) |
| Indian Railways (IREPS e-auction) | Station and train | Advertising auctions, contract lists | None stated | Registration to bid [S] ([PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=1836803)) | Per zone | Lists are scattered PDFs on zonal railway sites |

### Global

| Provider | Geography | Channels | API | Access and limits |
|---|---|---|---|---|
| [Nielsen Ad Intel](https://www.nielsen.com/solutions/media-planning/ad-intel/) | 90+ markets per third-party listings [S] | 23 media types [S] | Not confirmed | Commercial; product page is password-protected [P]. Confirm India coverage with Nielsen |
| [MediaRadar](https://apis.io/providers/media-radar/) (includes Vivvix) | Mainly US [S] | TV, radio, outdoor, print | REST API and feeds, behind client login [S] | Commercial |
| [ACRCloud broadcast monitoring](https://www.acrcloud.com/broadcast-monitoring/) | 70,000+ radio and TV stations [P] | Radio and TV airings, including ads you upload | **Yes**, real-time and historical [P] | Billed monthly per station; 14-day trial with API [P]. Check your Indian stations |
| [FCC Public Inspection Files](http://publicfiles.fcc.gov/developer) | US | Broadcasters' public files | **Yes, free** under its terms [P] | US only; useful as a model |
| [Barb](https://www.barb.co.uk/news/barb-launches-api-to-give-clients-direct-access-to-viewing-data/) | UK | TV and video viewing | **Yes** [S] | Free to underwriters and full licence holders [S] |
| [Route](https://www.route.org.uk/) | Great Britain | Outdoor audience | Not stated | Rate card published [P] (not read) |
| [Geopath](https://geopath.org/) | US | Outdoor audience | **Yes** (Insights Suite and API) [P] | Account required |
| [OpenStreetMap](https://wiki.openstreetmap.org/wiki/Tag:advertising%3Dbillboard) via [Overpass](https://wiki.openstreetmap.org/wiki/Overpass_API) | Global | Billboard and screen locations | **Yes, free** | Incomplete; structures, not campaigns. The main public server's policy discourages commercial use [P], so use a data extract |

## 3. Public and independent collection

### Spend and market size (aggregate only)
| Resource | Gives | Link |
|---|---|---|
| WPP Media, This Year Next Year | India ad revenue by medium. December 2026 edition: total +11.1% in 2026; TV -6.8%; newspapers Rs 15,900 crore; audio Rs 2,600 crore [S] | [afaqs summary](https://www.afaqs.com/news/media/wpp-media-forecasts-indias-ad-market-to-grow-111-in-2026-134-in-2027-12873163), [mid-year report](https://www.wppmedia.com/cs/news/this-year-next-year-india-midyear-2026) |
| Pitch Madison 2026 | Forecast Rs 1,74,605 crore for 2026 [S] | [Pitch](https://www.pitchonnet.com/pitch-feature/indias-total-adex-poised-to-cross-rs-175-lakh-crore-in-2026-pmar-39083.html) |
| FICCI-EY M&E 2026 | Media and entertainment sector Rs 2.78 trillion in 2025 (not ad spend alone) [P] | [FICCI](https://ficci.in/sector/media-entertainment), [PIB release](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2244586&reg=48&lang=2) |
| TAM AdEx releases | Volume trends, top categories and advertisers | [example, print Jan-Sep 2024](https://tamindia.com/wp-content/uploads/2025/02/TAM-AdEx-Advertising-Report-on-Print_Jan-Sept24.pdf) |

Totals differ between reports because each defines the market differently. Pick one series and stay with it.

### Company accounts
- **Insurers:** non-life and health insurers report "Advertisement and publicity" as a line in the IRDAI Form NL-7 operating expenses schedule, by segment [S] ([example filing](https://www.tataaig.com/s3/NL_7_65f4df1f69.pdf), [IRDAI disclosures](https://irdai.gov.in/public-disclosures)). This is a strong free competitor signal for insurance. It mixes online and offline.
- **Listed companies:** annual reports and results often show advertising and promotion expense. Hindustan Unilever's FY26 figure is reported at about Rs 6,261 crore [S] ([summary](https://marketingmind.in/hul-reports-fy-twenty-six-adex-at-rs-six-thousand-two-hundred-and-sixty-one-cr-nearly-four-point-five-percent-yoy/)). Check whether it is standalone or consolidated.

### Government and open data
- [data.gov.in](https://www.data.gov.in/resource/year-wise-details-amount-spent-government-through-central-bureau-communication-cbc): government advertising spend through CBC, 2017-18 to 2021-22 [S]. The portal issues API keys, but an API for this dataset is not confirmed. Its help page refused automated access (HTTP 403).
- [TRAI performance indicator reports](https://trai.gov.in/release-publication/reports/performance-indicators-reports): quarterly and yearly PDFs [P]. Telecom and broadcasting context.
- [DGCA](https://www.dgca.gov.in/digigov-portal/?page=monthlyStatistics/259/4751/html) and [AAI traffic news](https://aai.aero.in/en/business-opportunities/aai-traffic-news): airport passenger statistics. Neither returned tables to an automated fetch [P], so download by hand.
- I found no open station-level railway footfall data; national totals exist, for example on [Dataful](https://dataful.in/datasets/1197) [S].

### Campaign information on the open web
Brand press releases, trade news ([exchange4media](https://www.exchange4media.com/), [afaqs](https://www.afaqs.com/), [Storyboard18](https://www.storyboard18.com/)), brand video channels for TV creatives and award entries show *that* a campaign ran and roughly what it said [G]. They do not give spend or reach.

### What I did not find
Competitor offline spend by campaign, competitor results, a public BARC or TAM API, a national hoarding permit database, or official commercial rate cards for most private media. Municipal hoarding permits may be published city by city; I did not locate any.

## 4. Linking offline ads to business results

Examples are illustrative designs, not published case studies.

| Method | How it works | Example | Strength and catch |
|---|---|---|---|
| Unique phone number | A different number per medium | Insurer prints one number in newspapers, another on buses | Cheap; misses people who search online instead |
| QR code or vanity URL | Tagged link per creative and place | A developer puts a different QR on each hoarding | Counts scanners only |
| Promo or referral code | Code tied to a campaign | Retailer's mailer code redeemed at billing | Exact for redeemers; codes leak |
| Customer survey | "Where did you hear of us?" | Clinic asks at registration | Recall is unreliable |
| CRM and sales integration | Join leads and sales to the codes above, with consent | Bank maps an enquiry number to account opening | Shows paths, not causation |
| Regional sales comparison | Sales where ads ran against where they did not | FMCG runs radio in one of two states | Confounded if markets differ |
| Geo holdout | Randomised or matched regions get no ads | TV off in one region for 8 weeks | Causal; forgoes sales and needs volume |
| Incrementality test | Difference-in-differences or synthetic control on the holdout | Telecom compares activations before and during | Needs a stable pre-period |
| Attribution | Credit rules across touchpoints | QR scan, then web purchase | Most offline exposure is invisible to it |
| Marketing mix model | Weekly regression with adstock and saturation across all media and controls | This repository's model | Covers offline; needs long history and spend that varies |

Free tools for mix models: [Google Meridian](https://developers.google.com/meridian/docs/basics/meridian-introduction) [P] and [Meta Robyn](https://github.com/facebookexperimental/robyn) [S].

### Industry examples [G]

| Industry | Typical offline media | Outcome to link | Suggested test |
|---|---|---|---|
| Banking and financial services | Print, outdoor, branch material | Accounts opened by branch catchment | Holdout by city cluster |
| Insurance | TV, print, agent events | New policies; compare with filed ad expense | Regional TV holdout |
| FMCG | TV, radio, in-store | Retail offtake by market | Matched markets |
| Retail and e-commerce | Newspaper inserts, outdoor, mailers | Store bills, app orders with codes | Mailer holdout by PIN code |
| Automobile | Print, TV, auto shows | Test drives and bookings by dealer | Dealer-area holdout |
| Telecommunications | Outdoor, TV, retail signage | Activations by circle | Circle-level comparison |
| Healthcare | Radio, local print, health camps | Appointments | Camp-catchment comparison |
| Real estate | Hoardings, print | Site visits | QR code and number per site |
| Education | Print, hoardings before admissions | Applications | City holdout in the same season |
| Travel and hospitality | Airport, magazine | Bookings by origin city | Origin-city holdout |
| Consumer electronics | TV, print at festivals | Dealer sell-out | Staggered launch by region |

For context on category weight, January to July 2026: food and beverages led TV ad volume (23%), education led print space (20%) and real estate led radio (17%) [S] (TAM AdEx coverage linked in section 1).

## 5. Feasibility matrix [G]

| Source | Fields | Reliability | History | Geography | Campaign level | API | Difficulty | Cost | Access class |
|---|---|---|---|---|---|---|---|---|---|
| Own plans, invoices, proofs | Spend, dates, sites, spots | High | As kept | Exact | Yes | Internal | Medium (collation) | Free | Company and agency |
| TAM AdEx | Advertiser, brand, volume | Good for occurrence | Archive | Channel, market | Brand level | Not stated | Low once bought | Paid | Commercial |
| Fingerprint monitoring | Airings, time, station | High for matched ads | Varies by station | Station | Per creative | Yes | Medium | Paid | Commercial |
| BARC | Playout; ratings suspended | No current audience | Past weeks | Market | Spot | Not stated | Low once bought | Paid | Subscription |
| IRS / ABC | Readers / copies | Survey / audit | Gapped / six-monthly | Region, city | No | Not stated | Low | Paid | Commercial and member |
| PRGI | Circulation | Low (self-declared) | Annual | State | No | Not stated | Medium (PDF) | Free | Public |
| RoadStar, Route, Geopath | Modelled audience | Model-based | Varies | Site | Site level | Geopath yes | Medium | Paid | Commercial |
| OpenStreetMap | Structure locations | Low coverage | Current | Coordinates | No | Yes | Low | Free | Public |
| CBC rate cards | Government rates | Official, not market | Current | By medium | No | Not stated | Medium (PDF) | Free | Public |
| Ad spend reports | Totals by medium | Estimates | Annual | National | No | No | Low | Mostly free summaries | Public |
| IRDAI NL-7, annual reports | Total ad expense | Filed accounts | Years | National | No | Not stated | Medium (PDF) | Free | Public |

**Free:** market size, rough competitor scale and context. **Paid:** who advertised what, where and when. **Company or agency only:** actual spend and outcomes.

## 6. Recommended platform

```mermaid
flowchart LR
  A[Own plans, invoices, proof files] --> L[Landing zone: raw files, never edited]
  B[Licensed feeds and APIs] --> L
  C[Public PDFs and pages] --> L
  L --> P[Parse: CSV, API, PDF tables]
  P --> S[Standardise: brand, channel, region, week, units]
  S --> Q{Quality checks}
  Q -->|pass| W[(PostgreSQL)]
  Q -->|fail| R[Review queue]
  SALES[Sales and revenue] --> W
  W --> M[Mix model and holdout analysis]
  M --> D[Dashboard]
```

### Data model (proposed extension of the current `mi` schema)

| Table | Key columns |
|---|---|
| `source` | name, licence terms, permitted use, refresh frequency |
| `source_file` | source, fetched_at, checksum, path |
| `offline_activity` | source_file, channel, advertiser, brand, campaign, region, start_date, end_date, quantity, unit (seconds, column-cm, spots, sites, pieces) |
| `offline_cost` | activity, amount, **basis** (invoiced, planned, rate card, estimated) |
| `offline_audience` | activity, reach, impressions, frequency, **method** (panel, survey, GPS model), provider |
| `site` | coordinates, type, operator |
| `response_event` | tracking number, code or URL, timestamp, region (no personal data) |

Keeping cost basis and audience method as columns stops estimates being read as actuals.

### Collection
- **Order of preference:** official API, licensed file delivery, published download, then scraping.
- **Before scraping:** check terms and robots rules, identify your client honestly, rate-limit, and never get around logins, CAPTCHAs or blocks. Some official sites refuse automated access.
- **PDFs:** text tables with `pdfplumber` or Camelot; OCR only for scans; keep page numbers; reconcile extracted totals with printed totals.
- **Standardising:** one brand and advertiser master with aliases; map cities and editions to model regions; convert flights to weekly rows; keep native units.
- **Quality checks:** duplicates, unit errors (rupees against lakh), dates outside the flight, spend without proof, proof without spend, sudden source gaps.
- **History:** append only, with a load date, so restated figures do not overwrite earlier ones.
- **Sales integration:** join at week × region × product. Do not join individual people unless there is consent and a purpose for it.

### Legal points to check with counsel
- India's DPDP Rules were notified in November 2025 and phase in; the main consent duties are reported to apply from 13 May 2027 [S] ([PIB document](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf)). Phone numbers from response tracking are personal data.
- TRAI's commercial-communication rules apply separately to follow-up calls and SMS [S] ([overview](https://ksandk.com/data-protection-and-data-privacy/marketing-consent-india-trai-tcccpr-dpdp-act/)).
- Licensed data usually restricts redistribution; recording broadcasts and storing creatives raises copyright questions.

## 7. Challenges and alternatives [G]

| Challenge | Alternative |
|---|---|
| No current TV audience data in India | Model on spend or ad seconds; use pre-suspension ratings as history only; watch for restoration |
| Readership data is old | Use circulation with a stated caveat; treat readers per copy as an assumption |
| Outdoor has no settled common measure in India | Keep a site inventory with geotagged proof; buy modelled audience for large plans only |
| Competitor spend unknown | Monitor volumes; use filed ad expense as a ceiling; never invent a split |
| Data arrives as PDFs and spreadsheets | One agency template, required as a condition of payment |
| Little variation in spend, or national-only buys | Stagger flights and vary by region so the model can learn |
| Events and mail have weak reach data | Count attendees and delivered pieces; hold out some PIN codes |

## 8. Roadmap [G]

| Priority | Work | Done when |
|---|---|---|
| 1 | Template for own offline plans, invoices and proofs; backfill two years | Weekly spend by channel and region reconciles with finance within an agreed tolerance |
| 2 | Tracking numbers, QR links and codes on new material, with consent wording | Every live campaign has at least one response key |
| 3 | Add events and direct mail to the model (TV, print, radio, outdoor and cinema are modelled on synthetic data) and load real data for all of them | Refit passes holdout checks; uncertain channels flagged |
| 4 | First geo holdout on the largest offline channel | Result compared with the model's estimate |
| 5 | Public-source loaders: filed ad expense, ad spend reports, CBC rates | Sources refresh with provenance recorded |
| 6 | Trial one ad-monitoring feed (TAM AdEx quote; ACRCloud trial) | Coverage of target markets and competitors confirmed |
| 7 | Audience data (IRS, RoadStar, BARC when restored) | Bought only where it changes a budget decision |

## 9. Checks to make before spending money
1. Ask TAM for AdEx fields, India market coverage, history depth, price and reuse terms.
2. Test ACRCloud's trial on the stations you care about.
3. Confirm Nielsen Ad Intel's India coverage.
4. Read BARC's advertiser pricing policy and confirm the ratings status.
5. Request RoadStar's methodology and any independent audit.
