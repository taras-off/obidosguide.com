#!/usr/bin/env python3
"""Static site generator for obidosguide.com (template: dubrovnikwalk.com / sangimignanoguide.com).

Sources:  content/<lang>/NN-slug.md   (front matter + Markdown, EN master + localizations)
          ui.py                       (interface strings, alt texts, menu labels for all languages)
Output:   public/                     (Cloudflare build output directory)

Rebuild:  python3 build.py            (pip install markdown pillow)

[text](#audio-lisbon|coimbra|porto|belem) -> the same window for another guide (see TOURS)
[text](#audio) in Markdown -> opener of the Bokun checkout for the Obidos audio walk
(obidost1, experience 1050678) through this site's own booking channel.
"""
import re, os, json, glob, html, datetime
import markdown
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
PUB = os.path.join(ROOT, 'public')
BASE = 'https://obidosguide.com'
CHANNEL = os.environ.get('BOKUN_CHANNEL', '600a6214-de5c-4d67-97dd-06cfbd2dc56a')   # Bokun booking channel "obidosguide.com" (id 466121, created 22 Dec 2026)
PRODUCT = '1050678'                                 # obidost1
SKU = 'obidost1'
TODAY = '2026-12-22'
SITE_NAME = 'Óbidos Guide'
ANALYTICS = False   # set True only once Zaraz + the consent banner are live: it brings back the "Cookie settings" link. Update legal/*.json (Analytics) at the same time
COOKIE_LINK = '<a href="#" onclick="if(window.zaraz&&zaraz.showConsentModal){{zaraz.showConsentModal();}}return false;">{}</a>'
HERO = ('castle-from-wall-768.webp', 'castle-from-wall-1600.webp')
PRODUCT_IMG = 'castle-wall-gate-1024.webp'

ALL_LANGS = ['en', 'es', 'de', 'it']   # the guide exists in these four languages only (ID codes, 22 Dec 2026)
LANGS = [l for l in ALL_LANGS if os.path.isdir(os.path.join(ROOT, 'content', l)) and glob.glob(os.path.join(ROOT, 'content', l, '*.md'))]
LANG_NAME = {'en': 'English', 'es': 'Español', 'de': 'Deutsch', 'it': 'Italiano'}

from ui import T, ALT, MENU_LABEL, QUICK, FAQ_H

def _img(fn):
    w, h = Image.open(os.path.join(PUB, 'img', fn)).size
    return (fn, w, h)
IMG = {k: _img(v) for k, v in {
 'castlewall': 'castle-from-wall-1024.webp', 'cactus': 'castle-cactus-1024.webp', 'walker': 'wall-walker-1024.webp',
 'towers': 'castle-towers-1024.webp', 'square': 'santa-maria-square-1024.webp', 'market': 'medieval-market-1024.webp',
 'tiles': 'porta-da-vila-tiles-1024.webp', 'bookshop': 'santiago-bookshop-1024.webp', 'lane': 'blue-yellow-lane-1024.webp',
 'stonehouse': 'stone-house-arch-1024.webp', 'albarra': 'albarra-tower-1024.webp', 'sardines': 'sardine-library-1024.webp',
 'wallroofs': 'rooftops-wall-1024.webp', 'aerial': 'aerial-1024.webp', 'roofs': 'rooftops-santa-maria-1024.webp',
 'gate': 'porta-da-vila-gate-800.webp', 'talhada': 'porta-talhada-800.webp', 'aqueduct': 'aqueduct-800.webp', 'ginja': 'ginja-sign-800.webp'}.items()}
PLACE = {   # slug: [(index of the H2 section, image key)]
 '':  [(2, 'wallroofs'), (4, 'towers'), (6, 'lane'), (10, 'roofs')],
 'obidos-self-guided-walking-tour': [(2, 'stonehouse'), (4, 'lane'), (5, 'walker')],
 'obidos-castle-walls-tickets': [(1, 'towers'), (2, 'market'), (4, 'wallroofs')],
 'how-to-visit-obidos': [(1, 'cactus'), (2, 'bookshop'), (4, 'ginja')],
 'things-to-see-in-obidos': [],
 'obidos-guided-vs-self-guided-tour': [(1, 'square'), (4, 'lane')],
 'best-time-to-visit-obidos': [(1, 'bookshop'), (3, 'market'), (6, 'castlewall')],
 'how-to-get-to-obidos-from-lisbon': [(1, 'aerial'), (5, 'aqueduct')],
}
SEE_SLUG = 'things-to-see-in-obidos'
SEE_PHOTOS = (('1', 'aqueduct'), ('2', 'tiles'), ('3', 'wallroofs'), ('4', 'lane'), ('6', 'square'), ('9', 'stonehouse'), ('11', 'sardines'), ('13', 'bookshop'), ('14', 'albarra'), ('15', 'towers'))
SELF_SLUG = 'obidos-self-guided-walking-tour'
DISC_NUMS = ('2', '3', '6', '11', '13', '15')
DISC_IMG = ('porta-da-vila-tiles-800.webp', 'rooftops-wall-800.webp', 'santa-maria-square-800.webp', 'ginja-sign-800.webp', 'santiago-bookshop-800.webp', 'castle-towers-800.webp')
_GYG = 'https://www.getyourguide.com/{loc}/?partner_id=0M4BUCG&amp;utm_medium=travel_agent'
PARTNERS = [   # (label, url, image): strings are in ui.py
 ('GetYourGuide', _GYG.format(loc='obidos-l675'), 'aerial-800.webp'),
 ('Booking.com', 'https://www.booking.com/searchresults.html?ss=%C3%93bidos%2C+Portugal&amp;aid=1437498&amp;label=obidosguide', 'albarra-tower-800.webp')]
