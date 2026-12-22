#!/usr/bin/env python3
"""Build the site into _site/.

The home page is home.md, with the list of posts put where it says <!-- writing -->. Posts are Markdown files in posts/, named YYYY-MM-DD-slug.md, each starting with a few lines of
front matter (title, and optionally summary, lesswrong, eaforum, and draft: true to keep a post off
the site). The browser editor at /admin/ writes these same files. The build writes a page per post,
the home page, the pages in pages/, a full-text Atom feed (the feed LessWrong's team can import
posts from), a sitemap and a 404 page. No JavaScript: the pages are plain HTML and one stylesheet.

    python3 build.py              # what GitHub publishes
    python3 build.py --drafts     # also the drafts in drafts/ (never committed), to preview them
    python3 build.py --serve      # build with drafts and serve at http://127.0.0.1:8000
"""
import argparse
import html
import json
import re
import shutil
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).resolve().parent
EXTENSIONS = ["extra", "sane_lists", "smarty", "toc"]
CSP = "default-src 'none'; img-src 'self' https: data:; style-src 'self'; base-uri 'none'; form-action 'none'"
# A post with comments: true also loads giscus (comments kept in this repo's GitHub Discussions).
CSP_COMMENTS = ("default-src 'none'; img-src 'self' https: data:; style-src 'self' https://giscus.app; "
                "script-src https://giscus.app; frame-src https://giscus.app; base-uri 'none'; form-action 'none'")
WRITING = "<!-- writing -->"
FILENAME = re.compile(r"^(\d{4}-\d{2}-\d{2})-(.+)\.md$")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]
e = html.escape


def front_matter(text):
    """'---\\nkey: value\\n---\\nbody' -> (dict, body). Values are plain strings.

    The front matter is read as YAML, every value as text (so a title like "Yes" stays "Yes"), which
    covers the quoting and line folding the browser editor writes. A hand-written line YAML refuses,
    such as 'title: Why: a question', is read as everything after the first colon.
    """
    text = text.replace("\r\n", "\n")
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end < 0 and text.endswith("\n---"):
        end = len(text) - 4
    if end < 0:
        raise ValueError("the front matter has no closing ---")
    raw, body = text[4:end], text[end + 5:]
    try:
        data = yaml.load(raw, Loader=yaml.BaseLoader) if raw.strip() else {}
    except yaml.YAMLError:
        data = None
    if isinstance(data, dict):
        return {str(k): v.strip() for k, v in data.items() if isinstance(v, str) and v.strip()}, body
    meta = {}
    for line in raw.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"front matter lines are 'key: value', not {line!r}")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        meta[key.strip()] = value
    return meta, body


def truthy(value):
    return (value or "").lower() in ("true", "yes", "on", "1")


def is_draft(meta):
    return truthy(meta.get("draft"))


def render(body):
    # The browser editor's rich-text mode rewrites "[^1]:" as "[^1&#93;:"; put footnote marks back.
    body = re.sub(r"\\?\[\^([\w-]+)(?:&#93;|\\?\])", r"[^\1]", body)
    return markdown.markdown(body, extensions=EXTENSIONS, output_format="html",
                             extension_configs={"extra": {"footnotes": {"SUPERSCRIPT_TEXT": "[{}]"}}})


def hover_notes(content):
    """Show each footnote in a card when the reader points at its number, with CSS alone. The list at the
    end of the post stays, for phones, feed readers and print."""
    main, mark, notes = content.partition('<div class="footnote">')
    cards = {}
    for key, note in re.findall(r'<li id="fn:([^"]+)">\s*(.*?)\s*</li>(?=\s*(?:<li id="fn:|</ol>\s*</div>))', notes, re.S):
        note = re.sub(r'(?:&#160;|\s)*<a class="footnote-backref".*?</a>', "", note, flags=re.S)
        note = note.replace("<p>", '<span class="par">').replace("</p>", "</span>")
        if not re.search(r"<(?:ul|ol|pre|table|blockquote|div|h[1-6])\b", note):    # a card sits inside a paragraph
            cards[key] = f'<span class="card">{note}</span>'
    main = re.sub(r'<sup id="fnref\d*:([^"]+)">.*?</sup>',
                  lambda m: f'<span class="note">{m.group(0)}{cards[m.group(1)]}</span>' if m.group(1) in cards else m.group(0),
                  main, flags=re.S)
    return main + mark + notes


