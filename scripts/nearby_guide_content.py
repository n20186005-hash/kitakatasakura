"""Shared formatting for the dedicated Kitakata visitor-guide modules."""
from html import escape, unescape
import json
from pathlib import Path
import re
from urllib.parse import urlencode

HERE = Path(__file__).resolve().parent
EDITORIAL = json.loads((HERE / "nearby-editorial.json").read_text())
PHOTOS = json.loads((HERE / "nearby-gallery.json").read_text())
LEGACY_LOCATIONS = {
    "nitchu-line-museum": "日中線記念館 旧熱塩駅 福島県喜多方市熱塩加納町熱塩字前田丁602-2",
    "shingu-kumano": "新宮熊野神社 長床 福島県喜多方市慶徳町新宮字熊野2258",
    "kitakata-kura-no-sato": "喜多方蔵の里 福島県喜多方市字押切二丁目109",
    "nicchu-dam": "日中ダム管理所 福島県喜多方市熱塩加納町熱塩 押切川",
}
MAP_TERMS = {
    "ichinoto-railway-bridge": "一ノ戸川橋梁 一の戸橋梁 福島県喜多方市山都町 JR磐越西線",
    "toya-mountain": "鳥屋山 福島県喜多方市高郷町峯 登山口",
    "kita-no-sato": "道の駅 喜多の郷 福島県喜多方市松山町鳥見山字三町歩5598-1",
    "uwazeki-terraces": "上堰棚田 石上峠 福島県喜多方市山都町本木 早稲谷",
    "komagata-buckwheat": "駒形のそば畑 福島県喜多方市塩川町五合 常世",
    "miyako-buckwheat": "宮古のそば畑 福島県喜多方市山都町蓬莱 宮古",

    "mitsuya-wakana-storehouse": "三津谷 若菜家レンガ蔵 福島県喜多方市岩月町宮津字勝耕作3819",
    "oguni-marsh": "雄国沼湿原 福島県喜多方市熊倉町雄国",
    "otaki-waterfall": "山都 大滝 福島県喜多方市山都町一ノ木 御沢",
    "otazuki-district": "小田付重要伝統的建造物群保存地区 福島県喜多方市 小田付蔵通り",
    "kitakata-folklore-museum": "喜多方市郷土民俗館 喜多方市立図書館 福島県喜多方市柳原7503-1",
    "ganjoji": "願成寺 会津大仏 福島県喜多方市上三宮町上三宮字籬山",
    "takasato-local-history": "高郷郷土資料館 福島県喜多方市高郷町上郷字天神後戊417",
    "takasato-folk-collection": "高郷民俗資料室 福島県喜多方市高郷町塩坪字川前938",
}
LABELS = {
    "ja": ("について", "来歴と見どころ", "歩き方", "撮影のヒント", "実景写真", "写真の出典",
           "初めてならどこから見ますか？"),
    "en": ("About", "History and what to look for", "How to explore", "Photo tips", "Photos", "Photo source",
           "Where should I start on a first visit?"),
}


def map_url(slug, query="", locality=""):
    destination = LEGACY_LOCATIONS.get(slug) or MAP_TERMS.get(slug) or f"{query} 福島県 {locality}"
    return "https://www.google.com/maps/search/?" + urlencode({"api": 1, "query": destination})


def section(key, title, content):
    return (f'<section class="nearby-guide-module" aria-labelledby="{key}">\n'
            f'<h2 id="{key}">{escape(title)}</h2>\n{content}\n</section>')