TOURS = {'lisbon': '907069', 'coimbra': '979539', 'porto': '989418', 'belem': '889533'}   # other TouringBee guides in Portugal: Bokun experience ids
                                     # (lisbont2, coimbrat1, portot1, lisbont1). They open in the same checkout window, not on touringbee.com
def SIBLING(l): return 'https://sangimignanoguide.com/' + ('' if l == 'en' else l + '/')


# ---------------------------------------------------------------- helpers
def path_for(lang, slug):
    s = f'{slug}/' if slug else ''
    return f'/{s}' if lang == 'en' else f'/{lang}/{s}'

def bokun(lang, cls='btn bokunButton', text=None, campaign='article', product=None):
    product = product or PRODUCT
    q = f'?lang={lang}' if lang != 'en' else ''
    src = f'https://widgets.bokun.io/online-sales/{CHANNEL}/experience/{product}?partialView=1' + (f'&amp;lang={lang}' if lang != 'en' else '')
    href = f'https://widgets.bokun.io/online-sales/{CHANNEL}/experience/{product}{q}'
    return f'<a class="{cls}" href="{href}" data-src="{src}">{text or T[lang]["buy"]}</a>'

def parse(fn):
    s = open(fn, encoding='utf-8').read()
    fm, body = re.match(r'---\n(.*?)\n---\n(.*)', s, re.S).groups()
    meta = {}
    for line in fm.splitlines():
        m = re.match(r'(\w+):\s*"(.*?)"', line)
        if m: meta[m.group(1)] = m.group(2)
        else:
            m = re.match(r'(\w+):\s*(\S.*)$', line)
            if m: meta.setdefault(m.group(1), m.group(2).split('#')[0].strip().strip('"'))
    body = re.split(r'\n### (PRODUCTION NOTES|ЗАМЕТКИ ДЛЯ РЕДАКТОРА)', body)[0]
    body = re.sub(r'\n---\s*$', '\n', body.rstrip()) + '\n'
    slug = meta['slug'].strip('/')
    if slug.startswith(('es/', 'de/', 'it/')):
        slug = slug.split('/', 1)[1] if '/' in slug else ''
    meta['slug'] = slug
    return meta, body

def slugify(t):
    t = re.sub(r'<[^>]+>', '', t).lower()
    tr = str.maketrans({'а':'a','б':'b','в':'v','г':'g','д':'d','е':'e','ё':'e','ж':'zh','з':'z','и':'i','й':'y','к':'k','л':'l','м':'m','н':'n','о':'o','п':'p','р':'r','с':'s','т':'t','у':'u','ф':'f','х':'h','ц':'c','ч':'ch','ш':'sh','щ':'sch','ъ':'','ы':'y','ь':'','э':'e','ю':'yu','я':'ya'})
    t = t.translate(tr).replace('ł', 'l').replace('ß', 'ss')
    import unicodedata
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:60]

def text_of(h):
    return html.unescape(re.sub(r'<[^>]+>', '', h)).strip()

def fig_html(key, lang):
    fn, w, hh = IMG[key]
    cls = ' class="tall"' if hh > w else ''
    return f'<figure{cls}><img src="/img/{fn}" width="{w}" height="{hh}" loading="lazy" decoding="async" alt="{ALT[lang][key]}"></figure>\n'

