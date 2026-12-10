#!/usr/bin/env python3
"""Score crawled books against the $150 rule and summarise niches.

Inputs : data/de_products.jsonl, data/ca_products.jsonl
Outputs: data/all_books.csv, data/niches.csv, data/summary.json
"""
import csv, json, re, statistics as st
from collections import defaultdict

# --- assumptions (edit here) -------------------------------------------------
USD_PER_EUR = 1.13          # EUR/USD ~1.12-1.16 in Oct-Nov 2026
CAD_PER_USD = 1.42          # USD/CAD ~1.39-1.44 in Nov 2026
TARGET_USD = 150.0
DE_VAT = 0.07               # German VAT on books (KDP royalty is on VAT-exclusive price)
KDP_RATE = 0.60
KDP_MAX = {"de": 250.0, "ca": 350.0}
KDP_MAX_PAGES = 828         # longest black-ink paperback KDP prints
# black-ink paperback printing cost estimates (fixed, per page)
PRINT = {"de": (0.75, 0.012), "ca": (1.30, 0.017)}
# BSR demand tiers (rule of thumb, snapshot only) -> label
TIERS = {"de": [(20000, "A strong (likely daily)"), (100000, "B steady (several/week)"),
                (300000, "C slow (few/month)"), (10**9, "D weak")],
         "ca": [(10000, "A strong (likely daily)"), (50000, "B steady (several/week)"),
                (150000, "C slow (few/month)"), (10**9, "D weak")]}
KDP_PUB = re.compile(r"independently published|unabhängig veröffentlicht|independent publishing", re.I)
SET_RE = re.compile(r"box ?set|schuber|komplett|gesamtausgabe|\bset\b|paket|bundle|volumes? \d+ ?[-–] ?\d+|band \d+ ?[-–] ?\d+|\d+[- ]book|\d+ bücher|collection", re.I)
THEMES = [
    ("Exam / test prep", r"mcat|tms|test ?prep|prüfung|exam|nclex|usmle|lsat|bar exam|cpa|cfa|vorbereitung|review|ham-nat|medat"),
    ("Law / Kommentar", r"kommentar|gesetz|recht|law|legal|bgb|hgb|stgb"),
    ("Medical / health", r"medizin|medical|anatom|clinical|klinik|pflege|nursing|surgery|chirurg|pharma|dental|zahn"),
    ("Manga / comics box", r"manga|one piece|naruto|comic|graphic novel|tim und struppi|asterix|dragon ball|attack on titan"),
    ("Fiction box set", r"harry potter|saga|trilog|roman|novel|tolkien|fantasy"),
    ("Games / RPG", r"dungeons|d&d|rpg|warhammer|pathfinder|rulebook"),
    ("Art / photo / catalogue", r"catalogue raisonn|werkverzeichnis|photograph|fotograf|art of|kunst|taschen|architect"),
    ("Tech / engineering", r"engineer|ingenieur|programm|software|technik|elektro|math|physik|chemie|statistik|machine"),
    ("Calendar / planner", r"kalender|calendar|planner|planer"),
    ("Children", r"kinder|children|baby|bilderbuch"),
]


def tier(m, bsr):
    if not bsr:
        return "E no rank"
    for lim, lab in TIERS[m]:
        if bsr <= lim:
            return lab


def theme(title, cats):
    t = f"{title} {cats}".lower()
    for name, rx in THEMES:
        if re.search(rx, t):
            return name
    return "Other"


def to_usd(m, p):
    if p is None:
        return None
    return p * USD_PER_EUR if m == "de" else p / CAD_PER_USD


def kdp_royalty_local(m, price, pages):
    fx, pp = PRINT[m]
    pages = pages or 300
    pc = fx + pp * min(pages, KDP_MAX_PAGES)
    net = price / (1 + DE_VAT) if m == "de" else price
    return KDP_RATE * net - pc


def load():
    rows = []
    for m in ("de", "ca"):
        try:
            for line in open(f"data/{m}_products.jsonl"):
                rows.append(json.loads(line))
        except FileNotFoundError:
            pass
    return rows


