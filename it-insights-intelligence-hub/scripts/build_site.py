#!/usr/bin/env python3
"""Generate article pages, archive, sitemap, RSS feed, and robots.txt.

content/articles.json is the single source of truth for articles. Adding an
article there and rebuilding (locally or on Netlify) creates its page at
/insights/<id>/ and refreshes the archive, sitemap, and feed.

Generated outputs are committed to the repository so the site also works if
the Netlify dashboard build settings differ; the build is deterministic and
idempotent for unchanged input.
"""

from __future__ import annotations

import hashlib
import html
import json
import math
import re
import shutil
from datetime import date, datetime, time, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape as xml_escape

SITE_DIR = Path(__file__).resolve().parent.parent
SITE_URL = "https://sumitarora.ca"
AUTHOR = "Sumit Arora"
LINKEDIN = "https://www.linkedin.com/in/sumitaarora"
EMAIL = "contact@sumitarora.ca"

CATEGORY_TAGS = {
    "Cybersecurity": ["Cybersecurity", "Risk reduction"],
    "Microsoft 365": ["Microsoft 365", "Identity and endpoint"],
    "Healthcare IT": ["Healthcare IT", "Clinical reliability"],
    "Leadership": ["IT leadership", "Business continuity"],
}

def nav() -> str:
    return f"""<header class="header"><a class="brand" href="/"><span class="brandmark"><img class="brandmark-logo" src="{asset_url('logo-pulse.svg')}" alt="" width="124" height="100"></span><span>SUMIT ARORA<small>ENTERPRISE TECHNOLOGY &amp; LEADERSHIP</small></span></a><button aria-controls="nav" aria-expanded="false" aria-label="Toggle navigation" class="menu" type="button">☰</button><nav aria-label="Primary" id="nav"><a href="/#about">About</a><a href="/#expertise">Expertise</a><a href="/#projects">Projects</a><a href="/#healthcare">Healthcare IT</a><a href="/insights/">Insights</a><a href="/news.html">Industry Intelligence</a><a class="nav-cta" href="/#contact">Start a conversation ↗</a></nav></header>"""

FOOTER = f"""<footer><div class="footer-brand">IT<span>·</span>INSIGHTS</div><p>Enterprise technology. Practical insights. Thoughtful leadership.</p><nav aria-label="Footer" class="footer-links"><a href="/insights/">Insights</a><a href="/news.html">Technology Intelligence</a><a href="/feed.xml">RSS feed</a><a href="{LINKEDIN}" rel="noopener" target="_blank">LinkedIn</a><a href="mailto:{EMAIL}">Email</a></nav><span>© <span id="year"></span> {AUTHOR} · Built for clarity.</span><a href="#top">Back to top ↑</a></footer>"""


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


_ASSET_VERSIONS: dict[str, str] = {}


def asset_url(name: str) -> str:
    """Return /assets/<name> with a content-hash version query.

    Asset filenames are stable, so without versioning a browser can keep
    serving a stale cached stylesheet/script after a deploy (the preview
    once showed old CSS against new HTML). A content hash changes the URL
    exactly when the file changes, which also keeps weekly publishing
    correct with no manual version bumps.
    """
    if name not in _ASSET_VERSIONS:
        path = SITE_DIR / "assets" / name
        if path.is_file():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()[:10]
            _ASSET_VERSIONS[name] = f"/assets/{name}?v={digest}"
        else:
            _ASSET_VERSIONS[name] = f"/assets/{name}"
    return _ASSET_VERSIONS[name]


def parse_date(value: str) -> date:
    return date.fromisoformat(value)


def human_date(value: str) -> str:
    return parse_date(value).strftime("%B %-d, %Y")


def reading_minutes(body: str) -> int:
    return max(1, math.ceil(len(body.split()) / 200))


def article_url(article: dict) -> str:
    return f"{SITE_URL}/insights/{article['id']}/"


def tags_for(article: dict) -> list[str]:
    return CATEGORY_TAGS.get(article["category"], [article["category"]])


