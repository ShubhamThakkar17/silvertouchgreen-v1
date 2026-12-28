#!/usr/bin/env python3
"""Assemble the static site from src/ into the repository root.

Each page in src/pages/ starts with a JSON front-matter comment:

    <!--page
    { "file": "about.html", "slug": "about", "title": "...", "description": "...",
      "active": "about", "contact_num": "08", "contact_title": "...", "contact_text": "..." }
    -->

followed by the page's <main> markup, which can include {{contact}} for the shared
enquiry section. Shared head, header and footer come from src/partials/.

Usage:  python3 tools/build_site.py
Output: index.html, about.html, ... in the repository root (commit these; hosting
needs no build step).
"""
import datetime
import html
import json
import pathlib
import re
from urllib.parse import quote

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
SITE = "https://www.silvertouchgreen.com"
ORG_NAME = "Silver Touch Green RE Private Limited"

# Public company details (footer, contact section, privacy notice, JSON-LD).
ORG = {
    "email": "info@silvertouchgreen.com",
    "phone": "+91 635 775 3301",
    "street": "100 Feet Ring, Prahlad Nagar Road, Jodhpur Char Rasta",
    "locality": "Ahmedabad",
    "region": "Gujarat",
    "postcode": "380015",
    "country": "IN",
    "cin": "U26109GJ2026PTC185331",
    "gstin": "24ABVCS4373D1Z1",
    # WhatsApp click-to-chat uses "phone"; this line is filled in for the visitor
    "whatsapp_message": "Hello Silver Touch Green RE, I would like to discuss an energy project.",
    # Opening line for pages with "whatsapp": "home" in their front matter (residential page)
    "whatsapp_message_home": "નમસ્તે Silver Touch Green RE, મારે ઘર માટે રૂફટોપ સોલાર વિશે જાણવું છે. / Hello, I would like to know about rooftop solar for my home.",
}

# Residential rooftop solar (PM Surya Ghar: Muft Bijli Yojana + Gujarat's additional
# support). Every figure on residential-rooftop-solar.html comes from here.
# STILL TO BE CONFIRMED before launch: subsidy amounts, last date and units per month.
RESIDENTIAL = {
    "small_kw": "2.18",              # Gujarat's additional support applies up to this size
    "subsidy_small_open": 97290,     # up to 2.18 kW, OPEN category (Rs)
    "subsidy_small_scst": 102695,    # up to 2.18 kW, SC/ST category (Rs)
    "subsidy_3kw": 78000,            # 3 kW and above (Rs)
    "subsidy_hero": 102000,          # rounded "up to" figure for the hero chip (Nisharg, 11 Dec)
    "last_date_en": "31 March 2027",
    "last_date_gu": "31 માર્ચ 2027",
    # Indicative generation in Gujarat, units (kWh) per month
    "units_small": 260,
    "units_3kw": 360,
    "units_5kw": 600,
}


def inr(n):
    """Indian digit grouping: 102695 -> 1,02,695"""
    s = str(int(n))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return ",".join(groups + [tail])


def residential_values():
    r = RESIDENTIAL
    return {
        "res_kw_small": r["small_kw"],
        "res_sub_open": "&#8377;" + inr(r["subsidy_small_open"]),
        "res_sub_scst": "&#8377;" + inr(r["subsidy_small_scst"]),
        "res_sub_3kw": "&#8377;" + inr(r["subsidy_3kw"]),
        "res_sub_hero": "&#8377;" + inr(r["subsidy_hero"]),
        "res_sub_max": "&#8377;" + inr(max(r["subsidy_small_open"], r["subsidy_small_scst"], r["subsidy_3kw"])),
        "res_last_date_en": esc(r["last_date_en"]),
        "res_last_date_gu": esc(r["last_date_gu"]),
        "res_units_small": str(r["units_small"]),
        "res_units_3kw": str(r["units_3kw"]),
        "res_units_5kw": str(r["units_5kw"]),
    }

