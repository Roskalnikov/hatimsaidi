#!/usr/bin/env python3
"""Build the site into _site/ from data/, content/ and static/.

Needs only Python 3 (no packages). Run from anywhere:  python scripts/build.py
"""
import json
import re
import shutil
import sys
from datetime import datetime
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"


def load(name):
    return json.loads((ROOT / "data" / f"{name}.json").read_text(encoding="utf-8"))


def front_matter(text):
    """Split '---\\nkey: value\\n---\\nbody' into (dict, body)."""
    meta = {}
    if text.startswith("---"):
        head, _, body = text[3:].partition("\n---")
        for line in head.strip().splitlines():
            key, sep, value = line.partition(":")
            if sep:
                meta[key.strip()] = value.strip()
        text = body
    return meta, text.strip()


def blocks(body):
    """Each non-empty line is a paragraph. '> ' quote, '## ' heading, '- ' list item."""
    out = []
    for line in body.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith(">"):
            out.append({"t": "q", "x": line.lstrip("> ").strip()})
        elif line.startswith("#"):
            out.append({"t": "h", "x": line.lstrip("# ").strip()})
        elif line.startswith("- "):
            out.append({"t": "li", "x": line[2:].strip()})
        else:
            out.append({"t": "p", "x": line})
    return out


def slug_of(path, used):
    stem = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", path.stem.lower())
    slug = re.sub(r"[^a-z0-9]+", "-", stem).strip("-") or "post"
    base, n = slug, 2
    while slug in used:
        slug, n = f"{base}-{n}", n + 1
    used.add(slug)
    return slug


def excerpt(bl, limit=190):
    text = " ".join(b["x"] for b in bl if b["t"] == "p")
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip("،,.؛:")
    return cut + "…"


def read_content(kind):
    items, used = [], set()
    folder = ROOT / "content" / kind
    for path in sorted(folder.glob("*.md")):
        if path.name.startswith(("_", ".")) or path.name.lower() == "readme.md":
            continue
        meta, body = front_matter(path.read_text(encoding="utf-8"))
        bl = blocks(body)
        if not bl:
            continue
        date = meta.get("date") or path.stem[:10]
        words = sum(len(b["x"].split()) for b in bl)
        items.append({
            "slug": slug_of(path, used),
            "title": meta.get("title") or bl[0]["x"][:80],
            "date": date if re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) else "",
            "note": meta.get("note", ""),
            "source": meta.get("source", ""),
            "video": meta.get("video", ""),
            "excerpt": excerpt(bl),
            "minutes": max(1, round(words / 170)),
            "_blocks": bl,
        })
    items.sort(key=lambda x: x["date"], reverse=True)
    return items


def classify(videos, series):
    cats = {p["key"]: p["cat"] for p in series["playlists"]}
    names = [p for p in series["playlists"] if p["name"]]
    rank = {c: i for i, c in enumerate(series["priority"])}
    hide = set(series.get("hide", []))
    out = []
    for v in videos:
        secs = v.get("seconds")
        if v["id"] in hide or (secs is not None and secs < series.get("min_seconds", 0)):
            continue
        pls = v.get("playlists", [])
        found = sorted({cats[k] for k in pls if k in cats}, key=lambda c: rank.get(c, 99))
        cat = found[0] if found else ""
        if not cat:
            for c, words in series["rules"]:
                # a rule word must start a word: "رد على" matches "| رد على" but not "التمرد على"
                if any(re.search(r"(?:^|[\s|(«:،])" + re.escape(w), v["title"]) for w in words):
                    cat = c
                    break
        cat = cat or series["default"]
        sub = next((p["name"] for p in names if p["key"] in pls), "")
        title, _, part = (s.strip() for s in v["title"].partition("|"))
        if part and not re.search("[؀-ۿ]", title):
            title, part = part, title
        ep = str(int(datetime.fromisoformat(v["published"].replace("Z", "+00:00")).timestamp()))
        out.append({"id": v["id"], "ep": ep, "t": title, "part": part, "date": v["published"],
                    "s": secs, "cat": cat, "sub": sub, "pls": pls, "text": "",
                    "_sum": v.get("summary", ""), "_ch": v.get("chapters", [])})
    out.sort(key=lambda x: x["date"], reverse=True)
    return out


