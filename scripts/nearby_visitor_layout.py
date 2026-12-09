"""Assemble the visitor guide from its original copy and structured planning facts."""
import json
import re
from html import escape, unescape
from pathlib import Path

HERE = Path(__file__).resolve().parent
VISITOR = json.loads((HERE / "nearby-visitor.json").read_text())
LEGACY_MAIN = json.loads((HERE / "nearby-legacy-main.json").read_text())
LEGACY_ADDRESS = {
    "nitchu-line-museum": ("福島県喜多方市熱塩加納町熱塩字前田丁602-2", "602-2 Maeda-tei, Atsushio, Atsushio-Kanō, Kitakata, Fukushima"),
    "shingu-kumano": ("福島県喜多方市慶徳町新宮字熊野2258", "2258 Kumano, Shingu, Keitoku, Kitakata, Fukushima"),
    "kitakata-kura-no-sato": ("福島県喜多方市字押切二丁目109", "109 Oshikiri 2-chome, Kitakata, Fukushima"),
    "nicchu-dam": ("福島県喜多方市熱塩加納町熱塩（入口は日中ダム管理所）", "Atsushio, Atsushio-Kanō, Kitakata, Fukushima. Navigate to the Nicchu Dam Management Office."),
}
NAMES = {
    "ja": ("どんな場所？", "訪ねる前に", "この場所の見どころ", "基本情報", "開館時間・見頃", "入場料・費用", "交通手段", "見学時の注意",
           "宿泊の拠点", "よくある質問", "来訪者の評価", "所在地と地図", "周辺の観光地", "現地の地図を開く",
           "Google マップで口コミを読む", "公式の案内", "宿泊一覧", "名称", "種類", "所在地・入口", "過ごし方", "問い合わせ"),
    "en": ("Discover", "Visit tips", "Highlights", "Basic information", "Opening hours and season", "Admission and costs", "How to get there", "Visitor guidelines",
           "Where to stay", "Frequently asked questions", "Visitor reviews", "Address and map", "More places nearby", "Open the destination in Google Maps",
           "Read visitor reviews on Google Maps", "Official visitor information", "Accommodation directory", "Name", "Type", "Address and entrance", "How to spend the visit", "Contact"),
}