# Brand tagline: home hero pill, footer (with Gujarati), footer bar, home meta
# description and the Organization JSON-LD slogan. "lead" + "accent" make the
# line; the accent words are highlighted. The share image (tools/og/og.html ->
# assets/img/og-image.jpg) is a picture: change it there and re-render it with
# node tools/render_og.js.
TAGLINE = {
    "lead": "Power in",
    "accent": "every hand.",
    "gujarati": "દરેક હાથમાં ઊર્જા",
}
TAGLINE_TEXT = f'{TAGLINE["lead"]} {TAGLINE["accent"]}'

# Social profiles: footer and contact section icons, Organization JSON-LD sameAs,
# and twitter:site. Icons are drawn on a 24x24 grid in currentColor.
SOCIAL = [
    ("X", "@silvertouchre", "https://x.com/silvertouchre",
     '<path fill="currentColor" d="M18.9 1.15h3.68l-8.04 9.19L24 22.85h-7.41l-5.8-7.58-6.64 7.58H.47l8.6-9.83L0 1.15h7.59l5.24 6.93Zm-1.29 19.5h2.04L6.49 3.24H4.3Z" />'),
    ("Facebook", "silvertouchgreen", "https://www.facebook.com/silvertouchgreen",
     '<path fill="currentColor" d="M9.1 23.69v-7.98H6.63v-3.67H9.1v-1.58c0-4.09 1.85-5.98 5.86-5.98.76 0 2.07.15 2.61.3v3.32c-.28-.03-.78-.05-1.39-.05-1.97 0-2.73.75-2.73 2.69v1.3h3.92l-.67 3.67h-3.25v8.25C19.4 23.24 24 18.18 24 12.04 24 5.42 18.63.04 12 .04S0 5.42 0 12.04c0 5.63 3.87 10.35 9.1 11.65Z" />'),
    ("Instagram", "silvertouchgreen", "https://www.instagram.com/silvertouchgreen/",
     '<g fill="none" stroke="currentColor" stroke-width="2"><rect x="2.5" y="2.5" width="19" height="19" rx="5.5" /><circle cx="12" cy="12" r="4.3" /></g><circle cx="17.6" cy="6.4" r="1.3" fill="currentColor" />'),
    ("LinkedIn", "Silver Touch Green RE", "https://www.linkedin.com/company/silver-touch-green-re",
     '<path fill="currentColor" d="M20.45 20.45h-3.56v-5.57c0-1.33-.02-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28ZM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13ZM7.12 20.45H3.56V9h3.56v11.45ZM22.23 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.46c.98 0 1.77-.77 1.77-1.73V1.73C24 .77 23.21 0 22.23 0Z" />'),
]


def social_html():
    return "".join(
        f'<li><a href="{url}" target="_blank" rel="noopener me" aria-label="{esc(name)}: {esc(handle)}" title="{esc(name)}">'
        f'<svg viewBox="0 0 24 24" aria-hidden="true">{icon}</svg></a></li>'
        for name, handle, url, icon in SOCIAL
    )


def wa_link(message):
    return "https://wa.me/" + re.sub(r"\D", "", ORG["phone"]) + "?text=" + quote(message)


def org_values():
    return {
        "org_legal": esc(ORG_NAME),
        "org_email": esc(ORG["email"]),
        "org_phone": esc(ORG["phone"]),
        "org_tel": "tel:" + re.sub(r"[^+\d]", "", ORG["phone"]),
        # WhatsApp click-to-chat on the same number, with a short opening line filled in
        "org_whatsapp": wa_link(ORG["whatsapp_message"]),
        "org_address_html": f'{esc(ORG["street"])},<br />{esc(ORG["locality"])}, {esc(ORG["region"])} {esc(ORG["postcode"])}, India',
        "org_address_text": f'{esc(ORG["street"])}, {esc(ORG["locality"])}, {esc(ORG["region"])} {esc(ORG["postcode"])}, India',
        "org_cin": esc(ORG["cin"]),
        "social_links": social_html(),
        "twitter_site": esc(next(h for n, h, _, _ in SOCIAL if n == "X")),
        "tagline": esc(TAGLINE_TEXT),
        "tagline_html": f'{esc(TAGLINE["lead"])} <em>{esc(TAGLINE["accent"])}</em>',
        "tagline_gu": esc(TAGLINE["gujarati"]),
        "tagline_bar": esc(TAGLINE_TEXT.rstrip(".")),
        "org_gstin": esc(ORG["gstin"]),
    }