# ---------------------------------------------------------------- body transform
def transform(body_md, lang, slug):
    h = markdown.markdown(body_md, extensions=['tables', 'sane_lists'])
    # H1 comes out of the hero, remove it from the body
    m = re.search(r'<h1>(.*?)</h1>', h, re.S); h1 = text_of(m.group(1)) if m else ''
    h = re.sub(r'<h1>.*?</h1>\s*', '', h, count=1, flags=re.S)
    h = h.replace('<hr />', '')
    # audio-guide links -> Bókun openers (inline) ; CTA-only paragraphs -> button
    def cta(m):
        txt = m.group(1)
        return f'<p class="ctawrap">{bokun(lang, "btn bokunButton", txt)}</p>'
    h = re.sub(r'<a href="#audio-(\w+)">(.*?)</a>', lambda m: bokun(lang, 'bokunButton', m.group(2), product=TOURS[m.group(1)]), h)
    h = re.sub(r'<p><a href="#audio">(.*?)</a></p>', cta, h)
    h = re.sub(r'<a href="#audio">(.*?)</a>',
               lambda m: bokun(lang, 'bokunButton inlinebuy', m.group(1)).replace('<a ', '<a target="_blank" rel="noopener" ', 1), h)
    # internal links: localize
    if lang != 'en':
        h = re.sub(r'href="/(?!' + lang + r'/)', f'href="/{lang}/', h)
    # external links
    def ext(m):
        url = m.group(1)
        if 'bokun.io' in url: return m.group(0)
        sponsored = any(k in url for k in ('tiqets.com', 'getyourguide.com', 'booking.com', 'headout.com'))
        url = localize_ota(url, lang)
        rel = 'noopener sponsored' if sponsored else 'noopener'
        return f'<a href="{url}" target="_blank" rel="{rel}"'
    h = re.sub(r'<a href="(https?://[^"]+)"', ext, h)
    # tables
    h = h.replace('<table>', '<div class="tablewrap"><table class="cmp">').replace('</table>', '</table></div>')
    h = re.sub(r'<thead>\s*<tr>\s*(<th>\s*</th>\s*)+</tr>\s*</thead>', '', h)   # empty header rows (key/value tables)
    # quick answer box: first paragraph starting with bold "Quick answer:"/"Коротко:"
    h = re.sub(r'<p><strong>(' + re.escape(QUICK[lang]) + r')</strong>(.*?)</p>',
               r'<div class="quick"><p><strong>\1</strong>\2</p></div>', h, count=1, flags=re.S)
    # H2 ids + ToC + FAQ
    toc = []
    def hid(m):
        t = m.group(1); i = slugify(t)
        toc.append((i, text_of(t)))
        return f'<h2 id="{i}">{t}</h2>'
    h = re.sub(r'<h2>(.*?)</h2>', hid, h)
    # FAQ: paragraphs "<strong>Q?</strong>\nA" inside the FAQ section
    faq = []
    fm = re.search(r'(<h2 id="[^"]+">(' + re.escape(FAQ_H[lang]) + r')</h2>)(.*?)(?=<h2 )', h, re.S)
    if fm:
        block = fm.group(3); items = []
        for q, a in re.findall(r'<p><strong>(.*?)</strong>\s*(.*?)</p>', block, re.S):
            faq.append((text_of(q), text_of(a)))
            items.append(f'<details class="faq"><summary>{q}</summary><p>{a.strip()}</p></details>')
        h = h.replace(fm.group(0), fm.group(1) + '\n' + '\n'.join(items) + '\n')
    # images after the n-th H2 section (before the next H2)
    places = PLACE.get(slug, [])
    if slug == SEE_SLUG:
        places = []
    parts = re.split(r'(?=<h2 id=)', h)
    for idx, key in sorted(places, reverse=True):
        if idx < len(parts):
            parts[idx] += fig_html(key, lang)
    h = ''.join(parts)
    if slug == SEE_SLUG:
        # put photos beside the sections they show (after the section heading's text, before the next H2)
        for num, key in SEE_PHOTOS:
            mm = re.search(r'<h2 id="' + num + r'-[^"]*">', h)
            if mm:
                fig = fig_html(key, lang)
                endp = h.find('</p>', mm.end())
                if endp > 0: h = h[:endp + 4] + '\n' + fig + h[endp + 4:]
    if slug:   # articles: the audio-guide block right after the introduction
        first = re.search(r'<h2 id=', h)
        if first: h = h[:first.start()] + product_block(lang) + h[first.start():]
    return h1, h, toc, faq

ICON = {
 'off': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M2 2l20 20"/><path d="M5 12.5a11 11 0 0 1 14 0"/><path d="M8.5 16a6 6 0 0 1 7 0"/><circle cx="12" cy="19.5" r="1"/></svg>',
 'pin': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 21s-7-6-7-11a7 7 0 0 1 14 0c0 5-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/></svg>',
 'route': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="6" cy="19" r="2"/><circle cx="18" cy="5" r="2"/><path d="M8 19h7a3 3 0 0 0 0-6H9a3 3 0 0 1 0-6h7"/></svg>',
 'globe': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18"/></svg>',
 'phone': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="7" y="3" width="10" height="18" rx="2"/><line x1="11" y1="18" x2="13" y2="18"/></svg>',
 'clock': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
}
FEAT_ICONS = ['off', 'pin', 'route', 'globe', 'phone', 'clock']
CHIP_ICONS = ['pin', 'off', 'globe', 'clock', 'phone']

def product_block(lang, uid='pc'):
    t = T[lang]
    feats = ''.join(f'<li>{ICON[i]} {f}</li>' for i, f in zip(FEAT_ICONS, t['pc_f']))
    return f'''<div class="product-card" id="product">
<img class="pc-img" width="1024" height="683" loading="lazy" decoding="async" src="/img/{PRODUCT_IMG}" alt="{t["pc_alt"]}">
<div class="pc-body">
<div class="pc-rating"><b>{t["pc_rating"]}</b> · {t["pc_users"]}</div>
<h3>{t["pc_title"]}<span class="badge">{t["pc_badge"]}</span></h3>
<div class="pc-price">{t["pc_price"]} <small>{t["pc_access"]}</small></div>
<ul class="features">{feats}</ul>
<div class="pc-btns">{bokun(lang, "btn bokunButton", t["pc_buy"])}<button type="button" class="btn outline" onclick="var a=document.getElementById('{uid}-audio');a.paused?a.play():a.pause();">{t["pc_demo"]}</button></div>
<p class="pc-note">{t["pc_note"]}</p>
<audio id="{uid}-audio" preload="none" src="/audio/{SKU}_{lang}_intro.mp3"></audio>
</div></div>
'''

