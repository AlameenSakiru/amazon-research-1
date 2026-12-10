#!/usr/bin/env python3
"""From data/search_books.csv keep books that are genuinely priced >= $150
(no cheap edition of the same listing => not a reseller mark-up) and tag the
product type. Output: data/shortlist.csv"""
import csv, re

SET = re.compile(r"box ?set|schuber|komplett|gesamtausgabe|\bset\b|paket|bundle|volumes? \d|vols?\.? \d|"
                 r"band \d+ ?[-–] ?\d+|\d+[- ]book|\d+ bücher|collection|bände|books? \d+ ?[-–]", re.I)
TYPES = [
    ("Exam / learning bundle", r"lernpaket|paket|tms|mcat|mccqe|ccfp|cire|exam|prüfung|physikum|review|test prep|study guide|notfallsan"),
    ("Box set (famous series)", SET.pattern),
    ("Clinical / medical reference", r"medizin|medical|clinical|klinik|surgery|chirurg|anatom|physiolog|psychiatr|dsm|emergency|notfall|pflege|nursing|ophthalm|dermatolog|intensiv"),
    ("Law / tax reference", r"kommentar|bgb|gesetz|recht|formularbuch|lohnbüro|law"),
    ("Technical / science textbook", r"engineer|physics|chemical|machine learning|programm|\bc#|security|automat|electric|instrument|algorithm|intelligence: a modern"),
    ("Art / photo / luxury edition", r"deluxe|illustrated|complete works|paintings|art of|photograph|taschen|gardens|museum|hokusai|newton|atlas"),
    ("Expert manual (author brand)", r"manual|handbook|operations"),
]


def kind(title):
    for name, rx in TYPES:
        if re.search(rx, title, re.I):
            return name
    return "Other"


rows, seen = [], set()
for x in csv.DictReader(open("data/search_books.csv")):
    if not x["price_usd"] or float(x["price_usd"]) < 150:
        continue
    k = (x["market"], x["asin"])
    if k in seen:
        continue
    seen.add(k)
    p = float(x["price_local"])
    others = [float(v) for v in re.findall(r":([\d.]+)", x["all_formats"])[1:]]
    x["reseller_markup_suspected"] = any(o < 0.35 * p for o in others) or \
        (x["format"].startswith("Mass Market") and p > 100)
    x["product_type"] = kind(x["title"])
    x["self_published_search_hit"] = x["category"] == "SELF-PUBLISHED search"
    rows.append(x)

rows.sort(key=lambda r: (r["market"], r["reseller_markup_suspected"], -int(r["ratings"])))
with open("data/shortlist.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)

# printed summary
for m in ("de", "ca"):
    g = [r for r in rows if r["market"] == m and not r["reseller_markup_suspected"]]
    print(f"\n{m}: {len(g)} genuine >=$150 listings")
    for t in sorted({r['product_type'] for r in g}):
        tr = [r for r in g if r["product_type"] == t]
        proven = sum(int(r["ratings"]) >= 50 for r in tr)
        print(f"  {t:32} n={len(tr):3}  with>=50 ratings={proven:3}")
    sp = [r for r in rows if r["market"] == m and r["self_published_search_hit"]]
    if sp:
        print(f"  self-published search hits: {len(sp)}, with >=10 ratings: {sum(int(r['ratings'])>=10 for r in sp)}, "
              f"with 0 ratings: {sum(int(r['ratings'])==0 for r in sp)}")