def head(title: str, description: str, canonical: str, og_type: str = "website",
         article: dict | None = None) -> str:
    extra = ""
    if article:
        extra = (
            f'<meta property="article:published_time" content="{esc(article["date"])}">'
            f'<meta property="article:author" content="{AUTHOR}">'
            f'<meta property="article:section" content="{esc(article["category"])}">'
        )
    return f"""<!DOCTYPE html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="author" content="{AUTHOR}">
<meta name="theme-color" content="#081422">
<link rel="canonical" href="{esc(canonical)}">
<link rel="icon" href="{asset_url('favicon.svg')}" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="{AUTHOR} — Original Insights" href="/feed.xml">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{AUTHOR}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{SITE_URL}{asset_url('share.svg')}">
<meta property="og:image:alt" content="{AUTHOR} — Enterprise Technology and IT Leadership">
{extra}
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{SITE_URL}{asset_url('share.svg')}">
<link rel="stylesheet" href="{asset_url('style.css')}">
<link rel="stylesheet" href="{asset_url('sa-brand-fix.css')}">
<link rel="stylesheet" href="{asset_url('enhancements.css')}">
</head>"""


def page(title: str, description: str, canonical: str, main: str,
         og_type: str = "website", article: dict | None = None,
         json_ld: dict | None = None, scripts: str = "") -> str:
    ld = ""
    if json_ld:
        ld = ('<script type="application/ld+json">'
              + json.dumps(json_ld, ensure_ascii=False, separators=(",", ":"))
              + "</script>")
    return f"""{head(title, description, canonical, og_type, article)}
<body id="top">
<a class="skip-link" href="#main">Skip to main content</a>
{nav()}
{main}
{FOOTER}
{ld}
<script src="{asset_url('site.js')}" defer></script>
{scripts}
</body>
</html>
"""


def card(article: dict, heading: str = "h2") -> str:
    tags = "".join(f"<li>{esc(tag)}</li>" for tag in tags_for(article))
    search = esc(" ".join([article["title"], article["excerpt"],
                            article["category"], " ".join(tags_for(article))]).lower())
    return f"""<article class="archive-card" data-category="{esc(article['category'])}" data-search="{search}">
<span class="article-meta">{esc(article['category'].upper())} · {esc(human_date(article['date']).upper())}</span>
<{heading}><a href="/insights/{esc(article['id'])}/">{esc(article['title'])}</a></{heading}>
<p>{esc(article['excerpt'])}</p>
<p class="meta-line">By {AUTHOR} · {reading_minutes(article['body'])} min read</p>
<ul class="tag-list" aria-label="Topics">{tags}</ul>
<a class="read-btn" href="/insights/{esc(article['id'])}/">Read article →</a>
</article>"""


def archive_page(articles: list[dict]) -> str:
    categories = ["All", "Cybersecurity", "Microsoft 365", "Healthcare IT", "Leadership"]
    buttons = "".join(
        f'<button type="button" data-filter="{esc(c)}" aria-pressed="{"true" if c == "All" else "false"}"'
        f' class="{"active" if c == "All" else ""}">{"All insights" if c == "All" else esc(c)}</button>'
        for c in categories)
    cards = "\n".join(card(a) for a in articles)
    main = f"""<main class="page-main wide" id="main">
<nav aria-label="Breadcrumb" class="breadcrumbs"><a href="/">Home</a><span aria-hidden="true">›</span><span aria-current="page">Insights</span></nav>
<span class="kicker">ORIGINAL INSIGHTS</span>
<h1>Ideas worth <em>sharing.</em></h1>
<p class="article-dek">Practical writing on cybersecurity, Microsoft 365, healthcare technology, infrastructure, and IT leadership.</p>
<div class="archive-tools">
<div class="archive-search"><label for="article-search">Search insights</label><input id="article-search" type="search" name="q" placeholder="Search by topic, title, or keyword" autocomplete="off"></div>
<div class="filters" role="group" aria-label="Filter by category">{buttons}</div>
<p class="archive-count" id="archive-count" role="status">Showing {len(articles)} articles</p>
</div>
<div class="archive-grid" id="archive-grid">
{cards}
</div>
<p id="archive-empty" hidden>No articles match that search yet. Try a different keyword or category.</p>
</main>"""
    json_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Original Insights",
        "url": f"{SITE_URL}/insights/",
        "author": {"@type": "Person", "name": AUTHOR, "url": SITE_URL},
        "hasPart": [{"@type": "BlogPosting", "headline": a["title"],
                     "url": article_url(a), "datePublished": a["date"]}
                    for a in articles],
    }
    return page(f"Original Insights | {AUTHOR}",
                "Practical insights on cybersecurity, Microsoft 365, healthcare IT, infrastructure, and IT leadership.",
                f"{SITE_URL}/insights/", main, json_ld=json_ld,
                scripts=f'<script src="{asset_url("archive.js")}" defer></script>')