def product_card(lang):
    t = T[lang]
    return f'''<div class="tbcard" id="product">
<img src="/img/castle-wall-gate-800.webp" width="132" height="96" loading="lazy" alt="" class="tbthumb">
<div><p class="tbh">{t["card_h"]}</p>
<p>{t["card_p"]}</p>
<p class="tbmeta">{t["card_meta"]}</p>
{bokun(lang, "btn bokunButton", t["buy"])}</div>
</div>
'''

# ---------------------------------------------------------------- chrome
CSS = open(os.path.join(ROOT, 'site.css'), encoding='utf-8').read()

def header(lang, slug, menu, paths=None):
    t = T[lang]; root = path_for(lang, '')
    items = '\n'.join(f'<a href="{path_for(lang, s)}">{html.escape(lbl)}</a>' for s, lbl in menu if s)
    nav = ''.join('<a%s href="%s" hreflang="%s">%s</a>' % (' class="on"' if l == lang else '', (paths[l] if paths else path_for(l, slug)), l, l.upper()) for l in LANGS)
    return f'''<a class="skip" href="#main">{t["skip"]}</a><header class="top"><div class="wrap topbar">
<a class="brand" href="{root}"><img src="/img/logo.png" width="34" height="34" alt="Óbidos Guide logo">{t["brand_a"]}<span>{t["brand_b"]}</span></a>
<div class="navr"><details class="menu"><summary>{t["guides"]} ▾</summary><div class="dropdown">
{items}
<a class="all" href="{root}guides/">{t["all_guides"]} &rarr;</a>
</div></details>
<nav class="lang">{nav}</nav></div>
</div></header>'''

def footer(lang):
    t = T[lang]; root = path_for(lang, '')
    langs = ''.join(f'<a href="{path_for(l, "")}">{LANG_NAME[l]}</a>' for l in LANGS)
    pp = '/privacy-policy' if lang == 'en' else f'/{lang}/privacy-policy'
    ad = '/affiliate-disclosure' if lang == 'en' else f'/{lang}/affiliate-disclosure'
    return f'''<footer><div class="wrap"><div class="fcols">
<div><div class="fbrand">{t["brand_a"]}<span>{t["brand_b"]}</span></div><p class="small">{t["project"]}</p></div>
<div><h3>{t["explore"]}</h3><a href="{root}{SELF_SLUG}/">{t["app"]}</a><a href="{root}guides/">{t["all_guides"]}</a><a href="{SHOP.get(lang, SHOP["en"])}" target="_blank" rel="noopener">{t["all_tours"]}</a></div>
<div><h3>{t["legal"]}</h3><a href="{pp}">{t["privacy"]}</a><a href="https://touringbee.com/terms-and-conditions-of-use/" target="_blank" rel="noopener">{t["terms"]}{"" if lang == "en" else " (EN)"}</a><a href="{ad}">{t["disclosure"]}</a>{COOKIE_LINK.format(t["cookies"]) if ANALYTICS else ""}</div>
<div><h3>{t["contact"]}</h3><a href="mailto:info@touringbee.com">info@touringbee.com</a><a href="https://www.instagram.com/touringbeeapp" target="_blank" rel="noopener">Instagram</a></div>
<div><h3>{t["languages"]}</h3>{langs}</div>
</div>
<div class="fbottom">© 2026 {SITE_NAME} · TouringBee Limited<div class="small">{t["footer_note"]}</div></div>
</div></footer>'''

BOKUN_JS = """<script>/* Bókun engine: lazy (first interaction or 3 s), never on load; first tap on mobile is caught and replayed */
(function(){var st=0,q=null;function load(){if(st)return;st=1;var s=document.createElement('script');s.async=true;
s.src='https://widgets.bokun.io/assets/javascripts/apps/build/BokunWidgetsLoader.js?bookingChannelUUID=%s';
s.onload=function(){st=2;if(q){var el=q;q=null;setTimeout(function(){el.click();},700);}};document.body.appendChild(s);}
['mouseover','touchstart','scroll','keydown','pointerdown'].forEach(function(e){window.addEventListener(e,load,{once:true,passive:true});});setTimeout(load,3000);
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a.bokunButton');if(!a||st===2||a.dataset.tbq)return;
e.preventDefault();a.dataset.tbq='1';q=a;load();setTimeout(function(){if(q===a){q=null;window.location.href=a.href;}},5000);},true);})();</script>""" % CHANNEL