# Which nav item each page highlights
ACTIVE_KEYS = ["home", "about", "solutions", "res", "ci", "public", "bess", "hybrid", "fpv", "news"]
SOLUTION_PAGES = {"res", "ci", "ind", "public", "bess", "hybrid", "fpv"}

# Breadcrumb names (solution pages sit under "Solutions")
CRUMBS = {
    "about.html": "About us",
    "residential-rooftop-solar.html": "Rooftop solar for homes",
    "commercial-industrial-solar.html": "C&I solar EPC",
    "industrial-solar-epc.html": "Industrial solar EPC",
    "solar-epc-ahmedabad.html": "Solar EPC in Ahmedabad",
    "solar-epc-vadodara.html": "Solar EPC in Vadodara",
    "solar-epc-bengaluru.html": "Solar EPC in Bengaluru",
    "public-infrastructure.html": "Public infrastructure",
    "battery-storage.html": "Battery storage",
    "hybrid-solar-wind.html": "Hybrid solar + wind",
    "floating-solar.html": "Floating solar",
    "watts-up.html": "Watt's Up",
    "privacy.html": "Privacy notice",
}

# ---------------------------------------------------------------- Watt's Up
TAGS = {
    "storage": "Storage szn",
    "solar": "Solar",
    "policy": "Policy tea",
    "floating": "Float on",
    "ci": "C&I",
    "hybrid": "Hybrid era",
}


def esc(s):
    return html.escape(s, quote=True)


def nice_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def load_news():
    data = json.loads((SRC / "data" / "news.json").read_text())
    return sorted(data["items"], key=lambda i: i["date"], reverse=True)


def news_card(item, featured=False):
    ours = item["kind"] == "ours"
    ext = "" if ours else ' target="_blank" rel="noopener"'
    cta = "Read the announcement" if ours else f"Read on {esc(item['source'])}"
    arrow = '<svg aria-hidden="true"><use href="#i-arrow" /></svg>' if ours else '<svg class="ext" viewBox="0 0 12 12" aria-hidden="true"><path d="M4 2h6v6M10 2 3 9" /></svg>'
    tag = "Our news" if ours else TAGS.get(item["tag"], item["tag"])
    stat = item.get("stat") or {}
    stat_html = ""
    if stat:
        stat_html = (f'<div class="wu-stat"><b data-count="{esc(stat["value"])}">{esc(stat["value"])}</b>'
                     f'<small>{esc(stat.get("unit", ""))}</small><span>{esc(stat["label"])}</span></div>')
    cls = "wu-card" + (" wu-card--ours" if ours else "") + (" wu-card--featured" if featured else "")
    return (
        f'<article class="{cls}" data-tag="{esc(item["tag"])}" data-kind="{esc(item["kind"])}" data-reveal>'
        f'<div class="wu-vis" data-vis="{esc(item["vis"])}" aria-hidden="true"></div>'
        f'<div class="wu-body">'
        f'<div class="wu-meta mono"><span class="wu-tag">{esc(tag)}</span><span class="wu-src">{esc(item["source"])}</span>'
        f'<time datetime="{item["date"]}">{nice_date(item["date"])}</time></div>'
        f'<h3><a class="wu-link" href="{esc(item["url"])}"{ext}>{esc(item["title"])}</a></h3>'
        f'<p class="wu-tldr"><b>TL;DR</b> {esc(item["tldr"])}</p>'
        f'<p class="wu-sowhat"><b>So what?</b> {esc(item["sowhat"])}</p>'
        f'{stat_html}'
        f'<span class="wu-cta">{cta}{arrow}</span>'
        f"</div></article>"
    )