def blocks(slug, lang, name):
    manager, history, walk, photo, _ = EDITORIAL[slug][lang]
    about, history_title, walk_title, photo_title, gallery_title, credit, _ = LABELS[lang]
    title = f"{name}{about}" if lang == "ja" else f"{about} {name}"
    about_html = section("guide-about", title, f"<p>{escape(manager)}</p>")
    steps = walk.split(" → ")
    visit_html = "\n".join((
        section("guide-history", history_title, f"<p>{escape(history)}</p>"),
        section("guide-walk", walk_title, "<ol>" + "".join(f"<li>{escape(step)}</li>" for step in steps) + "</ol>"),
        section("guide-photo", photo_title, f"<p>{escape(photo)}</p>"),
    ))
    gallery = []
    for item in PHOTOS.get(slug, []):
        filename, width, height, source, ja, en = item
        description = ja if lang == "ja" else en
        gallery.append(f'<figure><img src="/assets/images/nearby/{escape(filename)}" alt="{escape(description)}" '
                       f'width="{width}" height="{height}" loading="lazy" decoding="async">\n'
                       f'<figcaption>{escape(description)} · <a href="{escape(source)}">{credit}</a></figcaption></figure>')
    if gallery:
        visit_html += "\n" + section("guide-gallery", gallery_title,
                                      '<div class="nearby-guide-gallery">' + "\n".join(gallery) + "</div>")
    return about_html, visit_html


def faq_items(slug, lang):
    _, _, walk, _, unique_faq = EDITORIAL[slug][lang]
    _, _, _, _, _, _, walk_question = LABELS[lang]
    start = walk.split(" → ", 1)[0].rstrip("。.")
    first = f"最初の目印は「{start}」です。歩き方の手順もご覧ください。" if lang == "ja" else f"First step: {start}. See the walking section for the order of stops."
    return ((walk_question, first), unique_faq)


def update_existing(content, slug, lang, *, preview):
    # The four hand-authored guides retain their text and original figures.
    content = re.sub(r'<!-- nearby-enrichment:start -->.*?<!-- nearby-enrichment:end -->', "", content, flags=re.S)
    content = re.sub(r'<!-- nearby-faq:start -->.*?<!-- nearby-faq:end -->', "", content, flags=re.S)
    content = content.replace('<link rel="stylesheet" href="/nearby-guide.css">', "")
    robots = '<meta name="robots" content="noindex, nofollow">'
    content = content.replace(robots, "")
    if preview:
        content = content.replace("<head>", "<head>" + robots, 1)
    content = content.replace("</head>", '<link rel="stylesheet" href="/nearby-guide.css"></head>', 1)
    name = unescape(re.search(r"<h1[^>]*>([^<]+)</h1>", content)[1])
    about, visit = blocks(slug, lang, name)
    lead = re.search(r"</h1>\s*<p>.*?</p>", content, flags=re.S)
    if not lead:
        raise ValueError(f"No introduction in {slug} ({lang})")
    before = f'<!-- nearby-enrichment:start -->\n{about}\n<!-- nearby-enrichment:end -->'
    content = content[:lead.end()] + before + content[lead.end():]
    main = content.index("</main>")
    faq = re.search(r"<h2>(?:FAQ|よくある質問|Frequently asked questions)</h2>", content[:main])
    after = f'<!-- nearby-enrichment:start -->\n{visit}\n<!-- nearby-enrichment:end -->'
    position = faq.start() if faq else main
    content = content[:position] + after + content[position:]
    faq_end = content.rfind("</details>", 0, content.index("</main>"))
    faq = "".join(f"<details><summary>{escape(question)}</summary><p>{escape(answer)}</p></details>"
                  for question, answer in faq_items(slug, lang))
    end = faq_end + len("</details>")
    content = content[:end] + f'<!-- nearby-faq:start -->{faq}<!-- nearby-faq:end -->' + content[end:]
    exact = map_url(slug)
    schema = re.search(r'(<script type="application/ld\+json">)(.*?)(</script>)', content, re.S)
    markup = json.loads(schema[2])
    previous = markup["hasMap"]
    markup["hasMap"] = exact
    content = content[:schema.start(2)] + json.dumps(markup, ensure_ascii=False) + content[schema.end(2):]
    old_link = f'href="{escape(previous)}"'
    if old_link not in content:
        raise ValueError(f"No linked map matching the structured data in {slug} ({lang})")
    return content.replace(old_link, f'href="{escape(exact)}"', 1)