def sticky(lang):
    t = T[lang]
    return f'''<div class="stickybuy" id="stickybuy"><div class="p">{t["sticky_title"]} <small>{t["sticky_sub"]}</small></div>{bokun(lang, "btn bokunButton", t["buy_short"])}</div>
<script>(function(){{var b=document.getElementById('stickybuy');var f=document.querySelector('footer'),fv=false;if(f&&'IntersectionObserver' in window){{new IntersectionObserver(function(e){{fv=e[0].isIntersecting;s();}}).observe(f);}}function s(){{b.classList.toggle('show',window.scrollY>700&&!fv)}}window.addEventListener('scroll',s,{{passive:true}});s();}})();</script>'''

def head(lang, slug, title, desc, jsonld, langs_avail, og_type='article', noindex=False):
    url = BASE + path_for(lang, slug)
    alts = '\n'.join(f'<link rel="alternate" hreflang="{l}" href="{BASE}{path_for(l, slug)}">' for l in langs_avail)
    alts += f'\n<link rel="alternate" hreflang="x-default" href="{BASE}{path_for("en", slug)}">'
    rob = '<meta name="robots" content="noindex">\n' if noindex else ''
    return f'''<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
{rob}<link rel="canonical" href="{url}">
{alts}
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/img/{HERO[1]}">
<meta property="og:locale" content="{lang}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" href="/favicon-32.png">
<link rel="apple-touch-icon" href="/favicon-180.png">
<link rel="preload" as="image" href="/img/{HERO[0]}" media="(max-width:767px)">
<link rel="preload" as="image" href="/img/{HERO[1]}" media="(min-width:768px)">
<style>{CSS}</style>
<script type="application/ld+json">{jsonld}</script>
<script>window.zaraz&&zaraz.set&&zaraz.set('__zarazConsentLanguage','{lang}',{{scope:'persist'}});</script></head>
<body>
'''

def jsonld(lang, slug, title, desc, h1, faq, crumbs, is_pillar):
    url = BASE + path_for(lang, slug)
    g = [{"@type": "Article", "@id": url + "#article", "headline": h1, "description": desc, "inLanguage": lang,
          "url": url, "mainEntityOfPage": url, "image": BASE + "/img/" + HERO[1],
          "datePublished": TODAY, "dateModified": TODAY,
          "author": {"@type": "Person", "name": "Eugene", "worksFor": {"@type": "Organization", "name": "TouringBee"}},
          "publisher": {"@type": "Organization", "name": "TouringBee", "url": "https://touringbee.com/", "logo": {"@type": "ImageObject", "url": BASE + "/favicon-180.png"}}},
         {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + u} for i, (n, u) in enumerate(crumbs)]}]
    if faq:
        g.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    if is_pillar:
        g.append({"@type": "Product", "name": T[lang]['pc_title'],
                  "description": T[lang]['card_p'], "image": BASE + "/img/" + PRODUCT_IMG, "sku": SKU,
                  "brand": {"@type": "Brand", "name": "TouringBee"},
                  "offers": {"@type": "Offer", "price": "9.99", "priceCurrency": "EUR", "availability": "https://schema.org/InStock",
                             "url": url}})
    return json.dumps({"@context": "https://schema.org", "@graph": g}, ensure_ascii=False)

# ---------------------------------------------------------------- pages
def tour_cards(lang, keys):
    """Cards of our other audio walks in Portugal (Lisbon, Coimbra, Porto and Belém)."""
    t = T[lang]
    return ''.join(f'<div class="tour"><div class="t-body"><div class="plabel">TouringBee</div><h3>{t["mt"][k][0]}</h3><p>{t["mt"][k][1]}</p><div class="meta">{t["mt_meta"]}</div>{bokun(lang, "btn outline bokunButton", t["mt_btn"], product=TOURS[k])}</div></div>' for k in keys)

