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
}

# Social profiles: footer and contact section icons, Organization JSON-LD sameAs,
# and twitter:site. Icons are drawn on a 24x24 grid in currentColor.
SOCIAL = [
    ("X", "@silvertouchre", "https://x.com/silvertouchre",
     '<path fill="currentColor" d="M18.9 1.15h3.68l-8.04 9.19L24 22.85h-7.41l-5.8-7.58-6.64 7.58H.47l8.6-9.83L0 1.15h7.59l5.24 6.93Zm-1.29 19.5h2.04L6.49 3.24H4.3Z" />'),
    ("Facebook", "silvertouchgreen", "https://www.facebook.com/silvertouchgreen",
     '<path fill="currentColor" d="M9.1 23.69v-7.98H6.63v-3.67H9.1v-1.58c0-4.09 1.85-5.98 5.86-5.98.76 0 2.07.15 2.61.3v3.32c-.28-.03-.78-.05-1.39-.05-1.97 0-2.73.75-2.73 2.69v1.3h3.92l-.67 3.67h-3.25v8.25C19.4 23.24 24 18.18 24 12.04 24 5.42 18.63.04 12 .04S0 5.42 0 12.04c0 5.63 3.87 10.35 9.1 11.65Z" />'),
    ("Instagram", "silvertouchgreen", "https://www.instagram.com/silvertouchgreen/",
     '<g fill="none" stroke="currentColor" stroke-width="2"><rect x="2.5" y="2.5" width="19" height="19" rx="5.5" /><circle cx="12" cy="12" r="4.3" /></g><circle cx="17.6" cy="6.4" r="1.3" fill="currentColor" />'),
]


def social_html():
    return "".join(
        f'<li><a href="{url}" target="_blank" rel="noopener me" aria-label="{esc(name)}: {esc(handle)}" title="{esc(name)}">'
        f'<svg viewBox="0 0 24 24" aria-hidden="true">{icon}</svg></a></li>'
        for name, handle, url, icon in SOCIAL
    )


def org_values():
    return {
        "org_legal": esc(ORG_NAME),
        "org_email": esc(ORG["email"]),
        "org_phone": esc(ORG["phone"]),
        "org_tel": "tel:" + re.sub(r"[^+\d]", "", ORG["phone"]),
        "org_address_html": f'{esc(ORG["street"])},<br />{esc(ORG["locality"])}, {esc(ORG["region"])} {esc(ORG["postcode"])}, India',
        "org_address_text": f'{esc(ORG["street"])}, {esc(ORG["locality"])}, {esc(ORG["region"])} {esc(ORG["postcode"])}, India',
        "org_cin": esc(ORG["cin"]),
        "social_links": social_html(),
        "twitter_site": esc(SOCIAL[0][1]),
        "org_gstin": esc(ORG["gstin"]),
    }