STYLE = """body{margin:0;background:#0c0909;color:#f1e7dc;font:18px/1.9 "Amiri","Noto Naskh Arabic",serif}
a{color:inherit}
.top{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px 20px;padding:14px max(5vw,16px);border-bottom:1px solid #2d1416}
.top a{text-decoration:none}.top .b{font:700 25px/1 "Aref Ruqaa",serif}.top nav{display:flex;flex-wrap:wrap;gap:4px 18px;color:#cdbcad}
.pg{max-width:840px;margin:28px auto 44px;background:#f4ece1;color:#24130f;padding:clamp(24px,5vw,60px) clamp(20px,5vw,64px);box-shadow:-14px 16px 0 #2a0a0c}
@media(max-width:880px){.pg{margin:20px 16px 36px}}
h1{font:700 clamp(30px,4.4vw,48px)/1.3 "Aref Ruqaa",serif;color:#7c0f15;margin:0}
h2{font:700 26px/1.3 "Aref Ruqaa",serif;color:#7c0f15;margin:1.3em 0 .5em}
.meta{color:#7a5f52;font-size:16px;margin:12px 0 24px;padding-bottom:16px;border-bottom:1px solid #d6c3b0}
blockquote{margin:1.2em 0;padding:.3em 1.2em;border-inline-start:3px solid #b3141d;font-size:20px}
.vid{position:relative;aspect-ratio:16/9;margin:0 0 24px;background:#1d0709}
.vid iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
ol.ch{list-style:none;padding:0;margin:0}ol.ch li{border-bottom:1px solid #d6c3b0;padding:6px 0}ol.ch a{color:#7c0f15;font-weight:700;margin-inline-end:12px;font-variant-numeric:tabular-nums}
.go{display:flex;flex-wrap:wrap;gap:10px 22px;margin-top:28px;padding-top:18px;border-top:1px solid #d6c3b0}.go a{color:#7c0f15;font-weight:700}"""

ICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' fill='%230c0909'/%3E"
        "%3Cg fill='none' stroke='%23d8262c' stroke-width='5'%3E%3Crect x='17' y='17' width='30' height='30'/%3E%3Crect x='17' y='17' width='30' "
        "height='30' transform='rotate(45 32 32)'/%3E%3C/g%3E%3C/svg%3E")