def landing(lang, bodyhtml, toc):
    t = T[lang]
    root = path_for(lang, '')
    chips = ''.join(f'<div>{ICON[i]} {c}</div>' for i, c in zip(CHIP_ICONS, t['chips']))
    m = re.search(r'<h2 id="[^"]+">(' + re.escape(FAQ_H[lang]) + r')</h2>', bodyhtml)
    main_part, tail = (bodyhtml[:m.start()], bodyhtml[m.start():]) if m else (bodyhtml, '')
    parts = re.split(r'(?=<h2 id=)', main_part)
    # parts: 0 intro, 1 at a glance, 2 why, 3 what to see, 4 tickets, 5 how long, 6 when, 7 before you go,
    #        8 guided vs self, 9 getting there, 10 where to stay, 11 tips, 12 mistakes
    assert len(parts) == 13, (lang, len(parts))
    # "at a glance" table -> fact tiles
    def tiles(sec):
        rows = re.findall(r'<tr>\s*<td><strong>(.*?)</strong></td>\s*<td>(.*?)</td>\s*</tr>', sec, re.S)
        if not rows: return sec
        grid = '<div class="facts">' + ''.join(f'<div class="fact"><div class="fk">{k}</div><div class="fv">{v}</div></div>' for k, v in rows) + '</div>'
        return re.sub(r'<div class="tablewrap">.*?</div>|<table>.*?</table>', grid, sec, count=1, flags=re.S)
    parts[1] = tiles(parts[1])
    tocs = ''.join(f'<li><a href="#{i}">{html.escape(x)}</a></li>' for i, x in toc)
    see = root + SEE_SLUG + '/'
    disc = ''.join(f'<a class="stop" href="{see}#{SEE_ANCHOR[lang].get(n, "")}"><img width="800" height="533" loading="lazy" decoding="async" src="/img/{img}" alt=""><div class="s-body"><h3>{h}</h3><p>{p}</p></div></a>' for img, (h, p), n in zip(DISC_IMG, t['d'], DISC_NUMS))
    steps = ''.join(f'<div class="step"><h3>{a}</h3><p>{b}</p></div>' for a, b in t['how'])
    def pcard(i):
        (lab, u, img), (h, meta, btn) = PARTNERS[i], t['pa'][i]
        return f'<div class="partner inline"><img width="800" height="533" loading="lazy" src="/img/{img}" alt=""><div class="p-body"><div class="plabel">{lab} · {t["ad"]}</div><h3>{h}</h3><div class="meta">{meta}</div><a class="btn outline" href="{localize_ota(u, lang)}" target="_blank" rel="noopener sponsored">{btn}</a></div></div>'
    tours = tour_cards(lang, t['mt'])
    sib = f'<p class="center sib">{t["sib"]} <a href="{SIBLING(lang)}" target="_blank" rel="noopener">San Gimignano Guide</a></p>'
    au = ''.join(f'<p>{p}</p>' for p in t['au_p'])
    def prose(*xs): return '<section class="land"><div class="wrap prose">' + ''.join(xs) + '</div></section>\n'
    return f"""<div class="hero"><div class="wrap">
<div class="rating">{t["h_rating"]}</div>
<h1>{html.escape(H1_CACHE[lang])}</h1>
<p class="hsub">{t["h_sub"]}</p>
<div class="hbtns2">
{bokun(lang, "btn big bokunButton", t["h_buy"])}
<a class="btn ghost" href="#preview" onclick="var a=document.getElementById('pv-audio');if(a){{a.play();}}">{t["h_preview"]}</a>
<a class="btn ghost" href="#inside">{t["h_inside"]}</a>
</div></div></div>
<div id="preview" class="preview"><h2>{t["pv_h"]}</h2><p>{t["pv_p"]}</p><audio id="pv-audio" controls preload="none" src="/audio/{SKU}_{lang}_intro.mp3"></audio></div>
<section id="inside" class="land"><div class="wrap center">
<h2>{t["in_h"]}</h2>
<p class="lead">{t["in_p"]}</p>
<div class="hl">{chips}</div>
{product_block(lang, "home")}
</div></section>
{prose('<details class="toc"><summary>' + t["toc"] + '</summary><ol>' + tocs + '</ol></details>', parts[0], parts[1], parts[2])}<section class="land alt"><div class="wrap">
<h2>{t["d_h"]}</h2><p>{t["d_p"]}</p>
<div class="grid">{disc}</div>
<p class="center" style="margin-top:22px">{bokun(lang, "btn bokunButton", t["pc_buy"] + " — " + t["pc_price"])}</p>
</div></section>
{prose(parts[3], parts[4], parts[5], parts[6])}<section class="land alt"><div class="wrap prose memo">{parts[7]}</div></section>
{prose(parts[8])}<section id="how" class="land"><div class="wrap">
<h2>{t["how_h"]}</h2>
<div class="steps">{steps}</div>
<p class="center" style="margin-top:22px">{bokun(lang, "btn bokunButton", t["how_btn"])}</p>
</div></section>
{prose(parts[9], pcard(0))}<section id="more-tours" class="land alt"><div class="wrap">
<h2>{t["mt_h"]}</h2><p>{t["mt_p"]}</p>
<div class="tours">{tours}</div>
{sib}
</div></section>
{prose(parts[10], pcard(1), parts[11], parts[12])}{prose(tail)}<section class="land"><div class="wrap prose">
<h2>{t["au_h"]}</h2>
<div class="authorbox"><img src="/img/author-eugene.webp" width="104" height="104" loading="lazy" alt="Eugene"><div>{au}</div></div>
<p class="disc">{t["aff_line"]}</p>
</div></section>
<section class="final"><div class="wrap">
<h2>{t["fi_h"]}</h2><p>{t["fi_p"]}</p>
{bokun(lang, "btn bokunButton", t["fi_btn"])}
</div></section>
"""

H1_CACHE = {}
SHOP = {'en': 'https://touringbee.com/shop-tbee/', 'ru': 'https://touringbee.com/ru/shop-tbee-ru/', 'es': 'https://touringbee.com/es/shop-tbee-es/',
        'fr': 'https://touringbee.com/fr/shop-tbee-fr/', 'de': 'https://touringbee.com/de/shop-tbee-de/', 'pl': 'https://touringbee.com/pl/shop-tbee-pl/'}