def news_blocks(items):
    ours = [i for i in items if i["kind"] == "ours"]
    rest = [i for i in items if i["kind"] != "ours"]
    featured = news_card(ours[0], featured=True) if ours else ""
    cards = "".join(news_card(i) for i in (ours[1:] + rest))
    latest = "".join(news_card(i) for i in items[:3])
    ticker = "".join(
        f'<span><b>{esc(i["stat"]["value"])}{(" " + esc(i["stat"]["unit"])) if i["stat"].get("unit") else ""}</b> {esc(i["stat"]["label"])}</span>'
        for i in items if i.get("stat")
    )
    filters = ['<button type="button" class="wu-chip" aria-pressed="true" data-filter="all">All the tea</button>']
    used = []
    for i in rest:
        if i["tag"] not in used:
            used.append(i["tag"])
    filters += [f'<button type="button" class="wu-chip" aria-pressed="false" data-filter="{t}">{esc(TAGS[t])}</button>' for t in used]
    return {
        "news_featured": featured,
        "news_cards": cards,
        "news_latest": latest,
        "news_ticker": ticker + ticker,
        "news_filters": "".join(filters),
    }


# ---------------------------------------------------------------- SEO
def page_url(file):
    return SITE + "/" if file == "index.html" else f"{SITE}/{file}"


def jsonld(meta, news):
    file = meta["file"]
    graph = []
    org = {
        "@type": "Organization",
        "@id": SITE + "/#org",
        "name": "Silver Touch Green RE",
        "legalName": ORG_NAME,
        "email": ORG["email"],
        "taxID": ORG["gstin"],
        "identifier": {"@type": "PropertyValue", "propertyID": "CIN", "value": ORG["cin"]},
        "address": {
            "@type": "PostalAddress",
            "streetAddress": ORG["street"],
            "addressLocality": ORG["locality"],
            "addressRegion": ORG["region"],
            "postalCode": ORG["postcode"],
            "addressCountry": ORG["country"],
        },
        "contactPoint": {
            "@type": "ContactPoint",
            "contactType": "sales",
            "email": ORG["email"],
            "telephone": ORG["phone"],
            "areaServed": "IN",
        },
        "url": SITE + "/",
        "logo": SITE + "/assets/img/silver-touch-green-re-logo-512.png",
        "description": "Rooftop solar for homes in Gujarat, and renewable energy EPC for industrial, commercial and government facilities in India: C&I solar, public infrastructure, battery storage, hybrid solar-wind and floating solar.",
        "areaServed": "IN",
        "slogan": TAGLINE_TEXT,
        "sameAs": [url for _, _, url, _ in SOCIAL],
    }
    if file == "index.html":
        graph += [org, {"@type": "WebSite", "@id": SITE + "/#website", "url": SITE + "/", "name": "Silver Touch Green RE", "publisher": {"@id": SITE + "/#org"}}]
    else:
        crumbs = [{"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"}]
        if meta.get("active") in SOLUTION_PAGES:
            crumbs.append({"@type": "ListItem", "position": 2, "name": "Solutions", "item": SITE + "/#solutions"})
        crumbs.append({"@type": "ListItem", "position": len(crumbs) + 1, "name": CRUMBS.get(file, meta["title"]), "item": page_url(file)})
        graph.append({"@type": "BreadcrumbList", "itemListElement": crumbs})
    if meta.get("faq"):
        graph.append({
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in meta["faq"]
            ],
        })
    if file == "watts-up.html":
        graph.append({
            "@type": "CollectionPage",
            "name": "Watt's Up: renewable energy news",
            "url": page_url(file),
            "publisher": {"@id": SITE + "/#org"},
            "mainEntity": {
                "@type": "ItemList",
                "itemListElement": [
                    {"@type": "ListItem", "position": n + 1, "name": i["title"],
                     "url": i["url"] if i["url"].startswith("http") else SITE + "/" + i["url"]}
                    for n, i in enumerate(news)
                ],
            },
        })
    blob = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))
    return '<script type="application/ld+json">' + blob.replace("</", "<\\/") + "</script>"


def write_seo_files(metas):
    today = datetime.date.today().isoformat()
    urls = "".join(
        f"  <url><loc>{page_url(m['file'])}</loc><lastmod>{today}</lastmod><priority>{'1.0' if m['file'] == 'index.html' else '0.8'}</priority></url>\n"
        for m in sorted(metas, key=lambda m: (m["file"] != "index.html", m["file"]))
    )
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")


