# $150+ books on Amazon.de and Amazon.ca: what actually sells

_Research run 10 Dec 2026. Data: `data/search_books.csv` (1,952 rows, 1,409 unique books), `data/shortlist.csv`._

## 1. The $150 rule, both ways

Exchange rates assumed: 1 EUR = 1.13 USD, 1 USD = 1.42 CAD (Oct–Nov 2026 ranges: EUR/USD 1.12–1.16, USD/CAD 1.39–1.44).

| | Price ≥ $150 | You earn ≥ $150 per sale with KDP |
|---|---|---|
| **Amazon.de** | Price ≥ **€133** | **Only just.** KDP's highest allowed price is €250. Your royalty is 60% of the price after 7% VAT, minus printing (about €0.75 + €0.012 per page). That gives about **€134–136 (≈ $151–154)** for a black-ink paperback of 300–500 pages. |
| **Amazon.ca** | Price ≥ **CA$213** | **No.** KDP's highest allowed price is CA$350. 60% minus printing ≈ CA$200 ≈ **$141**. |

Without KDP: you publish under your own ISBN, print with a printer and sell through your own Amazon seller account (Seller Central / FBA). Amazon then sets no maximum price. This route is also the only one that can produce multi-volume sets or books over 828 pages, which KDP cannot print. Amazon takes a 15% referral fee plus a closing fee and FBA fees.

## 2. What the data shows

**Self-published books priced at $150+ almost never sell.** On Amazon.ca, the search for "Independently published" books priced CA$200–1,500 returned 127 books. **116 of them have 0 ratings; only 5 have 10 or more.** Most are 2026 titles such as "Pediatrics Made Clear 2027", "ICU Nursing Procedures", "Neonatology Decision Manual 2027" and "AI Affiliate Marketing". This is a flood of mass-produced listings that don't sell, and competing with it is pointless.

**Many "$150+" listings are reseller mark-ups.** Examples: *Under the Dome* at CA$475 while the Kindle edition is CA$11.99, and old mass-market paperbacks at CA$300–1,350. Their ratings come from the cheap edition's sales, not from anyone buying at $150. `shortlist.csv` flags these as `reseller_markup_suspected`.

**Real books that sell at this price fall into six types:**

| Type | Amazon.de examples | Amazon.ca examples | Can you produce it? |
|---|---|---|---|
| Box sets of famous series | Harry Potter in a slipcase, Tintin, One Piece, Dragon Ball | One Piece Box Set 5 (BSR 2,094), JJK (3,415), D&D gift set (5,249) | **No.** You'd need the rights. |
| **Exam / learning bundles** | MedGurus TMSnat Komplettpaket €199.90 (**BSR 12,972 within 9 days of release**, small publisher), I care LernPaket €168, Prometheus LernPaket €185, Endspurt Vorklinik €210, Notfallsanitäter Lernpaket €131 | Kaplan MCAT 7-Book CA$289 (BSR 4,922, 266 ratings) | **Yes, with an expert.** Small publishers already win here. |
| **Expert manual (author brand)** | Chase Hughes, *Behavior Operations Manual* €181 (450 ratings) | same book CA$252 (452 ratings) | **Yes, with a credible author.** It's an 800-page manual from his own small press (Evergreen Press), list price about $198. |
| Clinical / medical reference | Praxis der Intensivmedizin, Kanski Ophthalmologie, Dermatologie | DSM-5-TR (4,000 ratings), Tintinalli, Harrison's | Hard. Big publishers dominate. |
| Law / tax reference | Grüneberg BGB Chat-Book, Formularbuch Gesellschaftsrecht, HOAI-Kommentar, Lexikon Lohnbüro | — | Very hard. Beck, Otto Schmidt and similar publishers dominate. |
| Art / photo / luxury editions | Taschen Leonardo, Listri Gardens, Silmarillion Deluxe | Helmut Newton SUMO, Bosch Complete Works | Very hard. You'd need rights and expensive production. |

## 3. Amazon.de vs Amazon.ca

- **Amazon.de** is the better marketplace for this goal. It's the only one where a KDP book can reach $150 earned per sale. It has a clear category of German "LernPaket" / exam-prep bundles priced €130–210, and a small independent publisher (MedGurus) is ranked #12,972 among all books there. Germany's fixed book-price law means the price you set holds everywhere, so there's no price war.
- **Amazon.ca** has more $150+ listings, but it's crowded with mass-produced self-published books that don't sell and with reseller mark-ups. Self-published attempts at Canadian licensing-exam prep exist (CCFP, MCCQE, CIRE, ExAC), but they have 0–5 ratings, so demand is unproven. Through KDP you cannot earn $150 per sale there.

## 4. Recommendation

The pattern that fits "$150 price and $150 earnings" best is an **exam / licensing preparation bundle in German for Amazon.de**:
- a niche where the stakes are high and every year brings new buyers (medical school admission, nursing, paramedic, professional licensing exams)
- a priced bundle (book + question bank + simulation or online access)
- written with, or by, a credentialed expert

The user has no expertise of their own, so the realistic model is **publisher + expert co-author**.

## 5. Limits of this research

- Amazon blocked automated crawling partway through. Amazon.ca's block page pointed automated users to Amazon's official APIs. Crawling was stopped, not worked around.
  - Missing on Amazon.de: Medizin, Recht, Schule & Lernen, Naturwissenschaften, the remaining categories, English-language books and the self-published search.
- BSR is known for only about 7 books. Demand elsewhere is inferred from the book's position in best-seller order plus its rating count, which is a **snapshot, not a sales history**.
- "Surely sells" needs BSR history. The next step is a Keepa API key, which gives 90-day sales-rank drops per ASIN legitimately.

Sources: KDP help pages ([list price](https://kdp.amazon.com/en_US/help/topic/G201834330), [printing cost](https://kdp.amazon.com/en_US/help/topic/G201834340), [royalties](https://kdp.amazon.com/en_US/help/topic/G201834350)); exchange rates ([Wise](https://wise.com/us/currency-converter/eur-to-usd-rate), [exchange-rates.org](https://www.exchange-rates.org/Rate/USD/CAD)); [ThriftBooks: Behavior Operations Manual](https://www.thriftbooks.com/w/behavior-operations-manual/37442437); [Readings](https://readings.com.au/product/9781735141640/the-behavior-operations-manual--chase-hughes--2024--9781735141640); MedGurus listings ([lehmanns.ch](https://www.lehmanns.ch/media/90976580), [Galaxus](https://www.galaxus.ch/en/s18/product/tms-ems-vorbereitung-2024-komplettpaket-e-learning-und-kompendium-mit-leitfaden-t-german-alexander-h-35210167)).
