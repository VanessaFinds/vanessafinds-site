#!/usr/bin/env python3
"""Builds vanessafinds.com into /docs (served by GitHub Pages).

Content lives in /content:
  site.json                      site-wide settings (name, email, socials, categories)
  outfits/<slug>/outfit.json     one outfit post (see README in content/)
  outfits/<slug>/*.jpg           its collage images

Run:  python3 src/build.py
"""
import json, shutil, html, datetime, os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT, OUT, STATIC = ROOT / "content", ROOT / "docs", ROOT / "src" / "static"
SITE = json.loads((CONTENT / "site.json").read_text())
BASE = SITE["url"].rstrip("/")
e = html.escape


def slugify(s):
    return "".join(c if c.isalnum() else "-" for c in s.lower()).strip("-").replace("--", "-")


def load_outfits():
    outs = []
    files = list((CONTENT / "outfits").glob("*/outfit.json")) + list((CONTENT / "finds").glob("*/post.json"))
    for f in sorted(files):
        o = json.loads(f.read_text())
        o["kind"] = "outfits" if f.name == "outfit.json" else "finds"
        if o.get("draft") and not (SITE.get("show_drafts") or os.environ.get("PREVIEW")):
            continue
        o["dir"] = f.parent
        o["slug"] = f.parent.name
        o["url"] = f"/{o['kind']}/{o['slug']}/"
        o["dt"] = datetime.date.fromisoformat(o["date"])
        outs.append(o)
    return sorted(outs, key=lambda o: o["dt"], reverse=True)


def page(title, body, desc="", path="/", image=None, extra_head=""):
    img = f"{BASE}{image}" if image else f"{BASE}/assets/og-default.jpg"
    nav = "".join(f'<a href="/category/{slugify(c)}/">{e(c)}</a>' for c in SITE["categories"])
    socials = "".join(f'<a href="{e(u)}" rel="noopener" target="_blank">{e(n)}</a>' for n, u in SITE["socials"].items())
    full = title if title == SITE["name"] else f"{title} | {SITE['name']}"
    return f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(full)}</title>
<meta name="description" content="{e(desc or SITE['tagline'])}">
<link rel="canonical" href="{BASE}{path}">
<meta property="og:site_name" content="{e(SITE['name'])}"><meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc or SITE['tagline'])}"><meta property="og:url" content="{BASE}{path}">
<meta property="og:image" content="{img}"><meta property="og:type" content="{'article' if path.startswith(('/outfits/', '/finds/')) else 'website'}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/assets/favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;500;600&family=Montserrat:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css">
{SITE.get('head_html','')}{extra_head}
</head><body>
<header class="top">
  <a class="brand" href="/"><img src="/assets/logo.png" alt="Vanessa Finds"></a>
  <nav class="cats">{nav}</nav>
</header>
<main>{body}</main>
<footer class="foot">
  <img src="/assets/logo.png" alt="" class="foot-logo">
  <p class="foot-links"><a href="/about/">About</a><a href="/work-with-me/">Work With Me</a><a href="/disclosure/">Disclosure</a>{socials}</p>
  <p class="fine">As an Amazon Associate I earn from qualifying purchases. Some links on this site are affiliate links, which means I may earn a small commission at no extra cost to you.</p>
  <p class="fine">&copy; {datetime.date.today().year} {e(SITE['name'])}</p>
</footer>
</body></html>"""


def card(o):
    return f"""<a class="card" href="{o['url']}">
  <img src="{o['url']}{o['pin']}" alt="{e(o['title'])}" loading="lazy" width="1000" height="1500">
  <span class="card-cat">{e(o['category'])}</span>
  <span class="card-title">{e(o['title'])}</span>
</a>"""


def grid(outs):
    return '<div class="grid">' + "".join(card(o) for o in outs) + "</div>" if outs else '<p class="empty">New outfits are coming soon.</p>'


def build_outfit(o, outs):
    dest = OUT / o["kind"] / o["slug"]
    dest.mkdir(parents=True, exist_ok=True)
    for f in o["dir"].iterdir():
        if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
            shutil.copy(f, dest / f.name)
    items = ""
    for it in o["items"]:
        note = f'<span class="item-note">{e(it["note"])}</span>' if it.get("note") else ""
        items += f"""<li class="item">
  <span class="item-type">{e(it.get('type',''))}</span>
  <span class="item-name">{e(it['name'])}</span>{note}
  <a class="btn" href="{e(it['url'])}" rel="sponsored nofollow noopener" target="_blank">Shop on {e(it.get('store', 'Amazon'))}</a>