def write_rss(news):
    def rfc822(iso):
        d = datetime.datetime.fromisoformat(iso + "T09:00:00+05:30")
        return d.strftime("%a, %d %b %Y %H:%M:%S %z")
    items = "".join(
        "  <item>\n"
        f"    <title>{esc(i['title'])}</title>\n"
        f"    <link>{esc(i['url'] if i['url'].startswith('http') else SITE + '/' + i['url'])}</link>\n"
        f"    <guid isPermaLink=\"false\">stg-{esc(i['id'])}</guid>\n"
        f"    <pubDate>{rfc822(i['date'])}</pubDate>\n"
        f"    <category>{esc('Our news' if i['kind'] == 'ours' else TAGS.get(i['tag'], i['tag']))}</category>\n"
        f"    <description>{esc(i['tldr'] + ' So what? ' + i['sowhat'] + ' (Source: ' + i['source'] + ')')}</description>\n"
        "  </item>\n"
        for i in news
    )
    (ROOT / "watts-up.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n<channel>\n'
        f"  <title>Watt's Up by Silver Touch Green RE</title>\n  <link>{SITE}/watts-up.html</link>\n"
        f'  <atom:link href="{SITE}/watts-up.xml" rel="self" type="application/rss+xml" />\n'
        "  <description>Renewable energy news from India, no cap: storage, solar, policy and projects, summarised.</description>\n"
        "  <language>en-in</language>\n" + items + "</channel>\n</rss>\n"
    )


RELATED = [
    ("res", "residential-rooftop-solar.html", "Rooftop solar for homes", "Solar for your home, with help on the PM Surya Ghar subsidy",
     '<path d="M3 18V10l7-5.5 7 5.5v8Z" /><path d="M6.5 8.6 10 6l3.5 2.6M8 18v-4.5h4V18" />'),
    ("ci", "commercial-industrial-solar.html", "C&amp;I solar EPC", "Rooftop and ground-mount systems for plants and commercial sites",
     '<path d="M2 18V9l4 2.5V9l4 2.5V9l4 2.5V5h3v13Z" /><path d="M5 6.5l3-1.5M10 6.5l3-1.5" />'),
    ("public", "public-infrastructure.html", "Public infrastructure", "Compliant systems for government buildings and utilities",
     '<path d="M2 8 10 3.5 18 8ZM3.5 17.5h13M4.5 9.5v6M8 9.5v6M12 9.5v6M15.5 9.5v6" />'),
    ("bess", "battery-storage.html", "Battery storage", "Peak shaving, backup power and solar shifting",
     '<rect x="2.5" y="5.5" width="13" height="10" rx="1.5" /><path d="M15.5 8.5h2v4h-2M5.5 8.5v4M8.5 8.5v4M11.5 8.5v4" />'),
    ("hybrid", "hybrid-solar-wind.html", "Hybrid solar + wind", "Two resources, planned around your site",
     '<path d="M13 18V8M13 8V2.5M13 8l4.5 2.6M13 8l-4.5 2.6M2 18h16" /><path d="M2.5 15.5 8 13.5" />'),
    ("fpv", "floating-solar.html", "Floating solar", "Generation on reservoirs and industrial water bodies",
     '<path d="M4 10.5 15 8.5M2 14q2-1.6 4 0t4 0 4 0 4 0M2 17.5q2-1.6 4 0t4 0 4 0 4 0" />'),
]


def related_html(active):
    cards = []
    for key, href, title, text, icon in RELATED:
        if key == active:
            continue
        cards.append(
            f'<a href="{href}" data-reveal><svg class="nm-ico" viewBox="0 0 20 20" aria-hidden="true">{icon}</svg>'
            f'<b>{title}</b><small>{text}</small>'
            f'<span class="go">Explore<svg><use href="#i-arrow" /></svg></span></a>'
        )
    return '<div class="related">' + "".join(cards[:4]) + "</div>"


def faq_html(items):
    """FAQ accordion from a page's "faq" front matter: [["question", "answer"], ...].
    The same list feeds the FAQPage JSON-LD, so the page and the schema never drift."""
    return "\n".join(
        f'          <details>\n            <summary>{esc(q)}</summary>\n'
        f'            <div class="faq-a"><p>{esc(a)}</p></div>\n          </details>'
        for q, a in items
    )


