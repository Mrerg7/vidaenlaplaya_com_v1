#!/usr/bin/env python3
"""Pre-deploy audit for vidaenlaplaya.com. Run after astro build: python3 scripts/audit.py"""
import html
import json
import os
import re
import sys
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, "..", "dist")
D = "vidaenlaplaya.com"
OG = f"https://{D}/og-vidaenlaplaya-com.jpg"
MAIL = f"mailto:sales@desertrich.com?subject=Offer%3A%20{D}"
FAIL = []


def fail(msg):
    FAIL.append(msg)


REQ = [
    "Serious offers considered",
    'href="' + MAIL + '"',
    "illustrative concept preview",
    "not an operating business",
    "offers no services",
    "unaffiliated with",
    "domain-only sale",
    "real estate advice",
    "an escrow provider chosen by buyer and seller",
    f"© 2026 {D}. All rights reserved.",
]

NAMES = [
    "vacationrentals.com", "voice.com", "hotels.com", "vacation.rentals",
    "homeaway", r"\bsec filing\b", r"\bsec filings\b",
    "escrow partners", "licensed escrow",
    r"\beric\b", "gutierrez", "desert rich", "lexington", "lorem ipsum",
    "cloudflare", "astro themes", "imagedelivery.net", "fonts.googleapis.com", "fonts.gstatic.com",
    "realtor", r"\bnar\b",
]

