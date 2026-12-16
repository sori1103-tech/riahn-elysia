# -*- coding: utf-8 -*-
"""리안헤어 엘리시아점 블로그 게시 스크립트

posts.json 에 미리 써 둔 글 중 '오늘(한국 시간) 이전 날짜' 글만 홈페이지에 올린다.
GitHub Actions 가 매일 아침 이 스크립트를 실행해 하루 1개씩 새 글이 공개된다.
  python .github/blog/blog.py            → 오늘 날짜 기준으로 블로그 페이지·sitemap·rss 갱신
  python .github/blog/blog.py --new      → 새로 공개된 글 주소만 출력 (IndexNow 알림용)
"""
import datetime, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = os.environ.get("BLOG_TODAY") or datetime.datetime.now(KST).strftime("%Y-%m-%d")   # BLOG_TODAY: 시험용

LAY = json.load(open(os.path.join(HERE, "layout.json"), encoding="utf-8"))
POSTS = json.load(open(os.path.join(HERE, "posts.json"), encoding="utf-8"))
D = LAY["domain"]
CATS = LAY["cats"]            # {"recommend": "미용실 추천", ...}
WHO = LAY["who"]              # {"sori": {"name": "소리 원장", "img": "designer-sori.jpg"}, ...}

def e(s): return html.escape(s, quote=True)
def dot(d): y, m, dd = d.split("-"); return f"{y}. {int(m)}. {int(dd)}"
def ld(o): return '<script type="application/ld+json">\n' + json.dumps(o, ensure_ascii=False, indent=2) + "\n</script>"
def write(rel, text):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    old = open(p, encoding="utf-8").read() if os.path.exists(p) else None
    if old != text:
        open(p, "w", encoding="utf-8", newline="\n").write(text)

pub = [p for p in POSTS if p["date"] <= TODAY]
pub.sort(key=lambda p: (p["date"], p["seq"]), reverse=True)

def page(depth, slug, title, desc, lds, og_img=None, og_type="website"):
    h = LAY[f"head_{depth}"].replace("@@SLUG@@", slug).replace("@@TITLE@@", e(title)).replace("@@DESC@@", e(desc))
    h = h.replace("@@EXTRA@@", "\n".join(ld(x) for x in lds) + f'\n<link rel="alternate" type="application/rss+xml" title="{e(LAY["site"])} 블로그" href="{"../" * depth}rss.xml">')
    if og_img:
        h = h.replace(f'content="{D}/images/hero-poster.jpg"', f'content="{D}/images/{og_img}"')
    if og_type != "website":
        h = h.replace('<meta property="og:type" content="website">', f'<meta property="og:type" content="{og_type}">')
    return h + LAY[f"header_{depth}"]

def card(p, R):
    who = " · ".join(WHO[w]["name"] for w in p["who"])
    return (f'<article class="post-card" data-cat="{p["cat"]}" data-who="{" ".join(p["who"])}"><a href="{R}blog/{p["slug"]}/">'
            f'<img src="{R}images/{p["cover"]}" alt="{e(p["cover_alt"])}" width="900" height="1200" loading="lazy" decoding="async">'
            f'<div class="post-card-body"><p class="post-card-meta">{CATS[p["cat"]]} · <time datetime="{p["date"]}">{dot(p["date"])}</time> · {e(who)}</p>'
            f'<h3>{e(p["title"])}</h3><p>{e(p["desc"])}</p></div></a></article>')

def webpage(u, name, img="store-main.jpg", w=1600, hh=1200):
    return {"@context": "https://schema.org", "@type": "WebPage", "@id": u + "#webpage", "url": u, "name": name, "inLanguage": "ko",
            "primaryImageOfPage": {"@type": "ImageObject", "url": f"{D}/images/{img}", "contentUrl": f"{D}/images/{img}", "width": w, "height": hh}}

