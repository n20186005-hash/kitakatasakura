"""Create the English topic guides from the Japanese layout and reviewed translation."""
import json
import re
from html import escape, unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
DOMAIN = "https://kitakatasakura.com"
TOPICS = json.loads(Path(__file__).with_name("topic-translations-en.json").read_text())
PARTS = re.compile(r"(<[^>]+>)")
LANGUAGE = re.compile(r"[ぁ-ゟァ-ヿ㐀-龯A-Za-z]")
ATTRIBUTES = {
    "パンくずリスト": "Breadcrumb",
    "開花のステージ": "Bloom stages",
    "桜の開花段階": "Cherry blossom stages",
}
HOME_SECTIONS = {"#bloom": "/en/bloom/", "#transport": "/en/access/", "#history": "/en/history/"}


def block(html, name):
    return re.search(fr"<{name}\b[^>]*>.*?</{name}>", html, re.S)[0]


def local_link(path):
    if path in HOME_SECTIONS:
        return HOME_SECTIONS[path]
    if path.startswith("#"):
        return "/en/" + path
    if path in {"/", "/nearby/"} or path in {f"/{topic}/" for topic in TOPICS}:
        return "/en" + path
    return path


def localise_main(original, translations):
    remaining = iter(translations)
    output = []
    for index, part in enumerate(PARTS.split(original)):
        if index % 2:
            part = re.sub(r'href="(/[^"]*)"', lambda m: 'href="' + local_link(m[1]) + '"', part)
            for old, new in ATTRIBUTES.items():
                for attribute in ("aria-label", "alt", "title"):
                    part = part.replace(f'{attribute}="{old}"', f'{attribute}="{new}"')
        elif LANGUAGE.search(unescape(part)) and part.strip():
            before = part[:len(part)-len(part.lstrip())]
            after = part[len(part.rstrip()):]
            translation = next(remaining, None)
            if translation is None:
                raise ValueError(f"No English translation for {unescape(part).strip()!r}")
            part = before + escape(translation) + after
        output.append(part)
    if next(remaining, None) is not None:
        raise ValueError("Unused topic translations")
    translated = "".join(output)
    translated = re.sub(r"(?<=[A-Za-z0-9])(<(?:a|strong|em)\b[^>]*>)(?=[A-Za-z0-9])", r" \1", translated)
    translated = re.sub(r"(</(?:a|strong|em)>)(?=[A-Za-z0-9])", r"\1 ", translated)
    return re.sub(r"</a>\s+\.", "</a>.", translated)


def translated_header(english_home, topic):
    header = block(english_home, "header")
    header = re.sub(r'href="(#[^"]+)"', lambda m: 'href="' + local_link(m[1]) + '"', header)
    header = header.replace("</nav>", f'  <a href="/{topic}/" lang="ja" hreflang="ja">日本語</a>\n      </nav>', 1)
    header = re.sub(r'(data-mobile-menu>\s*)', rf'\1<a href="/{topic}/" lang="ja" hreflang="ja">日本語</a>\n        ', header, count=1)
    return header


def translated_footer(english_home):
    footer = block(english_home, "footer")
    return re.sub(r'href="(#[^"]+)"', lambda m: 'href="' + local_link(m[1]) + '"', footer)


def metadata(japanese, main, translation, topic):
    title = translation[2]
    description = translation[4]
    path = f"/en/{topic}/"
    image = re.search(r'<meta property="og:image" content="([^"]+)"', japanese)[1]
    page = {
        "@context": "https://schema.org", "@type": "WebPage", "@id": DOMAIN+path+"#webpage",
        "url": DOMAIN+path, "name": title, "description": description, "inLanguage": "en",
        "about": {"@id": DOMAIN+"/#attraction"},
        "breadcrumb": {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": DOMAIN+"/en/"},
            {"@type": "ListItem", "position": 2, "name": translation[1], "item": DOMAIN+path},
        ]},
    }
    faq_pairs = re.findall(r"<summary>(.*?)</summary>\s*<div class=\"faq-answer\">\s*<p>(.*?)</p>", main, re.S)
    faq = {"@context":"https://schema.org","@type":"FAQPage","inLanguage":"en","mainEntity":[
        {"@type":"Question","name":unescape(question),"acceptedAnswer":{"@type":"Answer","text":unescape(answer)}}
        for question,answer in faq_pairs
    ]}
    return f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{escape(title)} | Kitakata, Fukushima</title>
<meta name="description" content="{escape(description)}">
<link rel="canonical" href="{DOMAIN}{path}">
<link rel="alternate" hreflang="ja" href="{DOMAIN}/{topic}/">
<link rel="alternate" hreflang="en" href="{DOMAIN}{path}">
<link rel="alternate" hreflang="x-default" href="{DOMAIN}/{topic}/">
<link rel="stylesheet" href="/styles.css">
<style>.mobile-menu{{overflow-y:auto;overscroll-behavior:contain}}.mobile-menu a{{flex-shrink:0}}</style>
<link rel="icon" href="/assets/sakura-mark.svg" type="image/svg+xml">
<meta property="og:type" content="website">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{DOMAIN}{path}">
<meta property="og:image" content="{image}">
<meta property="og:image:alt" content="The Nitchū Line Weeping Cherry Walk in Kitakata">
<script type="application/ld+json">{json.dumps(page, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(faq, ensure_ascii=False)}</script>"""


def main():
    home = (PUBLIC/"en"/"index.html").read_text()
    for topic, translation in TOPICS.items():
        japanese = (PUBLIC/topic/"index.html").read_text()
        body = localise_main(block(japanese, "main"), translation)
        target = PUBLIC/"en"/topic/"index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"""<!doctype html>
<html lang="en">
<head>
{metadata(japanese, body, translation, topic)}
</head>
<body>
<a class="skip-link" href="#main">Skip to content</a>
{translated_header(home, topic)}
{body}
{translated_footer(home)}
<script src="/i18n.js"></script>
<script src="/script.js"></script>
</body>
</html>
""")


if __name__ == "__main__":
    main()
