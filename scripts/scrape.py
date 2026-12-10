#!/usr/bin/env python3
"""Crawl Amazon.de / Amazon.ca book searches for high-priced titles and
collect product details (BSR, publisher, pages, price, reviews).

Usage: python3 scripts/scrape.py de|ca  [--pages N] [--kdp-pages N]
Raw HTML is cached in $CACHE (default: ./cache) so the crawl can resume.
Output: data/<market>_products.jsonl
"""
import json, os, random, re, subprocess, sys, time, argparse
from urllib.parse import quote
from bs4 import BeautifulSoup

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

MARKETS = {
    "de": dict(host="www.amazon.de", cookie="i18n-prefs=EUR; lc-acbde=de_DE",
               lang="de-DE,de;q=0.9", cur="€",
               # (search index, root node) pairs: German books + English books
               stores=[("stripbooks", "186606"), ("english-books", "52044011")],
               price_min=130, price_max=1000),
    "ca": dict(host="www.amazon.ca", cookie="i18n-prefs=CAD; lc-acbca=en_CA",
               lang="en-CA,en;q=0.9", cur="$",
               stores=[("stripbooks", "916520")],
               price_min=200, price_max=1500),
}

CACHE = os.environ.get("CACHE", "cache")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def fetch(m, path, key):
    """GET https://host/path with caching, throttling and CAPTCHA backoff."""
    os.makedirs(os.path.join(CACHE, m["code"]), exist_ok=True)
    fn = os.path.join(CACHE, m["code"], key + ".html")
    if os.path.exists(fn) and os.path.getsize(fn) > 5000:
        return open(fn, encoding="utf-8", errors="ignore").read()
    url = f"https://{m['host']}{path}"
    for attempt in range(5):
        time.sleep(random.uniform(2.0, 4.0))
        r = subprocess.run(["curl", "-s", "--compressed", "--max-time", "40",
                            "-A", UA, "-H", f"Accept-Language: {m['lang']}",
                            "-b", m["cookie"], "-w", "\n%{http_code}", url],
                           capture_output=True, text=True, errors="ignore")
        body, _, code = r.stdout.rpartition("\n")
        blocked = ("captcha" in body.lower()[:20000] and "validateCaptcha" in body) \
            or code in ("503", "429") or len(body) < 5000
        if code == "404":
            return ""
        if not blocked and code == "200":
            open(fn, "w", encoding="utf-8").write(body)
            return body
        wait = 60 * (attempt + 1)
        log(f"blocked/err code={code} len={len(body)} -> sleeping {wait}s ({key})")
        time.sleep(wait)
    log("giving up on", key)
    return ""


def search_url(index, rh, page):
    return f"/s?i={index}&rh={quote(rh, safe='')}&s=exact-aware-popularity-rank&page={page}"


def parse_search(html):
    s = BeautifulSoup(html, "html.parser")
    out = []
    for it in s.select('div[data-component-type="s-search-result"]'):
        a = it.get("data-asin")
        if a and len(a) == 10:
            out.append(a)
    cats = []
    for a in s.select("#departments a"):
        href = a.get("href") or ""
        mm = re.search(r"rh=([^&]+)", href)
        if mm:
            cats.append((a.get_text(strip=True), mm.group(1)))
    pages = [p.get_text(strip=True) for p in s.select(".s-pagination-item")]
    last = max([int(p) for p in pages if p.isdigit()] or [1])
    return out, cats, last


def num(t):
    t = t.replace("\xa0", " ")
    mm = re.search(r"(\d[\d.,]*)", t)
    if not mm:
        return None
    v = mm.group(1)
    if "," in v and (v.rfind(",") > v.rfind(".")):  # German format 1.234,56
        v = v.replace(".", "").replace(",", ".")
    else:
        v = v.replace(",", "")
    try:
        return float(v)
    except ValueError:
        return None