# ── 블로그 목록 /blog/
LIST_T = LAY["list_title"]; LIST_D = LAY["list_desc"]; LU = f"{D}/blog/"
used = [w for w in WHO if any(w in p["who"] for p in pub)]
cat_f = '<input type="radio" name="bcat" id="bc-all" checked><label for="bc-all">전체</label>' + "".join(
    f'<input type="radio" name="bcat" id="bc-{k}"><label for="bc-{k}">{v}</label>' for k, v in CATS.items())
who_f = '<input type="radio" name="bwho" id="bw-all" checked><label class="who-all" for="bw-all">모든 디자이너</label>' + "".join(
    f'<input type="radio" name="bwho" id="bw-{w}"><label for="bw-{w}"><img src="../images/{WHO[w]["img"]}" alt="{e(LAY["site"])} {e(WHO[w]["name"])}" width="32" height="32" loading="lazy">{e(WHO[w]["name"])}</label>' for w in used)
lds = [{"@context": "https://schema.org", "@type": "Blog", "name": f'{LAY["site"]} 블로그', "url": LU, "inLanguage": "ko",
        "publisher": {"@type": "HairSalon", "name": LAY["site"], "url": f"{D}/"},
        "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": f'{LU}{p["slug"]}/', "datePublished": p["date"],
                      "image": f'{D}/images/{p["cover"]}'} for p in pub]},
       webpage(LU, LIST_T),
       {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
           {"@type": "ListItem", "position": 1, "name": "홈", "item": f"{D}/"},
           {"@type": "ListItem", "position": 2, "name": "블로그", "item": LU}]}]
out = page(1, "", LIST_T, LIST_D, lds)
out += f'''
<div class="page-head">
  <div class="eyebrow">Blog</div>
  <h1>블로그</h1>
  <p>{e(LAY["list_lead"])}</p>
  <nav class="breadcrumb" aria-label="현재 위치"><a href="../">홈</a><span class="sep">/</span><span>블로그</span></nav>
</div>

<section class="blog">
  <div class="wrap">
    <h2 class="sr-only">블로그 글 목록</h2>
    <div class="blog-filter" role="group" aria-label="분류">
      {cat_f}
    </div>
    <div class="blog-filter blog-who" role="group" aria-label="디자이너">
      {who_f}
    </div>
    <div class="blog-grid">
      {chr(10).join("      " + card(p, "../") for p in pub).lstrip()}
    </div>
  </div>
</section>
'''
out += LAY["footer_1"]
write("blog/index.html", out)