def plain(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def first_paragraph(fragment, limit=220):
    m = re.search(r"<p>(.*?)</p>", fragment, re.S)
    text = plain(m.group(1)) if m else ""
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "…"


def slug_of(name):
    """The address a post gets: 'Qué es_v2.0' -> 'que-es-v2-0'."""
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", name).strip("-")


def load_post(path, draft=False):
    m = FILENAME.match(path.name)
    if not m or not slug_of(m.group(2)):
        raise SystemExit(f"{path}: name posts YYYY-MM-DD-slug.md (lowercase letters, digits and hyphens)")
    try:
        meta, body = front_matter(path.read_text(encoding="utf-8"))
    except ValueError as err:
        raise SystemExit(f"{path}: {err}")
    if not meta.get("title"):
        raise SystemExit(f"{path}: the front matter needs a title")
    try:
        day = date.fromisoformat(m.group(1))
    except ValueError:
        raise SystemExit(f"{path}: {m.group(1)} is not a date")
    if meta.get("date"):                          # the browser editor's Date field wins over the file name
        try:
            day = date.fromisoformat(meta["date"][:10])
        except ValueError:
            pass
    content = render(body)
    return {"slug": slug_of(m.group(2)), "date": day, "title": meta["title"], "body": body, "html": content,
            "summary": meta.get("summary") or first_paragraph(content), "words": len(plain(content).split()),
            "lesswrong": meta.get("lesswrong", ""), "eaforum": meta.get("eaforum", ""),
            "draft": draft or is_draft(meta), "comments": truthy(meta.get("comments")), "path": path}


def load_posts(root, drafts=False):
    posts = [load_post(p) for p in sorted((root / "posts").glob("*.md"))]
    if drafts:
        posts += [load_post(p, draft=True) for p in sorted((root / "drafts").glob("*.md"))]
    slugs = [p["slug"] for p in posts]
    dup = {s for s in slugs if slugs.count(s) > 1}
    if dup:
        raise SystemExit(f"two posts share the address /{sorted(dup)[0]}/")
    if not drafts:
        posts = [p for p in posts if not p["draft"]]
    return sorted(posts, key=lambda p: (p["date"], p["slug"]), reverse=True)


def long_date(d):
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def absolute(fragment, base):
    """Links and images that start with / point at the site itself; make them full addresses."""
    return re.sub(r'(href|src)="/(?!/)', rf'\1="{base}/', fragment)


def month(d):
    return f"{MONTHS[d.month - 1]} {d.year}"


def page(site, *, title, body, path, description="", kind="website", extra_head="", home=False, csp=CSP):
    url = site["url"] + path
    full = title if title == site["title"] else f"{title} · {site['title']}"
    description = description or site["description"]
    nav = "" if home else f"""  <p class="nav"><a href="/">{e(site['title'])}</a> · <a href="/about/">About</a> · <a href="/feed.xml">RSS</a></p>
  <hr>
"""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta http-equiv="Content-Security-Policy" content="{csp}">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(full)}</title>
  <meta name="description" content="{e(description)}">
  <meta name="author" content="{e(site['author'])}">
  <link rel="canonical" href="{e(url)}">
  <link rel="alternate" type="application/atom+xml" title="{e(site['title'])}" href="/feed.xml">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="/style.css">
  <meta property="og:type" content="{kind}">
  <meta property="og:site_name" content="{e(site['title'])}">
  <meta property="og:title" content="{e(title)}">
  <meta property="og:description" content="{e(description)}">
  <meta property="og:url" content="{e(url)}">
  <meta name="twitter:card" content="summary">{extra_head}
</head>
<body>
{nav}  <main id="main">
{body}
  </main>
  <footer class="foot">
    <hr>
    <p>Last updated {e(site['updated'])}.</p>
  </footer>