</li>"""
    paras = "".join(f"<p>{e(p)}</p>" for p in o["body"])
    more = [x for x in outs if x is not o][:3]
    pin_desc = o.get("pin_description", o["description"])
    ld = json.dumps({"@context": "https://schema.org", "@type": "BlogPosting", "headline": o["title"],
                     "datePublished": o["date"], "image": f"{BASE}{o['url']}{o['pin']}",
                     "author": {"@type": "Person", "name": "Vanessa"}, "description": o["description"]})
    body = f"""<article class="post">
  <p class="eyebrow">{e(o['category'])} · {o['dt'].strftime('%B %-d, %Y')}</p>
  <h1>{e(o['title'])}</h1>
  <p class="disclosure-line">{e(o.get('sponsor_note', 'This post contains affiliate links.'))} <a href="/disclosure/">Learn more</a>.</p>
  <figure class="hero-img"><img src="{o['url']}{o['pin']}" alt="{e(o['title'])}" data-pin-description="{e(pin_desc)}" width="1000" height="1500"></figure>
  <div class="prose">{paras}</div>
  <section class="shop">
    <h2>{'Shop the Look' if o['kind'] == 'outfits' else 'Shop It'}</h2>
    <ul class="items">{items}</ul>
  </section>
</article>
{('<section class="more"><h2>You Might Also Like</h2>' + grid(more) + '</section>') if more else ''}"""
    ld_tag = f'<script type="application/ld+json">{ld}</script>'
    (dest / "index.html").write_text(page(o["title"], body, o["description"], o["url"], o["url"] + o["pin"], ld_tag))


def build_static_pages():
    for name in ("about", "work-with-me", "disclosure"):
        src = json.loads((CONTENT / "pages" / f"{name}.json").read_text())
        paras = "".join(f"<p>{e(p)}</p>" if not p.startswith("## ") else f"<h2>{e(p[3:])}</h2>" for p in src["body"])
        cta = ""
        if src.get("cta"):
            cta = f'<p><a class="btn btn-lg" href="{e(src["cta"]["url"])}">{e(src["cta"]["label"])}</a></p>'
        body = f'<article class="post page"><h1>{e(src["title"])}</h1><div class="prose">{paras}</div>{cta}</article>'
        d = OUT / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(page(src["title"], body, src.get("description", ""), f"/{name}/"))


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(STATIC, OUT / "assets")
    outs = load_outfits()
    for o in outs:
        build_outfit(o, outs)

    hero = f"""<section class="hero">
  <p class="eyebrow">Amazon &amp; TikTok Shop Finds</p>
  <h1>{e(SITE['headline'])}</h1>
  <p class="lede">{e(SITE['tagline'])}</p>
</section>"""
    (OUT / "index.html").write_text(page(SITE["name"], hero + '<section class="latest"><h2>Latest Finds</h2>' + grid(outs) + "</section>"))

    for c in SITE["categories"]:
        sub = [o for o in outs if o["category"] == c or c in o.get("tags", [])]
        d = OUT / "category" / slugify(c)
        d.mkdir(parents=True, exist_ok=True)
        body = f'<section class="hero small"><p class="eyebrow">Shop by category</p><h1>{e(c)}</h1></section>' + grid(sub)
        (d / "index.html").write_text(page(c, body, f"{c} finds and ideas from Vanessa, with every product linked.", f"/category/{slugify(c)}/"))

    build_static_pages()

    urls = ["/", "/about/", "/work-with-me/", "/disclosure/"] + [o["url"] for o in outs] + [f"/category/{slugify(c)}/" for c in SITE["categories"]]
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                     + "".join(f"<url><loc>{BASE}{u}</loc></url>" for u in urls) + "</urlset>\n")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    (OUT / "CNAME").write_text(SITE["domain"] + "\n")
    (OUT / ".nojekyll").write_text("")
    (OUT / "404.html").write_text(page("Page not found", '<section class="hero small"><h1>Page not found</h1><p class="lede"><a href="/">Back to the latest outfits</a></p></section>'))
    print(f"built {len(outs)} outfits -> {OUT}")


if __name__ == "__main__":
    main()