LODGING = {
    "city": ("喜多方駅からの移動と市街地散策を組み合わせるなら、駅周辺か蔵の通りへ歩ける市街地を拠点に。朝の市街地散策を先にして、郊外へ出るタクシーを別に予約すると回りやすくなります。",
             "Choose central Kitakata near the station or within walking distance of the storehouse streets. Walk the city first in the morning and arrange a separate taxi for any out-of-town stop."),
    "atsushio": ("車で北側を回るなら熱塩温泉の宿を起点に。鉄道で来る日は喜多方駅周辺に泊まり、熱塩加納への往復タクシーを先に手配します。",
                 "Atsushio Onsen is a base for a driving trip north of the city. If arriving by train, stay near Kitakata Station and arrange both legs of the taxi trip to Atsushio-Kanō."),
    "yamato": ("鉄道旅なら翌朝に山都駅へ向かいやすい喜多方市街を拠点に。山里に泊まるなら山都・川入方面の宿を探し、食事と送迎の有無を宿に聞いておきましょう。",
               "For rail travel, base yourself in central Kitakata for the morning trip to Yamato. If staying in the countryside near Yamato or Kawairi, ask your lodging about meals and transport."),
    "takasato": ("高郷の施設を予約した日は、喜多方市街を拠点にすると帰りの列車やタクシーを組みやすくなります。宿は入口までの送迎条件より先に、翌日の迎車の時刻を決めて選びましょう。",
                 "Central Kitakata makes it easier to plan the train or taxi connection for an appointment in Takasato. Set the next day’s pickup time before booking a place to stay."),
    "kawairi": ("御沢方面へ早朝に出るなら川入周辺の宿を候補にし、道路が開いている時期に計画します。買い出しや鉄道の乗り継ぎを優先するなら喜多方市街が便利です。",
                "For an early start towards Misawa, consider lodging around Kawairi when the road is open. Central Kitakata is more practical for supplies and rail connections."),
    "urabandai": ("雄子沢口から早く歩き始めるなら北塩原村・裏磐梯側を拠点に。喜多方市街へ泊まる場合も、萩平を経由せず北塩原村側の登山口を指定します。",
                  "Stay on the Kitashiobara or Urabandai side for an early start from Oshizawaguchi. If staying in Kitakata, still navigate to the Kitashiobara trailhead instead of Hagidaira."),
}
REGION_NEARBY = {
    "city": ("otazuki-district", "kitakata-kura-no-sato", "kitakata-art-museum", "yamato-gawa-museum"),
    "atsushio": ("nitchu-line-museum", "sannokura-highland", "nicchu-dam", "kita-no-sato"),
    "yamato": ("iide-soba-centre", "ichinoto-railway-bridge", "numanotaira", "yamato-folklore-museum"),
    "takasato": ("kaigyu-land-takasato", "takasato-local-history", "takasato-folk-collection", "raijin-flower-forest"),
    "kawairi": ("iide-mountain-museum", "otaki-waterfall", "nadeki-katakuri", "iide-soba-centre"),
    "urabandai": ("komagata-buckwheat", "gotenba-park", "sannokura-highland"),
}
LEGACY_NAMES = {
    "nitchu-line-museum": ("喜多方市日中線記念館", "Nitchū Line Memorial Museum"),
    "shingu-kumano": ("新宮熊野神社・長床", "Shingu Kumano Shrine and Nagatoko"),
    "kitakata-kura-no-sato": ("喜多方蔵の里", "Kitakata Kura no Sato"),
    "nicchu-dam": ("日中ダム", "Nicchu Dam"),
}
RECORDS = json.loads((HERE / "nearby-destinations.json").read_text())
RELATED_NAMES = LEGACY_NAMES | {record[0]: (record[4][0],record[5][0]) for record in RECORDS}
GROUPS = {
    "timing": {"見どころ", "What to see"},
    "arrival": {"場所と交通", "Location and access", "アクセス", "Getting there", "交通と冬季の通行", "Getting there and winter access"},
    "caution": {"見学前に", "Before you visit", "見学のヒント", "Planning your visit"},
    "review": {"評価・口コミ", "Reviews"},
    "faq": {"FAQ", "よくある質問", "Frequently asked questions"},
    "source": {"公式情報", "参考情報", "公式案内", "Official information", "Sources"},
}


def paragraph(s):
    return f"<p>{escape(s)}</p>"


def section(key, title, body):
    return (f'<section class="nearby-guide-module" aria-labelledby="{key}">\n'
            f'<h2 id="{key}">{escape(title)}</h2>\n{body}\n</section>')


def details(question, answer):
    return f"<details><summary>{escape(question)}</summary>{paragraph(answer)}</details>"


def facts(rows):
    return '<table class="nearby-facts"><tbody>\n' + "\n".join(
        f'<tr><th scope="row">{escape(label)}</th><td>{value}</td></tr>' for label,value in rows
    ) + "\n</tbody></table>"


def restore_legacy(html, slug, lang):
    return re.sub(r'<main id="main">.*?</main>', lambda _: LEGACY_MAIN[slug][lang], html, count=1, flags=re.S)