def root_links(page):
    """Make relative href/src values root-absolute. The 404 page is served at any
    depth (/a/b/missing), where "assets/..." or "about.html" would not resolve."""
    def fix(m):
        url = m.group(2)
        if re.match(r"(?:[a-z][a-z0-9+.-]*:|#|/)", url, re.I):
            return m.group(0)
        if url.startswith("./"):
            url = url[2:]
        return f'{m.group(1)}="/{url}"'
    return re.sub(r'\b(href|src)="([^"]*)"', fix, page)


def render(template, values):
    def sub(m):
        key = m.group(1)
        if key not in values:
            raise KeyError(f"Missing template value: {key}")
        return values[key]
    return re.sub(r"\{\{(\w+)\}\}", sub, template)


def build():
    partials = {p.stem: p.read_text() for p in (SRC / "partials").glob("*.html")}
    news = load_news()
    blocks = news_blocks(news)
    built = []
    metas = []
    for page_path in sorted((SRC / "pages").glob("*.html")):
        text = page_path.read_text()
        m = re.match(r"\s*<!--page\s*(\{.*?\})\s*-->\s*", text, re.S)
        if not m:
            raise ValueError(f"{page_path.name}: missing <!--page {{...}} --> front matter")
        meta = json.loads(m.group(1))
        meta["description"] = meta["description"].replace("{{tagline}}", TAGLINE_TEXT)
        body = text[m.end():]
        is_home = meta["file"] == "index.html"
        active = meta.get("active", "")

        values = {
            "title": meta["title"],
            "description": meta["description"],
            "slug": meta["slug"],
            # Link the home page as ./ (not index.html) so it has one URL (QA-11)
            "home": "" if is_home else "./",
            "home_link": "#top" if is_home else "./",
            "contact_href": "#contact" if "{{contact}}" in body else ("#contact" if is_home else "./#contact"),
            "contact_num": meta.get("contact_num", ""),
            "contact_title": meta.get("contact_title", ""),
            "contact_text": meta.get("contact_text", ""),
            "canonical": page_url(meta["file"]),
            "og_image": SITE + "/assets/img/og-image.jpg",
            "jsonld": jsonld(meta, news),
            # Google Search Console ownership check, homepage only
            "site_verification": ('  <meta name="google-site-verification" content="cKiMHn5MHCyzrKz2gWsohwpe8n0RZoIzbl3FpwDnSiw" />\n'
                                  if is_home else ""),
        }
        values.update(blocks)
        values.update(org_values())
        values.update(residential_values())
        if meta.get("whatsapp") == "home":
            values["org_whatsapp"] = wa_link(ORG["whatsapp_message_home"])
        values["nav_cta"] = meta.get("nav_cta", "Discuss your energy project")
        # Gujarati / English pages: fetch the Gujarati font early (it only loads for Gujarati text)
        values["font_preload"] = ('  <link rel="preload" href="assets/fonts/NotoSansGujarati-Variable.woff2" as="font" type="font/woff2" crossorigin />\n'
                                  if meta.get("bilingual") else "")
        metas.append(meta)
        for key in ACTIVE_KEYS:
            on = key == active or (key == "solutions" and active in SOLUTION_PAGES)
            values["act_" + key] = "is-active" if on else ""

        values["related"] = related_html(active)
        values["faq"] = faq_html(meta.get("faq", []))
        # "contact_form": "residential" picks src/partials/contact_residential.html
        form = meta.get("contact_form")
        values["contact"] = render(partials["contact_" + form if form else "contact"], values)
        head = render(partials["head"], values)
        if meta.get("noindex"):
            head = head.replace('<meta name="robots" content="index, follow, max-image-preview:large" />', '<meta name="robots" content="noindex" />')
            head = re.sub(r'\s*<link rel="canonical"[^>]*>', "", head)
        page = "".join([
            head,
            render(partials["header"], values),
            render(body, values),
            render(partials["footer"], values),
        ])
        if meta.get("root_links"):
            page = root_links(page)
        (ROOT / meta["file"]).write_text(page)
        built.append(meta["file"])
    write_seo_files([m for m in metas if not m.get("noindex")])
    write_rss(news)
    built += ["sitemap.xml", "robots.txt", "watts-up.xml"]
    return built


if __name__ == "__main__":
    for f in build():
        print("built", f)