# ── 글 페이지 /blog/{slug}/
for p in pub:
    u = f'{LU}{p["slug"]}/'
    imgs = [f"{D}/images/{x}" for x in re.findall(r'src="@@R@@images/([^"]+)"', p["body"])] or [f'{D}/images/{p["cover"]}']
    who = [WHO[w]["name"] for w in p["who"]]
    lds = [{"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "description": p["desc"], "image": imgs,
            "datePublished": p["date"], "dateModified": p["date"], "inLanguage": "ko", "mainEntityOfPage": u,
            "author": [{"@type": "Person", "name": n, "worksFor": {"@type": "HairSalon", "name": LAY["site"]}} for n in who],
            "publisher": {"@type": "Organization", "name": LAY["site"], "logo": {"@type": "ImageObject", "url": f"{D}/images/logo.png"}}},
           webpage(u, p["seo_title"]),
           {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
               {"@type": "ListItem", "position": 1, "name": "홈", "item": f"{D}/"},
               {"@type": "ListItem", "position": 2, "name": "블로그", "item": LU},
               {"@type": "ListItem", "position": 3, "name": p["title"], "item": u}]}]
    if p.get("faq"):
        lds.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in p["faq"]]})
    R = "../../"
    out = page(2, p["slug"], p["seo_title"], p["desc"], lds, og_img=p["cover"], og_type="article")
    faq = ""
    if p.get("faq"):
        faq = '    <h2>자주 묻는 질문</h2>\n<div class="faq-list post-faq">\n' + "\n".join(
            f'  <details>\n    <summary>{e(q)}</summary>\n    <div class="faq-a">{e(a)}</div>\n  </details>' for q, a in p["faq"]) + "\n</div>\n"
    rel = [x for x in pub if x["slug"] != p["slug"]][:3]
    related = ""
    if rel:
        related = ('<section class="post-related"><div class="wrap"><div class="sec-head"><div class="eyebrow">More</div><h2>다른 글 보기</h2></div>'
                   '<div class="blog-grid">' + "".join(card(x, R) for x in rel) + '</div></div></section>\n')
    out += f'''
<div class="page-head post-head">
  <div class="eyebrow">{CATS[p["cat"]]}</div>
  <h1>{e(p["title"])}</h1>
  <p class="post-meta"><time datetime="{p["date"]}">{dot(p["date"])}</time> · 사진 {e(" · ".join(who))}</p>
  <nav class="breadcrumb" aria-label="현재 위치"><a href="../../">홈</a><span class="sep">/</span><a href="../../blog/">블로그</a><span class="sep">/</span><span>{CATS[p["cat"]]}</span></nav>
</div>

<article class="post">
  <div class="wrap post-wrap">
    <div class="post-body">
{p["body"].replace("@@R@@", R)}
    </div>
{faq}    <p class="post-note">이 글의 사진은 {e(LAY["site"])} 디자이너의 실제 시술 사진입니다. 시술 가격·소요 시간은 모발 상태와 기장에 따라 달라질 수 있어 상담 후 안내드립니다.</p>
  </div>
</article>

<div class="service-cta">
  <p>마음에 드는 스타일이 있다면 사진을 캡처해 상담 때 보여 주세요.</p>
  <a class="btn btn-wood" href="{LAY["book"]}" target="_blank" rel="noopener">네이버 예약하기</a>
</div>
{related}'''
    out += LAY["footer_2"]
    write(f'blog/{p["slug"]}/index.html', out)

# ── sitemap.xml · rss.xml 의 블로그 구간 갱신
def region(path, start, end, body):
    t = open(os.path.join(ROOT, path), encoding="utf-8").read()
    a, b = t.index(start) + len(start), t.index(end)
    write(path, t[:a] + body + t[b:])

def sm_url(u, d, pri):
    return (f"  <url>\n    <loc>{u}</loc>\n    <lastmod>{d}</lastmod>\n    <priority>{pri}</priority>\n"
            f'    <xhtml:link rel="alternate" hreflang="ko" href="{u}"/>\n    <xhtml:link rel="alternate" hreflang="x-default" href="{u}"/>\n  </url>\n')
newest = pub[0]["date"] if pub else TODAY
region("sitemap.xml", "<!-- blog:start -->\n", "  <!-- blog:end -->",
       sm_url(LU, newest, "0.7") + "".join(sm_url(f'{LU}{p["slug"]}/', p["date"], "0.6") for p in pub))
def rfc(d):
    y, m, dd = map(int, d.split("-"))
    return datetime.datetime(y, m, dd, 9, 0, tzinfo=KST).strftime("%a, %d %b %Y %H:%M:%S +0900")
region("rss.xml", "<!-- blog:start -->\n", "  <!-- blog:end -->",
       "".join(f'  <item>\n    <title>{e(p["title"])}</title>\n    <link>{LU}{p["slug"]}/</link>\n    <guid>{LU}{p["slug"]}/</guid>\n'
               f'    <description>{e(p["desc"])}</description>\n    <pubDate>{rfc(p["date"])}</pubDate>\n  </item>\n' for p in pub))

if "--new" in sys.argv:   # 오늘 새로 공개된 글
    for p in pub:
        if p["date"] == TODAY:
            print(f'{LU}{p["slug"]}/')
    if any(p["date"] == TODAY for p in pub):
        print(LU)
else:
    left = len(POSTS) - len(pub)
    print(f"블로그: 공개 {len(pub)}개 / 대기 {left}개 (기준일 {TODAY})")