def visitor_page(html, slug, lang, address, maps, fallback_source):
    site = VISITOR[slug]
    place, tagline, tips, highlight, arrival, question, answer = site[lang]
    operation = site["operations"]
    hours, fee, visit = operation[lang]
    official = operation["source"] or fallback_source
    area = site["area"]
    i = 0 if lang == "ja" else 1
    (discover, tips_title, feature, info, hours_title, fee_title, arrival_title, caution, sleep, faq_title, reviews,
     location, related, map_label, review_label, source_label, inn_label, name_label, type_label, address_label,
     visit_label, contact_label) = NAMES[lang]

    old = re.search(r'(<main id="main">\s*<section class="section"><div class="wrap">)(.*?)(</div></section>\s*</main>)', html, re.S)
    body = old[2]
    grouped = {}
    module = r'<section class="nearby-guide-module" aria-labelledby="(guide-[a-z-]+)">.*?</section>'
    modules = {x[1]:x[0] for x in re.finditer(module,body,re.S)}
    body = re.sub(module,"",body,flags=re.S)
    body = re.sub(r'<!-- nearby-(?:enrichment|faq):(?:start|end) -->',"",body)
    main_photo = re.search(r"<figure>.*?</figure>",body,re.S)[0]
    body = body.replace(main_photo,"",1)
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>",body,re.S)
    name = unescape(h1[1])
    before, after = body[:h1.start()],body[h1.end():]
    headings = list(re.finditer(r"<h2>(.*?)</h2>",after,re.S))
    intro = after[:headings[0].start()].strip()
    for index,h in enumerate(headings):
        end = headings[index+1].start() if index+1<len(headings) else len(after)
        content = after[h.end():end].strip()
        group = next((key for key,known in GROUPS.items() if h[1] in known), "heritage")
        grouped[group] = grouped.get(group,"") + content
    main_faqs = re.findall(r"<details>.*?</details>",grouped.get("faq",""),re.S)
    unfiled = re.sub(r"<details>.*?</details>","",grouped.get("faq",""),flags=re.S)
    confirmed = escape(maps)
    map_link = f'<a class="nearby-map" href="{confirmed}">{map_label}</a>'
    review_link = f'<a href="{confirmed}">{review_label}</a>'
    if slug == "nitchu-line-museum":
        hero_review = (f'<a href="{confirmed}">Google マップ 4.3 / 5（口コミ894件・2026年12月）</a>' if i==0
                       else f'<a href="{confirmed}">Google Maps 4.3/5 (894 reviews, December 2026)</a>')
    else:
        hero_review = review_link
    official_link = f'<a href="{escape(official)}">{source_label}</a>'
    phone = operation["phone"]
    rows = [(name_label,escape(name)),(type_label,escape(place)),(address_label,escape(address)),(visit_label,escape(visit))]
    if phone:
        rows.append((contact_label,f'<a href="tel:+81{phone[1:].replace("-","")}">{phone}</a>'))
    else:
        rows.append((contact_label,official_link))
    prefix = "/en" if i else ""
    neighbours = [s for s in REGION_NEARBY[area] if s!=slug][:3]
    links = "\n".join(f'<li><a href="{prefix}/nearby/{s}/">{escape(RELATED_NAMES[s][i])}</a></li>' for s in neighbours)
    more = section("guide-related", related, f'<ul>{links}</ul><p><a href="{prefix}/nearby/">{related}</a></p>')
    inn_url = "https://www.urabandai-inf.com/?cat=8" if area=="urabandai" else "https://www.kitakata-kanko.jp/?page_id=662"
    # The former body still supplies the detailed access, notices, review snapshot, captions and source links.
    sections = [
        f'<div class="visitor-hero">{before}{h1[0]}{paragraph(tagline)}<div class="visitor-hero-meta">{hero_review}<a href="#guide-hours">{escape(hours.split("。" if i==0 else ".")[0])}</a>{map_link}</div>{main_photo}</div>',
        section("guide-intro", discover, intro),
        section("guide-tips", tips_title, paragraph(tips)),
        section("guide-features", feature, paragraph(highlight)),
        modules["guide-about"],
        section("guide-facts", info, facts(rows)),
        section("guide-hours", hours_title, paragraph(hours)+grouped.get("timing","")+f"<p>{official_link}</p>"),
        section("guide-cost", fee_title, paragraph(fee)),
        section("guide-travel", arrival_title, paragraph(arrival)),
        modules["guide-history"].replace("</section>",grouped.get("heritage","")+"</section>"),
        modules["guide-walk"],
        section("guide-rules", caution, grouped.get("caution") or paragraph(tips)),
        modules["guide-photo"],
        modules.get("guide-gallery",""),
        section("guide-stay", sleep, paragraph(LODGING[area][i])+f'<p><a href="{inn_url}">{inn_label}</a></p>'),
        section("guide-faq", faq_title, "\n".join([*main_faqs,details(question,answer)])),
        section("guide-reviews", reviews, grouped.get("review","")+f"<p>{review_link}</p>"),
        section("guide-location", location, paragraph(address)+grouped.get("arrival","")+f"<p>{map_link} · {official_link}</p>"+grouped.get("source","")+unfiled),
        more,
    ]
    return html[:old.start(2)] + "\n" + "\n".join(sections) + "\n" + html[old.end(2):]