def parse_product(html, m):
    s = BeautifulSoup(html, "html.parser")
    d = {}
    t = s.select_one("#productTitle")
    d["title"] = t.get_text(" ", strip=True) if t else None
    sub = s.select_one("#productSubtitle")
    by = s.select_one("#bylineInfo")
    byt = by.get_text(" ", strip=True) if by else ""
    d["byline"] = byt[:200]
    fm = re.search(r"(?:Format|Formato)\s*:\s*(.+)$", byt)
    d["format"] = fm.group(1).strip() if fm else (sub.get_text(" ", strip=True) if sub else None)
    # price: buy box first, then selected format swatch
    price = None
    for sel in ["#corePriceDisplay_desktop_feature_div .a-offscreen",
                "#corePrice_feature_div .a-offscreen",
                "#tmmSwatches .a-button-selected .a-color-price",
                "#tmmSwatches .a-button-selected .slot-price",
                "#price", "#tp_price_block_total_price_ww .a-offscreen"]:
        e = s.select_one(sel)
        if e and m["cur"] in e.get_text():
            price = num(e.get_text())
            if price:
                break
    d["price"] = price
    # all formats with prices
    fmts = {}
    for sw in s.select("#tmmSwatches li, #tmmSwatches .swatchElement"):
        txt = sw.get_text(" ", strip=True)
        mm = re.match(r"([A-Za-zÄÖÜäöüß \-]+?)\s+([\d.,]+\s*€|\$[\d.,]+|[\d.,]+\s*\$)", txt)
        if mm:
            fmts[mm.group(1).strip()] = num(mm.group(2))
    d["formats"] = fmts
    det = {}
    for li in s.select("#detailBullets_feature_div li, #productDetails_detailBullets_sections1 tr"):
        txt = li.get_text(" ", strip=True).replace("‏", "").replace("‎", "")
        if ":" in txt:
            k, v = txt.split(":", 1)
            det[re.sub(r"\s+", " ", k).strip()] = re.sub(r"\s+", " ", v).strip()
    for e in s.select('[id^="rpi-attribute-book_details"]'):
        lab = e.select_one(".rpi-attribute-label")
        val = e.select_one(".rpi-attribute-value")
        if lab and val:
            det.setdefault(lab.get_text(" ", strip=True), val.get_text(" ", strip=True))
    pick = lambda *ks: next((det[k] for k in det for kk in ks if k.lower().startswith(kk.lower())), None)
    d["publisher"] = pick("Herausgeber", "Verlag", "Publisher")
    d["pub_date"] = pick("Erscheinungstermin", "Publication date")
    d["language"] = pick("Sprache", "Language")
    pg = pick("Seitenzahl", "Print length", "Taschenbuch", "Gebundene Ausgabe", "Paperback", "Hardcover", "Spiralbindung", "Spiral-bound")
    d["pages"] = int(num(pg)) if pg and num(pg) else None
    d["dimensions"] = pick("Abmessungen", "Dimensions")
    # BSR
    full = s.get_text(" ", strip=True)
    mm = re.search(r"(?:Bestseller-Rang|Best Sellers Rank)\s*:?\s*(?:Nr\.|#)\s*([\d.,]+)\s+in\s+(?:Bücher|Books|Englische Bücher|Fremdsprachige Bücher)", full)
    d["bsr"] = int(re.sub(r"[.,]", "", mm.group(1))) if mm else None
    mm2 = re.search(r"(?:Bestseller-Rang|Best Sellers Rank)\s*:?(.{0,600}?)(?:Kundenrezensionen|Customer Reviews|Brief content|Videos|$)", full)
    d["bsr_text"] = mm2.group(1).strip()[:400] if mm2 else None
    subs = re.findall(r"(?:Nr\.|#)\s*([\d.,]+)\s+in\s+([^#(]+?)(?=\s+(?:Nr\.|#)|\s*$|\s*\()", d["bsr_text"] or "")
    d["sub_ranks"] = [(int(re.sub(r"[.,]", "", a)), b.strip()[:60]) for a, b in subs][1:6]
    # reviews
    rc = s.select_one("#acrCustomerReviewText")
    d["ratings"] = int(num(rc.get_text())) if rc and num(rc.get_text()) else 0
    st = s.select_one("#acrPopover")
    d["stars"] = num(st.get("title", "")) if st else None
    seller = s.select_one("#sellerProfileTriggerId")
    mi = s.select_one("#merchantInfoFeature_feature_div")
    d["seller"] = seller.get_text(strip=True) if seller else (mi.get_text(" ", strip=True)[:80] if mi else None)
    av = s.select_one("#availability")
    d["availability"] = av.get_text(" ", strip=True)[:80] if av else None
    d["isbn13"] = pick("ISBN-13")
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("market")
    ap.add_argument("--pages", type=int, default=3)       # pages per category
    ap.add_argument("--kdp-pages", type=int, default=10)  # pages of "independently published"
    ap.add_argument("--kdp-only", action="store_true")
    args = ap.parse_args()
    m = dict(MARKETS[args.market]); m["code"] = args.market
    pr = f"p_36:{m['price_min']*100}-{m['price_max']*100}"
    found = {}  # asin -> list of source tags

    def add(asins, tag):
        for a in asins:
            found.setdefault(a, [])
            if tag not in found[a]:
                found[a].append(tag)

    for index, root in m["stores"]:
        rh = f"n:{root},{pr}"
        html = fetch(m, search_url(index, rh, 1), f"s_{index}_root_p1")
        asins, cats, last = parse_search(html)
        add(asins, f"{index}:ALL")
        log(index, "root last page", last, "cats", len(cats))
        for p in range(2, min(args.pages * 3, last) + 1):
            a, _, _ = parse_search(fetch(m, search_url(index, rh, p), f"s_{index}_root_p{p}"))
            add(a, f"{index}:ALL")
        if not args.kdp_only:
            for name, crh in cats:
                crh = crh.replace("%3A", ":").replace("%2C", ",")
                nid = re.findall(r"n:(\d+)", crh)[-1]
                for p in range(1, args.pages + 1):
                    h = fetch(m, search_url(index, crh, p), f"s_{index}_{nid}_p{p}")
                    a, _, last = parse_search(h)
                    add(a, f"{index}:{name}")
                    if p >= last or not a:
                        break
                log(index, name, "-> total asins", len(found))
        # self-published titles (KDP)
        for p in range(1, args.kdp_pages + 1):
            path = f"/s?k=independently+published&i={index}&rh={quote(rh, safe='')}&s=exact-aware-popularity-rank&page={p}"
            a, _, last = parse_search(fetch(m, path, f"k_{index}_indep_p{p}"))
            add(a, f"{index}:KDP-search")
            if p >= last or not a:
                break
        log(index, "after KDP search total", len(found))

    os.makedirs("data", exist_ok=True)
    out = open(f"data/{args.market}_products.jsonl", "w")
    for i, (asin, tags) in enumerate(found.items()):
        html = fetch(m, f"/dp/{asin}", f"dp_{asin}")
        if not html:
            continue
        try:
            d = parse_product(html, m)
        except Exception as e:  # keep going on odd pages
            log("parse error", asin, e)
            continue
        d.update(asin=asin, market=args.market, sources=tags)
        out.write(json.dumps(d, ensure_ascii=False) + "\n")
        out.flush()
        if i % 50 == 0:
            log(f"products {i}/{len(found)}")
    log("done", len(found))


if __name__ == "__main__":
    main()
