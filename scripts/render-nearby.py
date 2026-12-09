"""Render the Japanese and English destination pages from verified editorial records."""
import argparse
import json
import re
from html import escape
from pathlib import Path
from urllib.parse import urlencode

from nearby_guide_content import LEGACY_LOCATIONS, blocks, faq_items, map_url, update_existing
from nearby_visitor_layout import LEGACY_ADDRESS, restore_legacy, visitor_page

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
DOMAIN = "https://kitakatasakura.com"

LABELS = {
    "ja": ("喜多方の周辺観光", "見どころ", "場所と交通", "見学前に", "地図で開く", "公式情報", "よくある質問", "周辺の観光地を探す", "EN"),
    "en": ("Around Kitakata", "What to see", "Location and access", "Before you visit", "Open in Google Maps", "Official information", "Frequently asked questions", "Explore nearby places", "日本語"),
}
QUESTIONS = {
    "ja": ("何が見られますか？", "訪問時期や開館日は？", "地図ではどこを目印にしますか？", "どうやって行けますか？", "現地で注意することは？", "最新情報はどこに確認できますか？"),
    "en": ("What can I see here?", "When should I visit?", "What should I look for on the map?", "How do I get there?", "What should I know before visiting?", "Who publishes visitor updates?"),
}


def route(lang, slug=""):
    prefix = "/en" if lang == "en" else ""
    return f"{prefix}/nearby/" + (f"{slug}/" if slug else "")


def alternates(slug):
    return "".join(
        f'<link rel="alternate" hreflang="{lang}" href="{DOMAIN}{route(target, slug)}">\n'
        for lang, target in (("ja", "ja"), ("en", "en"), ("x-default", "ja"))
    )


def chrome(lang, slug):
    old_path = PUBLIC / route(lang, "nicchu-dam").strip("/") / "index.html"
    old = old_path.read_text()
    header = old[old.index("<header"):old.index("<main")]
    footer = old[old.index("<footer"):old.index("</body>")]
    other = "ja" if lang == "en" else "en"
    header = header.replace(route(other, "nicchu-dam"), route(other, slug))
    return header, footer


def document(lang, slug, title, description, body, extra="", *, preview):
    header, footer = chrome(lang, slug)
    robots = '<meta name="robots" content="noindex, nofollow">\n' if preview else ""
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
{robots}<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<link rel="canonical" href="{DOMAIN}{route(lang, slug)}">
{alternates(slug)}<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<link rel="stylesheet" href="/styles.css">
<link rel="stylesheet" href="/nearby-guide.css">
<style>.site-header{{color:var(--ink);background:rgba(246,241,231,.96);border-color:var(--line);box-shadow:0 8px 28px rgba(41,33,25,.07)}}.mobile-menu{{overflow-y:auto;overscroll-behavior:contain}}.mobile-menu a{{flex-shrink:0}}.destination-photo{{display:block;width:min(100%,680px);height:auto}}</style>
{extra}
</head>
<body>
{header}<main id="main"><section class="section"><div class="wrap">
{body}
</div></section></main>
{footer}
</body>
</html>
"""


def render_destination(record, lang, *, preview):
    slug, query, source, photo, ja, en, *photo_sources = record
    filename, width, height, _ = photo
    name, location, highlight, timing, access, caution, contact, alt = ja if lang == "ja" else en
    area, sights, address, before, map_label, official, faq, directory, _ = LABELS[lang]
    image = f"/assets/images/nearby/{filename}"
    maps = map_url(slug, query, ja[1])
    about_html, visitor_html = blocks(slug, lang, name)
    title = f"{name}｜{area}" if lang == "ja" else f"{name} | {area}"
    markup = {
        "@context": "https://schema.org",
        "@type": "TouristAttraction",
        "name": name,
        "description": highlight,
        "url": DOMAIN + route(lang, slug),
        "hasMap": maps,
        "image": DOMAIN + image,
        "address": location,
    }
    head = (
        f'<meta property="og:image" content="{DOMAIN}{image}">\n'
        f'<meta property="og:image:width" content="{width}">\n'
        f'<meta property="og:image:height" content="{height}">\n'
        f'<script type="application/ld+json">{json.dumps(markup, ensure_ascii=False).replace("<", "\\u003c")}</script>'
    )
    answers = (highlight, timing, location, access, caution, contact)
    questions = list(QUESTIONS[lang])
    questions[0] = f"{name}の見どころは？" if lang == "ja" else f"What can I see at {name}?"
    faq_entries = "\n".join(
        f"<details><summary>{escape(question)}</summary><p>{escape(answer)}</p></details>"
        for question, answer in (*zip(questions, answers, strict=True), *faq_items(slug, lang))
    )
    photo_label = "写真の出典" if lang == "ja" else "Photo source"
    credit = (f' · <a href="{escape(photo_sources[0])}">{photo_label}</a>' if photo_sources else "")
    access_link = ""
    if slug == "oguni-marsh":
        trail = "北塩原村側の登山口" if lang == "ja" else "Kitashiobara trailhead"
        directions = "https://www.google.com/maps/search/?" + urlencode({
            "api": 1, "query": "雄子沢口 雄国沼せせらぎ探勝路 北塩原村",
        })
        access_link = f' · <a href="{escape(directions)}">{trail}</a>'
    body = f"""<h1 class="section-title">{escape(name)}</h1>