def article_page(article: dict, articles: list[dict]) -> str:
    url = article_url(article)
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", article["body"].strip()) if p.strip()]
    body = "\n".join(f"<p>{esc(p)}</p>" for p in paragraphs)
    related = [a for a in articles if a["id"] != article["id"]]
    related.sort(key=lambda a: (a["category"] != article["category"],))
    related = related[:3]
    related_cards = "\n".join(card(a, "h3") for a in related)
    tags = "".join(f"<li>{esc(tag)}</li>" for tag in tags_for(article))
    share_url = quote(url, safe="")
    share_title = quote(article["title"], safe="")
    main = f"""<main class="page-main" id="main">
<nav aria-label="Breadcrumb" class="breadcrumbs"><a href="/">Home</a><span aria-hidden="true">›</span><a href="/insights/">Insights</a><span aria-hidden="true">›</span><span aria-current="page">{esc(article['category'])}</span></nav>
<article>
<header class="article-hero">
<span class="kicker">{esc(article['category'].upper())}</span>
<h1>{esc(article['title'])}</h1>
<p class="article-dek">{esc(article['excerpt'])}</p>
<div class="article-byline"><span>By <a href="/#about">{AUTHOR}</a></span><span><time datetime="{esc(article['date'])}">{esc(human_date(article['date']))}</time></span><span>{reading_minutes(article['body'])} min read</span></div>
<ul class="tag-list" aria-label="Topics">{tags}</ul>
</header>
<div class="article-body">
{body}
</div>
<div class="share-row" aria-label="Share this article">
<a href="https://www.linkedin.com/sharing/share-offsite/?url={share_url}" rel="noopener" target="_blank">Share on LinkedIn</a>
<a href="mailto:?subject={share_title}&amp;body={share_url}">Share by email</a>
<button type="button" data-copy-link="{esc(url)}">Copy link</button>
<span class="meta-line" data-copy-status role="status"></span>
</div>
<aside class="author-box"><span class="kicker">ABOUT THE AUTHOR</span><h2>{AUTHOR}</h2><p>Enterprise technology and IT leadership across infrastructure, cybersecurity, Microsoft cloud and identity, virtualization, and healthcare IT — with a focus on resilient systems, stronger security, and practical outcomes.</p><p><a class="text-link" href="{LINKEDIN}" rel="noopener" target="_blank">Connect on LinkedIn ↗</a></p></aside>
<aside class="next-step"><span class="kicker">NEXT STEP</span><h2>Working through a similar challenge?</h2><p>If infrastructure modernization, security, healthcare technology, or IT delivery is on your agenda, I would welcome the conversation.</p><div class="actions"><a class="btn primary" href="/#contact">Start a conversation ↗</a><a class="btn secondary" href="/insights/">Browse more insights →</a></div></aside>
</article>
<section class="related" aria-labelledby="related-heading"><span class="kicker">KEEP READING</span><h2 id="related-heading">Related insights</h2><div class="related-grid">
{related_cards}
</div></section>
</main>"""
    json_ld = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": article["title"],
        "description": article["excerpt"],
        "url": url,
        "mainEntityOfPage": url,
        "datePublished": article["date"],
        "author": {"@type": "Person", "name": AUTHOR, "url": SITE_URL,
                   "sameAs": [LINKEDIN]},
        "publisher": {"@type": "Person", "name": AUTHOR, "url": SITE_URL},
        "articleSection": article["category"],
        "keywords": ", ".join(tags_for(article)),
        "image": f"{SITE_URL}{asset_url('share.svg')}",
        "inLanguage": "en-CA",
    }
    return page(f"{article['title']} | {AUTHOR}", article["excerpt"], url, main,
                og_type="article", article=article, json_ld=json_ld)


