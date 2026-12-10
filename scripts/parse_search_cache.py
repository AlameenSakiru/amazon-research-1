#!/usr/bin/env python3
"""Build a dataset from the cached Amazon search pages (bestseller-sorted).

Amazon blocked product-page crawling, but every saved search page is sorted by
sales rank within its category and price band, so a book's position there is a
relative demand signal. Ratings count is a lifetime-demand proxy.

Usage: CACHE=/path/to/cache python3 scripts/parse_search_cache.py
Output: data/search_books.csv  (one row per book per category it appeared in)
"""
import csv, glob, os, re
from bs4 import BeautifulSoup

CACHE = os.environ.get("CACHE", "cache")
USD_PER_EUR, CAD_PER_USD = 1.13, 1.42


def num(t, de):
    t = t.replace("\xa0", " ")
    m = re.search(r"\d[\d.,]*", t)
    if not m:
        return None
    v = m.group(0)
    v = v.replace(".", "").replace(",", ".") if de else v.replace(",", "")
    try:
        return float(v)
    except ValueError:
        return None


def ratings(t, de):
    t = t.strip("() ").replace("\xa0", "")
    mult = 1000 if t.upper().endswith(("K", "TSD.")) else 1
    t = re.sub(r"(?i)k|tsd\.", "", t)
    v = num(t, de) if not (de and mult > 1) else num(t.replace(",", "."), False)
    if v is None and mult > 1:
        v = num(t.replace(",", "."), False)
    return int(v * mult) if v else 0


def category_names(market):
    names = {}
    for f in glob.glob(f"{CACHE}/{market}/s_*_root_p1.html"):
        s = BeautifulSoup(open(f, encoding="utf-8", errors="ignore"), "html.parser")
        for a in s.select("#departments a"):
            ids = re.findall(r"n%3A(\d+)", a.get("href") or "")
            if ids:
                names[ids[-1]] = a.get_text(strip=True)
    return names


def main():
    rows = []
    for market in ("de", "ca"):
        de = market == "de"
        names = category_names(market)
        for f in sorted(glob.glob(f"{CACHE}/{market}/[sk]_*.html")):
            key = os.path.basename(f)[:-5]
            m = re.match(r"([sk])_([a-z-]+)_(\w+?)_p(\d+)$", key)
            if not m:
                continue
            kind, index, node, page = m.group(1), m.group(2), m.group(3), int(m.group(4))
            if kind == "k":
                cat = "SELF-PUBLISHED search"
            elif node == "root":
                cat = "ALL BOOKS"
            else:
                cat = names.get(node, node)
            s = BeautifulSoup(open(f, encoding="utf-8", errors="ignore"), "html.parser")
            items = s.select('div[data-component-type="s-search-result"]')
            for i, it in enumerate(items):
                asin = it.get("data-asin")
                if not asin:
                    continue
                h2 = it.select_one("h2")
                title = h2.get_text(" ", strip=True) if h2 else ""
                author = " ".join(a.get_text(strip=True) for a in it.select(".a-row .a-size-base.s-underline-text")[:2])
                date = it.select_one(".a-color-secondary.a-text-normal")
                st = it.select_one(".a-icon-alt")
                rc = it.select_one(".s-underline-text.a-size-mini, span.a-size-base.s-underline-text")
                fmts = [a.get_text(strip=True) for a in it.select("a.a-text-bold")]
                prices = [num(p.get_text(), de) for p in it.select(".a-price:not(.a-text-price) .a-offscreen")]
                prices = [p for p in prices if p]
                offers = it.find(string=re.compile(r"(used & new|Angebote|neu und gebraucht)"))
                sponsored = bool(it.find(string=re.compile(r"^(Sponsored|Gesponsert)$")))
                p0 = prices[0] if prices else None
                usd = None if p0 is None else (p0 * USD_PER_EUR if de else p0 / CAD_PER_USD)
                rows.append(dict(
                    market=market, store=index, category=cat, page=page,
                    position=(page - 1) * len(items) + i + 1, asin=asin, title=title[:160],
                    author=author[:80], date=date.get_text(strip=True) if date else "",
                    stars=num(st.get_text(), de) if st else None,
                    ratings=ratings(rc.get_text(), de) if rc else 0,
                    format=fmts[0] if fmts else "", price_local=p0,
                    price_usd=round(usd, 2) if usd else None,
                    all_formats=" | ".join(f"{a}:{b}" for a, b in zip(fmts, prices)),
                    offers=offers.strip() if offers else "", sponsored=sponsored,
                    url=f"https://www.amazon.{market}/dp/{asin}",
                ))
    os.makedirs("data", exist_ok=True)
    with open("data/search_books.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(len(rows), "rows;", len({(r['market'], r['asin']) for r in rows}), "unique books")


if __name__ == "__main__":
    main()