<p>{escape(highlight)}</p>
{about_html}
<figure>
  <img class="destination-photo" src="{image}" alt="{escape(alt)}" width="{width}" height="{height}" decoding="async">
  <figcaption><a href="{escape(source)}">{escape(official)}</a>{credit}</figcaption>
</figure>
<h2>{sights}</h2>
<p>{escape(timing)}</p>
<h2>{address}</h2>
<p>{escape(location)}</p>
<p>{escape(access)}</p>
<p><a class="nearby-map" href="{escape(maps)}">{map_label}</a>{access_link}</p>
{visitor_html}
<h2>{before}</h2>
<p>{escape(caution)}</p>
<p>{escape(contact)}</p>
<h2>{faq}</h2>
{faq_entries}
<p><a href="{route(lang)}">{directory}</a></p>"""
    return visitor_page(document(lang, slug, title, highlight, body, head, preview=preview),
                        slug, lang, location, maps, source)


def write(lang, slug, content):
    target = PUBLIC / route(lang, slug).strip("/") / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content)


def render_directory(records, lang, *, preview):
    area = LABELS[lang][0]
    known = LEGACY_LOCATIONS
    items = [(row[0], row[4 if lang == "ja" else 5][0]) for row in records]
    for slug in known:
        old = (PUBLIC / route(lang, slug).strip("/") / "index.html").read_text()
        match = re.search(r'<h1[^>]*>([^<]+)</h1>', old)
        items.insert(0, (slug, match.group(1)))
    intro = (
        "喜多方の蔵、資料館、公園や山里を訪ねるための案内です。"
        if lang == "ja" else
        "Plan visits to Kitakata’s historic storehouses, museums, parks, and rural landscapes."
    )
    links = "\n".join(f'<li><a href="{route(lang, slug)}">{escape(name)}</a></li>' for slug, name in items)
    return document(lang, "", area, intro, f'<h1 class="section-title">{area}</h1>\n<p>{intro}</p>\n<ul>{links}</ul>', preview=preview)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="keep generated pages out of search indexes")
    preview = parser.parse_args().preview
    records = json.loads(Path(__file__).with_name("nearby-destinations.json").read_text())
    for lang in LABELS:
        for record in records:
            write(lang, record[0], render_destination(record, lang, preview=preview))
        for slug in LEGACY_LOCATIONS:
            path = PUBLIC / route(lang, slug).strip("/") / "index.html"
            original = restore_legacy(path.read_text(), slug, lang)
            enriched = update_existing(original, slug, lang, preview=preview)
            location = LEGACY_ADDRESS[slug][0 if lang == "ja" else 1]
            write(lang, slug, visitor_page(enriched, slug, lang, location, map_url(slug), ""))
        write(lang, "", render_directory(records, lang, preview=preview))


if __name__ == "__main__":
    main()