BANNED = [
    (r"<form\b", "form element"),
    (r"escrow\.com|secure escrow", "Escrow.com / secure escrow"),
    (r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b", "phone number"),
    (r"\b\d{3,5} [a-z ]{2,30} (street|st\.|avenue|ave\.|boulevard|blvd|road|rd\.|drive|dr\.|lane|ln\.)\b", "street address"),
    ("|".join(NAMES), "third-party mark/person/firm or external asset"),
    (r"\binvest|\broi\b|\breturns?\b|\byield|\bprofit|\bappreciat|\bequity\b|\bbudget|\bwealth\b|value growth|price prediction|multi-billion|\bvaluation\b|resale potential", "investment/returns/valuation language"),
    (r"buy now|make (an )?offer|submit (an|your) offer|add to cart|checkout|order now|shop now|download now|email the agent|contact the agent|contact agent|listing agent|\bbroker\b", "purchase or agent CTA"),
    (r"five[- ]star|certified|award[- ]winning|award|\b#1\b|top[- ]rated|best in\b|testimonial|accredited|social proof", "rating/award/certification/social-proof language"),
    (r"\$|\b\d{1,3}[,.]\d{3}\b|\b\d[\d,.]*\s*(k|m|million|billion|thousand)\b|\busd\b|75,?000|195,?000|100,?000|2,?500|asking\s*\$|asking price|listed at|five-figure|six-figure|seven-figure|four figures", "dollar figure, price, or invented figure"),
    (r"people viewing|viewing now|buyers viewing|viewed this domain|one-of-one|first refusal|response within 24|24-hour response|serious buyers only|serious inquiries only|command a premium", "old landing-page urgency leftovers"),
]


class Vis(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.skip = 0
        self.stack = []

    def handle_starttag(self, tag, attrs):
        if tag in self.VOID:
            return
        ex = tag in ("script", "style") or "data-exempt" in dict(attrs)
        self.stack.append(ex)
        if ex:
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in self.VOID or not self.stack:
            return
        if self.stack.pop():
            self.skip -= 1

    def handle_data(self, d):
        if self.skip == 0:
            self.out.append(d)


def visible(src):
    v = Vis()
    v.feed(src)
    return re.sub(r"\s+", " ", " ".join(v.out))


def metas(src):
    return " | ".join(
        re.findall(r'<meta [^>]*content="([^"]*)"', src)
        + re.findall(r"<title>([\s\S]*?)</title>", src)
    )


pages = []
for root, _, files in os.walk(DIST):
    for f in files:
        if f.endswith(".html"):
            pages.append(os.path.join(root, f))

rel = lambda p: os.path.relpath(p, DIST)
if len(pages) < 7:
    fail(f"expected at least 7 html pages, found {len(pages)}")


def exists_internal(href):
    path = href.split("#")[0].split("?")[0]
    if not path or path == "/":
        return os.path.exists(os.path.join(DIST, "index.html"))
    p = os.path.join(DIST, path.lstrip("/"))
    return os.path.isfile(p) or os.path.isfile(os.path.join(p, "index.html"))


for p in pages:
    src = open(p, encoding="utf-8").read()
    text = html.unescape(src)
    r = rel(p)
    for s in REQ:
        if s not in src and s not in text:
            fail(f"{r}: missing required '{s}'")
    vis = html.unescape(visible(src))
    hay = (vis + " | " + metas(src)).lower().replace(D, " ")
    for pat, why in BANNED:
        h = src.lower() if pat.startswith("<form") else hay
        m = re.search(pat, h)
        if m:
            fail(f"{r}: banned {why} ({m.group(0)!r})")
    for href in re.findall(r'<a [^>]*href="([^"]+)"', src):
        if href.startswith("/") or href.startswith("#"):
            continue
        if href == MAIL:
            continue
        fail(f"{r}: outside link not allowed ({href})")
    for u in re.findall(r'(?:src|href)="(https?://[^"]+)"', src):
        if not u.startswith(f"https://{D}/"):
            fail(f"{r}: external resource {u}")
    if not re.search(r'<meta property="og:image" content="' + re.escape(OG) + '"', src):
        fail(f"{r}: og:image missing/not absolute")
    if f'name="twitter:image" content="{OG}"' not in src:
        fail(f"{r}: twitter:image missing")
    ok = False
    for ld in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>([\s\S]*?)<\/script>', src):
        try:
            d = json.loads(ld)
            nodes = d.get("@graph", [d]) if isinstance(d, dict) else []
            for node in nodes:
                o = node.get("offers", {}) if isinstance(node, dict) else {}
                if node.get("@type") == "Product" and o.get("@type") == "Offer" and "price" not in o and "priceCurrency" not in o:
                    ok = True
            if re.search(r'"price(Currency)?"\s*:|\$|Desert Rich|MonetaryAmount|Escrow\.com|75000|195000', ld, re.I):
                fail(f"{r}: JSON-LD carries a price, $, or banned org")
        except Exception as e:
            fail(f"{r}: bad JSON-LD {e}")
    if not ok:
        fail(f"{r}: Product/Offer JSON-LD missing")
    if f'<link rel="canonical" href="https://{D}/' not in src:
        fail(f"{r}: canonical missing")
    for href in re.findall(r'href="(/[^"]*)"', src):
        if not exists_internal(href):
            fail(f"{r}: broken internal link {href}")
    for s_ in re.findall(r'src="(/[^"]*)"', src):
        if not os.path.isfile(os.path.join(DIST, s_.lstrip("/").split("?")[0])):
            fail(f"{r}: missing asset {s_}")


def page(path):
    fp = os.path.join(DIST, path)
    return open(fp, encoding="utf-8").read() if os.path.exists(fp) else ""


home = page("index.html")
for asset in ["/media/hero-480.webp", "/media/hero-640.webp", "/media/hero-768.webp", "/media/hero-1200.webp"]:
    if asset not in home:
        fail(f"home: preserved hero image {asset} missing")

jsall = ""
for root, _, fs in os.walk(DIST):
    for f in fs:
        if f.endswith((".js", ".html", ".css")):
            jsall += open(os.path.join(root, f), encoding="utf-8", errors="ignore").read()
if re.search(r"localStorage|sessionStorage|document\.cookie|indexedDB", jsall):
    fail("storage API used")
if re.search(r"imagedelivery\.net|fonts\.googleapis\.com|fonts\.gstatic\.com|cloudflareinsights\.com", jsall):
    fail("external font, analytics, or imagedelivery.net URL still present in dist")

for f in [
    "index.html", "404.html", "robots.txt", "sitemap-index.xml", "_headers", "_redirects",
    "og-vidaenlaplaya-com.jpg", "favicon.svg", "llms.txt", "site.webmanifest",
    "media/hero-480.webp", "media/hero-640.webp", "media/hero-768.webp", "media/hero-1200.webp",
    "acquire/index.html", "legal/index.html", "insights/index.html",
    "insights/coastal-lifestyle-domains/index.html",
    "insights/how-premium-domains-are-valued/index.html",
    "insights/how-to-buy-a-domain-with-escrow/index.html",
    "fonts/playfair-display-var-latin.woff2", "fonts/playfair-display-italic-var-latin.woff2",
    "fonts/inter-latin.woff2", "fonts/inter-latin-ext.woff2",
]:
    if not os.path.exists(os.path.join(DIST, f)):
        fail(f"missing dist/{f}")

hdr = page("_headers")
for s in [
    "X-Frame-Options: DENY",
    "X-Content-Type-Options: nosniff",
    "Referrer-Policy: strict-origin-when-cross-origin",
    "Content-Security-Policy:",
]:
    if s not in hdr:
        fail(f"_headers missing {s}")
if "preload" in hdr.lower():
    fail("_headers must not set HSTS preload")

if f"Sitemap: https://{D}/sitemap-index.xml" not in page("robots.txt"):
    fail("robots.txt sitemap line missing")

for root, _, fs in os.walk(DIST):
    for f in fs:
        if f.endswith((".txt", ".xml", ".json", ".webmanifest")):
            t = open(os.path.join(root, f), encoding="utf-8", errors="ignore").read()
            if re.search(r"\$\s?\d|Asking|75,?000|195,?000|100,?000|2,?500|Escrow\.com", t, re.I):
                fail(f"{os.path.relpath(os.path.join(root, f), DIST)}: banned price or escrow text")

print(f"Audited {len(pages)} pages")
if FAIL:
    for f in FAIL:
        print("FAIL:", f)
    print(f"{len(FAIL)} failure(s)")
    sys.exit(1)
print("0 failures")