def page(site, *, title, desc, kind, path, body, meta, hub, hub_label, image="", jsonld=None):
    """A plain page that search engines and link previews can read, styled like the site."""
    url = site.get("url", "").rstrip("/")
    tags = [f'<meta property="og:title" content="{escape(title)}">',
            f'<meta property="og:description" content="{escape(desc)}">',
            f'<meta property="og:type" content="{kind}">',
            f'<meta property="og:site_name" content="{escape(site["name"])}">']
    img = image or (f"{url}/og.jpg" if url else "")
    if img:
        tags.append(f'<meta property="og:image" content="{escape(img)}">')
    if url:
        tags.append(f'<link rel="canonical" href="{escape(url)}/{path}">')
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ""
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · {escape(site['name'])}</title>
<meta name="description" content="{escape(desc)}">
{chr(10).join(tags)}
<link rel="icon" href="{ICON}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Aref+Ruqaa:wght@700&display=swap" rel="stylesheet">
<style>{STYLE}</style>{ld}
</head><body>
<header class="top"><a class="b" href="../index.html">{escape(site['name'])}</a><nav><a href="../index.html#videos">الحلقات</a><a href="../index.html#articles">المقالات</a><a href="../index.html#books">الكتيبات</a><a href="../index.html#about">عنّي</a></nav></header>
<main class="pg"><article>
<h1>{escape(title)}</h1>
<p class="meta">{escape(meta)}</p>
{body}
<p class="go"><a href="{hub}">{escape(hub_label)}</a></p>
</article></main>
</body></html>
"""


def blocks_html(bl):
    out, in_list = [], False
    for b in bl:
        if b["t"] == "li" and not in_list:
            out.append("<ul>")
            in_list = True
        if b["t"] != "li" and in_list:
            out.append("</ul>")
            in_list = False
        tag = {"q": "blockquote", "h": "h2", "li": "li"}.get(b["t"], "p")
        out.append(f"<{tag}>{escape(b['x'])}</{tag}>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def day(stamp):
    if not stamp:
        return ""
    d = datetime.fromisoformat(stamp.replace("Z", "+00:00")) if "T" in stamp else datetime.fromisoformat(stamp + "T12:00:00+00:00")
    d = d.fromtimestamp(d.timestamp() + 3600, d.tzinfo)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def clock(sec):
    if not sec and sec != 0:
        return ""
    h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def main():
    preview = "--preview" in sys.argv
    site, series, books = load("site"), load("series"), load("books")
    videos = classify(load("videos"), series)
    articles, texts = read_content("articles"), read_content("texts")
    cats = {c["key"]: c for c in series["categories"]}
    names = {p["name"]: p for p in series["playlists"] if p["name"]}

    by_id = {v["id"]: v for v in videos}
    for t in texts:
        if t["video"] in by_id:
            by_id[t["video"]]["text"] = t["slug"]

    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "static", OUT)
    url = site.get("url", "").rstrip("/")
    pages = []

    for kind, prefix, items in (("articles", "a", articles), ("texts", "t", texts)):
        (OUT / "data" / kind).mkdir(parents=True, exist_ok=True)
        if items:
            (OUT / prefix).mkdir(exist_ok=True)
        for it in items:
            bl = it.pop("_blocks")
            (OUT / "data" / kind / f"{it['slug']}.json").write_text(json.dumps(bl, ensure_ascii=False), encoding="utf-8")
            single = "article" if kind == "articles" else "text"
            path = f"{prefix}/{it['slug']}.html"
            body = blocks_html(bl)
            if it["source"]:
                body += f'\n<p class="meta" style="border:0;margin-top:20px"><a href="{escape(it["source"])}">نُشر أولاً على فيسبوك</a></p>'
            ld = {"@context": "https://schema.org", "@type": "Article", "headline": it["title"], "inLanguage": "ar",
                  "datePublished": it["date"], "author": {"@type": "Person", "name": site["name"]}}
            (OUT / path).write_text(page(site, title=it["title"], desc=it["excerpt"], kind="article", path=path, body=body,
                                         meta=" · ".join(x for x in (day(it["date"]), it["note"]) if x),
                                         hub=f"../index.html#{single}-{it['slug']}", hub_label="اقرأه في الموقع", jsonld=ld),
                                    encoding="utf-8")
            pages.append(path)

    (OUT / "data" / "episodes").mkdir(parents=True, exist_ok=True)
    (OUT / "e").mkdir(exist_ok=True)
    for v in videos:
        summary, chapters = v.pop("_sum"), v.pop("_ch")
        (OUT / "data" / "episodes" / f"{v['ep']}.json").write_text(
            json.dumps({"s": summary, "c": chapters}, ensure_ascii=False), encoding="utf-8")
        title = v["t"] + (f" | {v['part']}" if v["part"] else "")
        series_name = v["sub"] or cats[v["cat"]]["label"]
        body = (f'<div class="vid"><iframe src="https://www.youtube-nocookie.com/embed/{escape(v["id"])}?rel=0" title="{escape(title)}" '
                'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen loading="lazy"></iframe></div>\n')
        body += "\n".join(f"<p>{escape(x)}</p>" for x in summary.split("\n") if x)
        if chapters:
            yt = f"https://www.youtube.com/watch?v={v['id']}"
            body += "\n<h2>فصول الحلقة</h2>\n<ol class=\"ch\">" + "".join(
                f'<li><a href="{escape(yt)}&amp;t={int(c[0])}s">{clock(int(c[0]))}</a>{escape(c[1])}</li>' for c in chapters) + "</ol>"
        desc = summary.replace("\n", " ")[:200] or f"{series_name}: {title}"
        ld = {"@context": "https://schema.org", "@type": "VideoObject", "name": title, "description": desc,
              "thumbnailUrl": f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg", "uploadDate": v["date"],
              "embedUrl": f"https://www.youtube.com/embed/{v['id']}", "inLanguage": "ar"}
        if v["s"]:
            ld["duration"] = f"PT{v['s'] // 60}M{v['s'] % 60}S"
        path = f"e/{v['ep']}.html"
        (OUT / path).write_text(page(site, title=title, desc=desc, kind="video.other", path=path, body=body,
                                     meta=" · ".join(x for x in (series_name, day(v["date"]), clock(v["s"]) if v["s"] else "") if x),
                                     hub=f"../index.html#ep-{v['ep']}", hub_label="الحلقة في الموقع",
                                     image=f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg", jsonld=ld), encoding="utf-8")
        pages.append(path)

    if url:
        stamp = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        stamp += "".join(f"<url><loc>{escape(url)}/{p}</loc></url>\n" for p in ["index.html"] + pages) + "</urlset>\n"
        (OUT / "sitemap.xml").write_text(stamp, encoding="utf-8")
        (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {url}/sitemap.xml\n", encoding="utf-8")

    counts = {c["key"]: sum(1 for v in videos if v["cat"] == c["key"]) for c in series["categories"]}
    data = {
        "site": site,
        "embed": not preview,
        "cats": series["categories"],
        "playlists": [{"key": p["key"], "name": p["name"], "cat": p["cat"], "order": p.get("order", "desc")} for p in series["playlists"]],
        "videos": videos,
        "counts": counts,
        "articles": articles,
        "texts": texts,
        "books": books,
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = (ROOT / "src" / "index.html").read_text(encoding="utf-8")
    if "{{DATA}}" not in html:
        raise SystemExit("src/index.html has lost its {{DATA}} marker")
    og = f'<meta property="og:image" content="{escape(url)}/og.jpg">' if url else ""
    html = html.replace("{{DATA}}", blob).replace("<!--OG-->", og)
    (OUT / "index.html").write_text(html, encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    print(f"built {len(videos)} videos, {len(articles)} articles, {len(texts)} texts, {len(books)} booklets"
          f"{' (preview: no embedded players)' if preview else ''} -> {OUT}")


if __name__ == "__main__":
    main()