</body>
</html>
"""


def post_page(site, p):
    minutes = max(1, round(p["words"] / 230))
    elsewhere = [(name, p[key]) for key, name in (("lesswrong", "LessWrong"), ("eaforum", "the EA Forum")) if p[key]]
    discuss = ""
    if elsewhere:
        links = " and ".join(f'<a href="{e(u)}">{e(n)}</a>' for n, u in elsewhere)
        discuss = f'\n    <p class="discuss">Comments and discussion are on {links}.</p>'
    flag = '<p class="draft-flag">Draft: only on your computer, not published.</p>\n    ' if p["draft"] else ""
    comments, csp = "", CSP
    g = site.get("giscus")
    if p["comments"] and g:
        comments = f"""
    <section class="comments" id="comments">
    <h2>Comments</h2>
    <script src="https://giscus.app/client.js" data-repo="{e(g['repo'])}" data-repo-id="{e(g['repo_id'])}"
      data-category="{e(g['category'])}" data-category-id="{e(g['category_id'])}" data-mapping="pathname"
      data-strict="1" data-reactions-enabled="1" data-emit-metadata="0" data-input-position="bottom"
      data-theme="light" data-lang="en" data-loading="lazy" crossorigin="anonymous" async></script>
    <noscript><p>The comments need JavaScript.</p></noscript>
    </section>"""
        csp = CSP_COMMENTS
    body = f"""    <article class="post">
    {flag}<h1>{e(p['title'])}</h1>
    <p class="meta"><time datetime="{p['date'].isoformat()}">{long_date(p['date'])}</time> · {minutes} min read</p>
    {hover_notes(p['html'])}{discuss}
    </article>{comments}"""
    head = f'\n  <meta property="article:published_time" content="{p["date"].isoformat()}">'
    return page(site, title=p["title"], body=body, path=f"/{p['slug']}/", description=p["summary"], kind="article",
                extra_head=head, csp=csp)


def home_page(site, posts, root):
    """home.md, with the list of posts where it says <!-- writing -->."""
    source = root / "home.md"
    text = source.read_text(encoding="utf-8")
    if text.count(WRITING) != 1:
        raise SystemExit(f"{source}: put {WRITING} once, on its own line, where the list of posts goes")
    if posts:
        items = "\n".join(
            f'  <li><a href="/{p["slug"]}/">{e(p["title"])}</a> <span class="date">({month(p["date"])})</span>'
            + (' <span class="draft-flag">draft</span>' if p["draft"] else "") + "</li>" for p in posts)
        listing = f'<ul class="posts">\n{items}\n</ul>'
    else:
        listing = '<p class="empty">Nothing published here yet. <a href="/feed.xml">Subscribe by RSS</a> to get the first post.</p>'
    meta, body = front_matter(text)
    body = render(body)
    if body.count(WRITING) != 1:
        raise SystemExit(f"{source}: keep {WRITING} on a line of its own, with blank lines around it")
    body = body.replace(WRITING, listing)
    return page(site, title=site["title"], body=body, path="/", description=meta.get("summary", ""), home=True)


def feed(site, posts, built):
    """Atom with each post's full HTML, as feed readers and LessWrong's importer need."""
    base = site["url"]
    updated = max([datetime.combine(p["date"], datetime.min.time(), timezone.utc) for p in posts], default=built)
    entries = "".join(f"""
  <entry>
    <title>{e(p['title'])}</title>
    <link rel="alternate" type="text/html" href="{base}/{p['slug']}/"/>
    <id>{base}/{p['slug']}/</id>
    <published>{p['date'].isoformat()}T00:00:00Z</published>
    <updated>{p['date'].isoformat()}T00:00:00Z</updated>
    <summary>{e(p['summary'])}</summary>
    <content type="html">{e(absolute(p['html'], base))}</content>
  </entry>""" for p in posts if not p["draft"])
    return f"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>{e(site['title'])}</title>
  <subtitle>{e(site['description'])}</subtitle>
  <link rel="self" type="application/atom+xml" href="{base}/feed.xml"/>
  <link rel="alternate" type="text/html" href="{base}/"/>
  <id>{base}/</id>
  <updated>{updated.strftime('%Y-%m-%dT%H:%M:%SZ')}</updated>
  <author><name>{e(site['author'])}</name><uri>{base}/</uri></author>{entries}
</feed>
"""


def build(root=ROOT, out=None, drafts=False):
    out = Path(out) if out else root / "_site"
    site = json.loads((root / "site.json").read_text(encoding="utf-8"))
    site["url"] = site["url"].rstrip("/")
    built = datetime.now(timezone.utc)
    site["updated"] = month(built)
    posts = load_posts(root, drafts)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    shutil.copytree(root / "static", out, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".DS_Store"))

    def write(rel, text):
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    write("index.html", home_page(site, posts, root))
    for p in posts:
        write(f"{p['slug']}/index.html", post_page(site, p))
    paths = ["/"] + [f"/{p['slug']}/" for p in posts if not p["draft"]]
    for path in sorted((root / "pages").glob("*.md")):
        meta, body = front_matter(path.read_text(encoding="utf-8"))
        slug = path.stem
        title = meta.get("title", slug.title())
        write(f"{slug}/index.html", page(site, title=title, path=f"/{slug}/", description=meta.get("summary", ""),
                                         body=f'    <article class="post">\n    {hover_notes(render(body))}\n    </article>'))
        paths.append(f"/{slug}/")
    write("404.html", page(site, title="Not found", path="/404.html",
                           body='    <h1>Not found</h1>\n    <p>Nothing lives at this address. <a href="/">Back to the home page</a>.</p>'))
    write("feed.xml", feed(site, posts, built))
    write("sitemap.xml", '<?xml version="1.0" encoding="utf-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"  <url><loc>{site['url']}{p}</loc></url>\n" for p in paths) + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\nDisallow: /admin/\nSitemap: {site['url']}/sitemap.xml\n")
    (out / ".nojekyll").write_text("")
    return posts


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--drafts", action="store_true", help="include drafts/ (for previewing on your computer)")
    ap.add_argument("--serve", action="store_true", help="build with drafts and serve at http://127.0.0.1:8000")
    ap.add_argument("--out", help="where to write the site (default: _site)")
    a = ap.parse_args()
    posts = build(out=a.out, drafts=a.drafts or a.serve)
    drafts = sum(p["draft"] for p in posts)
    print(f"built {len(posts) - drafts} post{'s' if len(posts) - drafts != 1 else ''}"
          + (f" and {drafts} draft{'s' if drafts != 1 else ''}" if drafts else "") + f" into {a.out or ROOT / '_site'}")
    if a.serve:
        import functools
        import http.server
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(a.out or ROOT / "_site"))
        print("preview at http://127.0.0.1:8000 (Ctrl-C to stop)")
        http.server.ThreadingHTTPServer(("127.0.0.1", 8000), handler).serve_forever()


if __name__ == "__main__":
    main()