def _see_anchors(lang):
    out = {}
    fn = os.path.join(ROOT, 'content', lang, '05-things-to-see.md')
    for line in open(fn, encoding='utf-8'):
        m = re.match(r'## (\d+)\. ', line)
        if m: out[m.group(1)] = slugify(line[3:].strip())
    return out
class _SA(dict):
    def __missing__(self, k):
        v = self[k] = _see_anchors(k); return v
SEE_ANCHOR = _SA()

def write(rel, s):
    p = os.path.join(PUB, rel.lstrip('/'))
    if p.endswith('/'): p += 'index.html'
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(s)

def build_lang(lang, arts, menu):
    t = T[lang]
    for meta, body, langs_avail in arts:
        slug = meta['slug']; is_pillar = slug == ''
        h1, bodyhtml, toc, faq = transform(body, lang, slug)
        if is_pillar: H1_CACHE[lang] = h1
        crumbs = [(t['home'], path_for(lang, ''))] + ([] if is_pillar else [(h1, path_for(lang, slug))])
        ld = jsonld(lang, slug, meta['seo_title'], meta['meta'], h1, faq, crumbs, is_pillar)
        out = head(lang, slug, meta['seo_title'], meta['meta'], ld, langs_avail, og_type='website' if is_pillar else 'article')
        out += header(lang, slug, menu) + '\n<main id="main">\n'
        tocs = ''.join(f'<li><a href="#{i}">{html.escape(x)}</a></li>' for i, x in toc)
        if is_pillar:
            out += landing(lang, bodyhtml, toc)
            out += f'''</main>
{footer(lang)}
{sticky(lang)}
{BOKUN_JS}
</body></html>
'''
            write(path_for(lang, slug), out)
            continue
        else:
            out += f'''<div class="arthero"><div class="wrap">
<div class="crumbs"><a href="{path_for(lang, "")}">{t["home"]}</a> › {html.escape(h1)}</div>
<h1>{html.escape(h1)}</h1>
<p class="byline">{t["byline"]}</p>
<div class="hbtns">{bokun(lang, "btn bokunButton", t["buy"])}
<a class="btn outline" href="{path_for(lang, '') + '#preview'}">{t["listen"]}</a></div>
</div></div>
'''
        out += f'''<div class="wrap prose">
<details class="toc"><summary>{t["toc"]}</summary><ol>{tocs}</ol></details>
{bodyhtml}
</div>
<section class="land alt"><div class="wrap">
<h2>{t["mt_h"]}</h2><p>{t["mt_p"]}</p>
<div class="tours three">{tour_cards(lang, ("lisbon", "coimbra", "porto"))}</div>
<p class="disc">{t["aff_line"]}</p>
</div></section>
</main>
{footer(lang)}
{sticky(lang)}
{BOKUN_JS}
</body></html>
'''
        write(path_for(lang, slug), out)
    # guides index
    items = ''.join(f'<li><a href="{path_for(lang, s)}">{html.escape(l)}</a></li>' for s, l in menu)
    ld = json.dumps({"@context": "https://schema.org", "@type": "CollectionPage", "name": t['guides_h1'], "url": BASE + path_for(lang, 'guides'), "inLanguage": lang}, ensure_ascii=False)
    out = head(lang, 'guides', t['guides_title'] + ' | TouringBee', t['guides_desc'], ld, LANGS, 'website')
    out += header(lang, 'guides', menu) + f'''<main id="main"><div class="arthero"><div class="wrap"><h1>{t["guides_h1"]}</h1><p>{t["guides_desc"]}</p></div></div>
<div class="wrap prose"><ul class="related">{items}</ul>{product_block(lang)}</div></main>{footer(lang)}{BOKUN_JS}</body></html>'''
    write(path_for(lang, 'guides'), out)

def legal_alts(lp):
    return '\n'.join(f'<link rel="alternate" hreflang="{l}" href="{BASE}{p}">' for l, p in lp.items()) + f'\n<link rel="alternate" hreflang="x-default" href="{BASE}{lp["en"]}">'

def legal_pages():
    for lang in LANGS:
        pre = '' if lang == 'en' else f'/{lang}'
        src = os.path.join(ROOT, 'legal', f'{lang}.json')
        if not os.path.exists(src): src = os.path.join(ROOT, 'legal', 'en.json')
        L = json.load(open(src, encoding='utf-8'))
        for key in ('privacy', 'disclosure'):
            page = L[key]; fn = 'privacy-policy.html' if key == 'privacy' else 'affiliate-disclosure.html'
            url = BASE + f'{pre}/{fn[:-5]}'
            lp = {l: ('' if l == 'en' else '/' + l) + '/' + fn[:-5] for l in LANGS}
            out = f'''<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(page["title"])} | {SITE_NAME}</title><meta name="description" content="{html.escape(page["title"])}"><link rel="canonical" href="{url}">
{legal_alts(lp)}
<link rel="icon" href="/favicon.ico" sizes="any"><style>{CSS}</style><script>window.zaraz&&zaraz.set&&zaraz.set('__zarazConsentLanguage','{lang}',{{scope:'persist'}});</script></head><body>
{header(lang, "", MENU[lang], lp)}<main id="main"><div class="arthero"><div class="wrap"><h1>{html.escape(page["title"])}</h1></div></div><div class="wrap prose">{page["html"]}</div></main>{footer(lang)}</body></html>'''
            write(f'{pre}/{fn}', out)