# ---------------------------------------------------------------- Photos
# Real photographs. All but one are from Unsplash (free under the Unsplash License:
# no fee, commercial use allowed); each is credited in its caption anyway. The
# floating solar photo is from Wikimedia Commons under CC BY-SA 4.0, which requires
# the credit and licence link its caption carries. Files live in
# assets/img/photos/ as <name>-640/1024/1600.webp plus a 1200px <name>.jpg fallback.
# Where a third-party logo was visible on a uniform or nameplate it was blurred,
# and one shot was cropped to drop a branded vest; see README.
PHOTOS = {
    "farmers-solar": ("Two farmers pushing a solar panel rig across a ploughed field",
                      "Bhalsona, Uttar Pradesh", "Ashwini Chaudhary", "6yzFubfYMeo"),
    "farmer-solar-rig": ("A farmer adjusting a solar-powered irrigation rig at the edge of a field",
                         "Bhalsona, Uttar Pradesh", "Ashwini Chaudhary", "zwqh-lX2_7I"),
    "family-home": ("A family of five standing together outside their home",
                    "Kolkata, West Bengal", "Rohit Dey", "F4AsoI38xTk"),
    "factory-floor": ("A machine operator at work on a factory floor",
                      "", "EqualStock", "kiKdZvmaLSk"),
    "transformer-crew": ("Engineers in hard hats working on a distribution transformer",
                         "Bhubaneswar, Odisha", "Shubham Nayak", "6QzjlyY9XOM"),
    "transformer-team": ("Engineers talking beside a transformer on site",
                         "Bhubaneswar, Odisha", "Shubham Nayak", "MOVrcwDjnd0"),
    "lineman-tower": ("An engineer in a hard hat climbing a steel lattice tower",
                      "Cuttack, Odisha", "Shubham Nayak", "VZXWRgKvwX8"),
    "wind-fields": ("Wind turbines beyond green paddy fields at the foot of the hills",
                    "Nagercoil, Tamil Nadu", "Milin John", "WhCb7ONt6Dg"),
    "ground-solar": ("A ground-mounted solar array behind a fence",
                     "Ralegan-Siddhi, Maharashtra", "shivaprakash yaragal", "sWvDK3EO3eo"),
    "floating-solar": ("A floating solar array on a lake, its panels on rows of blue floats beside a walkway",
                       "Universiti Putra Malaysia", "Wee Hong", "https://commons.wikimedia.org/wiki/File:Floating_solar_%26_walkway,_UPM.jpg",
                       "Wikimedia Commons", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"),
}
PHOTO_DIR = ROOT / "assets" / "img" / "photos"


def photo_html(attrs):
    """<photo name="x" sizes="..." [class="..."] [caption="no"] [eager="yes"] /> -> <figure><picture>...</picture><figcaption>"""
    from PIL import Image  # only needed at build time
    name = attrs["name"]
    alt, place, by, uid, *lic = PHOTOS[name]
    widths = [w for w in (640, 1024, 1600) if (PHOTO_DIR / f"{name}-{w}.webp").exists()]
    with Image.open(PHOTO_DIR / f"{name}.jpg") as im:
        w, h = im.size
    srcset = ", ".join(f"assets/img/photos/{name}-{x}.webp {x}w" for x in widths)
    sizes = attrs.get("sizes", "100vw")
    eager = attrs.get("eager") == "yes"
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    cls = ("photo " + attrs.get("class", "")).strip()
    pos = f' style="--pos:{attrs["pos"]}"' if attrs.get("pos") else ""
    cap = ""
    if attrs.get("caption") != "no":
        where = f"{esc(place)} &middot; " if place else ""
        if lic:  # Wikimedia Commons: credit, source and licence link
            source, licence, licence_url = lic
            cap = (f'<figcaption class="photo-cap">{where}Photo: '
                   f'<a href="{esc(uid)}" target="_blank" rel="noopener">{esc(by)} / {esc(source)}</a>, '
                   f'<a href="{licence_url}" target="_blank" rel="noopener license">{licence}</a></figcaption>')
        else:
            cap = (f'<figcaption class="photo-cap">{where}Photo: '
                   f'<a href="https://unsplash.com/photos/{uid}" target="_blank" rel="noopener">{esc(by)} / Unsplash</a></figcaption>')
    return (f'<figure class="{cls}"{pos}><picture>'
            f'<source type="image/webp" srcset="{srcset}" sizes="{sizes}" />'
            f'<img src="assets/img/photos/{name}.jpg" alt="{esc(alt)}" width="{w}" height="{h}" {load} decoding="async" />'
            f"</picture>{cap}</figure>")


def expand_photos(text):
    def sub(m):
        attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', m.group(1)))
        if attrs.get("name") not in PHOTOS:
            raise KeyError(f"Unknown photo: {attrs.get('name')}")
        return photo_html(attrs)
    return re.sub(r"<photo\s([^>]*?)\s*/>", sub, text)


# Which nav item each page highlights
ACTIVE_KEYS = ["home", "about", "solutions", "ci", "public", "bess", "hybrid", "fpv", "news"]
SOLUTION_PAGES = {"ci", "public", "bess", "hybrid", "fpv"}

# Breadcrumb names (solution pages sit under "Solutions")
CRUMBS = {
    "about.html": "About us",
    "commercial-industrial-solar.html": "C&I solar EPC",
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
        "logo": SITE + "/assets/img/logo-512.png",
        "description": "Renewable energy EPC for industrial, commercial and government facilities in India: C&I solar, public infrastructure, battery storage, hybrid solar-wind and floating solar.",
        "areaServed": "IN",
        "slogan": "Power in every hand.",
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
        body = expand_photos(text[m.end():])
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
        }
        values.update(blocks)
        values.update(org_values())
        metas.append(meta)
        for key in ACTIVE_KEYS:
            on = key == active or (key == "solutions" and active in SOLUTION_PAGES)
            values["act_" + key] = "is-active" if on else ""

        values["related"] = related_html(active)
        values["contact"] = render(partials["contact"], values)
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