def sitemap(articles: list[dict]) -> str:
    latest = max(a["date"] for a in articles)
    entries = [(f"{SITE_URL}/", latest, "weekly", "1.0"),
               (f"{SITE_URL}/insights/", latest, "weekly", "0.9"),
               (f"{SITE_URL}/news.html", latest, "daily", "0.7")]
    entries += [(article_url(a), a["date"], "monthly", "0.8") for a in articles]
    urls = "\n".join(
        f"  <url><loc>{xml_escape(loc)}</loc><lastmod>{mod}</lastmod>"
        f"<changefreq>{freq}</changefreq><priority>{pri}</priority></url>"
        for loc, mod, freq, pri in entries)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{urls}\n</urlset>\n")


def feed(articles: list[dict]) -> str:
    latest = max(parse_date(a["date"]) for a in articles)
    built = format_datetime(datetime.combine(latest, time(12, 0), timezone.utc))
    items = []
    for a in articles:
        published = format_datetime(
            datetime.combine(parse_date(a["date"]), time(12, 0), timezone.utc))
        body = "\n".join(f"<p>{esc(p.strip())}</p>"
                         for p in re.split(r"\n\s*\n", a["body"].strip()) if p.strip())
        items.append(f"""    <item>
      <title>{xml_escape(a['title'])}</title>
      <link>{article_url(a)}</link>
      <guid isPermaLink="true">{article_url(a)}</guid>
      <pubDate>{published}</pubDate>
      <category>{xml_escape(a['category'])}</category>
      <description>{xml_escape(a['excerpt'])}</description>
      <content:encoded><![CDATA[{body}]]></content:encoded>
    </item>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{AUTHOR} — Original Insights</title>
    <link>{SITE_URL}/insights/</link>
    <atom:link href="{SITE_URL}/feed.xml" rel="self" type="application/rss+xml"/>
    <description>Practical insights on cybersecurity, Microsoft 365, healthcare IT, infrastructure, and IT leadership.</description>
    <language>en-CA</language>
    <lastBuildDate>{built}</lastBuildDate>
{chr(10).join(items)}
  </channel>
</rss>
"""


def main() -> None:
    articles = json.loads((SITE_DIR / "content" / "articles.json").read_text(encoding="utf-8"))
    if not isinstance(articles, list) or not articles:
        raise SystemExit("content/articles.json must contain a non-empty list")
    seen: set[str] = set()
    for a in articles:
        for field in ("id", "title", "category", "date", "excerpt", "body"):
            if not str(a.get(field, "")).strip():
                raise SystemExit(f"Article missing {field}: {a.get('id', '<unknown>')}")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", a["id"]):
            raise SystemExit(f"Article id must be a lowercase slug: {a['id']}")
        if a["id"] in seen:
            raise SystemExit(f"Duplicate article id: {a['id']}")
        seen.add(a["id"])
        parse_date(a["date"])
    articles.sort(key=lambda a: a["date"], reverse=True)

    insights = SITE_DIR / "insights"
    if insights.exists():
        shutil.rmtree(insights)
    insights.mkdir(parents=True)
    (insights / "index.html").write_text(archive_page(articles), encoding="utf-8")
    for article in articles:
        target = insights / article["id"]
        target.mkdir()
        (target / "index.html").write_text(article_page(article, articles), encoding="utf-8")

    (SITE_DIR / "sitemap.xml").write_text(sitemap(articles), encoding="utf-8")
    (SITE_DIR / "feed.xml").write_text(feed(articles), encoding="utf-8")
    (SITE_DIR / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\n"
        f"Sitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    print(f"Generated archive and {len(articles)} article pages, sitemap.xml, feed.xml, robots.txt")


if __name__ == "__main__":
    main()