MENU = {}

def localize_ota(url, lang):
    """Point partner links at the reader's language version."""
    if lang == 'en': return url
    url = re.sub(r'(https://www\.getyourguide\.com/)(?![a-z]{2}-[a-z]{2}/)', rf'\g<1>{lang}-{lang}/', url)
    url = re.sub(r'(https://www\.tiqets\.com/)en/', rf'\g<1>{lang}/', url)
    url = re.sub(r'(https://www\.booking\.com/[^?"]*?)(?:\.[a-z]{2})?\.html', rf'\1.{lang}.html', url)
    return url

def main():
    if not re.fullmatch(r'[0-9a-f-]{36}', CHANNEL or ''):
        raise SystemExit('Set BOKUN_CHANNEL (the obidosguide.com Bókun booking channel UUID) before building.')
    arts_by_lang = {}
    for lang in LANGS:
        arts = []
        for fn in sorted(glob.glob(os.path.join(ROOT, 'content', lang, '*.md'))):
            meta, body = parse(fn)
            arts.append((meta, body))
        arts_by_lang[lang] = arts
    slugs_by_lang = {l: {m['slug'] for m, _ in a} for l, a in arts_by_lang.items()}
    for lang, arts in arts_by_lang.items():
        menu = []
        for meta, body in arts:
            h1 = re.search(r'^# (.+)$', body, re.M).group(1)
            short = meta.get('menu') or h1.split(':')[0] if meta['slug'] else None
            if meta['slug']: menu.append((meta['slug'], MENU_LABEL[lang].get(meta['slug'], h1)))
        MENU[lang] = menu
    for lang, arts in arts_by_lang.items():
        triples = [(m, b, [l for l in LANGS if m['slug'] in slugs_by_lang[l]]) for m, b in arts]
        build_lang(lang, triples, MENU[lang])
    legal_pages()
    # 404
    t = T['en']
    for l in LANGS:
        tl = T[l]; root = path_for(l, '')
        write(('/404.html' if l == 'en' else f'/{l}/404.html'), f'''<!DOCTYPE html><html lang="{l}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{tl["nf_title"]}</title><meta name="robots" content="noindex"><style>{CSS}</style><script>window.zaraz&&zaraz.set&&zaraz.set('__zarazConsentLanguage','{l}',{{scope:'persist'}});</script></head><body>{header(l, "", MENU[l])}<main id="main"><div class="wrap prose"><h1>{tl["nf_title"]}</h1><p>{tl["nf_p"]} <a href="{root}">{SITE_NAME}</a></p></div></main>{footer(l)}</body></html>''')
    # sitemap
    urls = []
    for lang, arts in arts_by_lang.items():
        for m, _ in arts + [({'slug': 'guides'}, None)]:
            s = m['slug']
            av = [l for l in LANGS if s == 'guides' or s in slugs_by_lang[l]]
            alts = ''.join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{BASE}{path_for(l, s)}"/>' for l in av)
            alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{BASE}{path_for("en", s)}"/>'
            urls.append(f'<url><loc>{BASE}{path_for(lang, s)}</loc><lastmod>{TODAY}</lastmod>{alts}</url>')
    for name in ('privacy-policy', 'affiliate-disclosure'):
        lp = {l: ('' if l == 'en' else '/' + l) + '/' + name for l in LANGS}
        alts = ''.join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{BASE}{p}"/>' for l, p in lp.items()) + f'<xhtml:link rel="alternate" hreflang="x-default" href="{BASE}{lp["en"]}"/>'
        urls += [f'<url><loc>{BASE}{p}</loc><lastmod>{TODAY}</lastmod>{alts}</url>' for p in lp.values()]
    write('/sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + '\n'.join(urls) + '\n</urlset>\n')
    write('/robots.txt', f'User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n')
    lines = ['# Óbidos Guide', '', '> Independent guide to visiting Óbidos, Portugal, on your own: the free town walls and castle grounds, museum and church hours, festival tickets and dates, the quiet hours, the bus from Lisbon and parking, plus the TouringBee self-guided audio walk (25 stops, about 1 hour of audio, about 1.5 hours of walking, €9.99, offline, in English, Spanish, German and Italian).', '']
    for lang in LANGS:
        lines.append(f'## {LANG_NAME[lang]}')
        lines.append(f'- [{T[lang]["home"]}]({BASE}{path_for(lang, "")})')
        for s, l in MENU[lang]: lines.append(f'- [{l}]({BASE}{path_for(lang, s)})')
        lines.append('')
    write('/llms.txt', '\n'.join(lines))
    print('built:', LANGS)

if __name__ == '__main__':
    main()