def main():
    rows = load()
    out = []
    for d in rows:
        m = d["market"]
        price = d.get("price")
        usd = to_usd(m, price)
        if usd is None:
            continue
        pub = d.get("publisher") or ""
        cat = d["sub_ranks"][0][1] if d.get("sub_ranks") else ""
        # price you'd charge on KDP: capped by KDP max list price
        kdp_price = min(price, KDP_MAX[m])
        roy = kdp_royalty_local(m, kdp_price, d.get("pages"))
        roy_usd = to_usd(m, roy)
        roy_cap_usd = to_usd(m, kdp_royalty_local(m, KDP_MAX[m], d.get("pages")))
        is_set = bool(SET_RE.search(d.get("title") or ""))
        out.append(dict(
            market=m, asin=d["asin"], title=(d.get("title") or "")[:140],
            format=d.get("format"), price_local=price, price_usd=round(usd, 2),
            meets_150_price=usd >= TARGET_USD,
            bsr=d.get("bsr"), demand=tier(m, d.get("bsr")),
            top_category=cat, theme=theme(d.get("title") or "", cat),
            publisher=pub, kdp=bool(KDP_PUB.search(pub)), box_set=is_set,
            pages=d.get("pages"), kdp_printable=(d.get("pages") or 0) <= KDP_MAX_PAGES and not is_set,
            pub_date=d.get("pub_date"), language=d.get("language"),
            ratings=d.get("ratings") or 0, stars=d.get("stars"), seller=d.get("seller"),
            kdp_royalty_usd_at_this_price=round(roy_usd, 2),
            kdp_royalty_usd_at_cap=round(roy_cap_usd, 2),
            royalty_150_possible=roy_cap_usd >= TARGET_USD,
            sources="; ".join(d.get("sources", [])),
            url=f"https://www.amazon.{m}/dp/{d['asin']}",
        ))
    out.sort(key=lambda r: (r["market"], r["bsr"] or 10**9))
    cols = list(out[0].keys()) if out else []
    with open("data/all_books.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(out)

    # niche summary: only books that pass the price rule
    g = defaultdict(list)
    for r in out:
        if r["meets_150_price"] and r["bsr"]:
            g[(r["market"], r["top_category"] or "(none)")].append(r)
    niches = []
    for (m, cat), rs in g.items():
        b = sorted(x["bsr"] for x in rs)
        good = [x for x in rs if x["demand"][0] in "AB"]
        niches.append(dict(
            market=m, category=cat, books=len(rs), selling_AB=len(good),
            best_bsr=b[0], median_bsr=int(st.median(b)),
            kdp_books=sum(x["kdp"] for x in rs),
            kdp_selling_AB=sum(x["kdp"] for x in good),
            median_ratings=int(st.median([x["ratings"] for x in rs])),
            box_sets=sum(x["box_set"] for x in rs),
            median_price_usd=round(st.median([x["price_usd"] for x in rs]), 0),
            example=rs[0]["title"][:80] if rs else "",
        ))
    niches.sort(key=lambda n: (n["market"], -n["selling_AB"], n["median_bsr"]))
    if niches:
        with open("data/niches.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(niches[0].keys())); w.writeheader(); w.writerows(niches)

    # headline numbers
    summ = {}
    for m in ("de", "ca"):
        rs = [r for r in out if r["market"] == m]
        p = [r for r in rs if r["meets_150_price"]]
        sell = [r for r in p if r["demand"][0] in "AB"]
        summ[m] = dict(
            crawled=len(rs), at_or_above_150=len(p), selling_AB=len(sell),
            kdp_at_150=sum(r["kdp"] for r in p),
            kdp_selling_AB=sum(r["kdp"] for r in sell),
            box_sets_selling_AB=sum(r["box_set"] for r in sell),
            themes_selling_AB={t: sum(1 for r in sell if r["theme"] == t) for t in sorted({r["theme"] for r in sell})},
        )
    json.dump(summ, open("data/summary.json", "w"), indent=2, ensure_ascii=False)
    print(json.dumps(summ, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
