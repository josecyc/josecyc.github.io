#!/usr/bin/env python3
"""Write, publish and cross-post.

    python3 tools/post.py new "A title"         # a draft in drafts/ (never committed)
    python3 tools/post.py publish <slug>        # move a draft to posts/, dated today
    python3 tools/post.py crosspost <slug>      # the post as Markdown for LessWrong or the EA Forum
    python3 tools/post.py crosspost <slug> --copy   # ... and copy it to the clipboard (macOS)

Publishing refuses a draft that still has placeholders ("[Your ...]", "TODO"). A cross-post starts
with a line linking back to the post here, and every link that points at this site becomes a full
address. Paste it into LessWrong's Markdown editor (turn it on under Account settings), and set
the post's title by hand.
"""
import argparse
import json
import re
import subprocess
import sys
import unicodedata
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from build import FILENAME, front_matter, is_draft, slug_of  # noqa: E402

PLACEHOLDER = re.compile(r"\[Your [^\]]*\]|\bTODO\b|\bTK\b")
TEMPLATE = """---
title: {title}
# summary: one sentence for the home page and link previews (otherwise the first paragraph)
# lesswrong: the LessWrong address, once cross-posted (adds "Comments and discussion are on ...")
# eaforum: the EA Forum address, once cross-posted
---
[Your opening paragraph]
"""


def slugify(title):
    s = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:80].rstrip("-") or "post"


def find(folder, slug):
    hits = [p for p in folder.glob("*.md") if (m := FILENAME.match(p.name)) and slug_of(m.group(2)) == slug]
    return hits[0] if hits else None


def new(title, root=ROOT, today=None):
    slug = slugify(title)
    if find(root / "posts", slug) or find(root / "drafts", slug):
        raise SystemExit(f"there is already a post or draft called {slug}")
    path = root / "drafts" / f"{(today or date.today()).isoformat()}-{slug}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(TEMPLATE.format(title=title.replace("\n", " ")), encoding="utf-8")
    return path


def publish(slug, root=ROOT, today=None):
    src = find(root / "drafts", slug)
    if not src:
        raise SystemExit(f"no draft called {slug} in drafts/")
    text = src.read_text(encoding="utf-8")
    left = PLACEHOLDER.findall(text)
    if left:
        raise SystemExit(f"{src.name} still has placeholders: {', '.join(sorted(set(left)))}")
    if find(root / "posts", slug):
        raise SystemExit(f"a published post is already called {slug}")
    dst = root / "posts" / f"{(today or date.today()).isoformat()}-{slug}.md"
    dst.parent.mkdir(exist_ok=True)
    dst.write_text(text, encoding="utf-8")
    src.unlink()
    return dst


def crosspost(slug, root=ROOT):
    src = find(root / "posts", slug)
    if not src:
        raise SystemExit(f"no published post called {slug}: publish it here first, so the link back works")
    site = json.loads((root / "site.json").read_text(encoding="utf-8"))
    base = site["url"].rstrip("/")
    meta, body = front_matter(src.read_text(encoding="utf-8"))
    if is_draft(meta):
        raise SystemExit(f"{src.name} is marked draft: true, so it is not on the site yet; publish it first")
    body = re.sub(r"\]\(/(?!/)", f"]({base}/", body)                 # [text](/path)
    body = re.sub(r'(href|src)="/(?!/)', rf'\1="{base}/', body)       # raw HTML
    body = re.sub(r"^(\[[^\]]+\]:\s*)/(?!/)", rf"\1{base}/", body, flags=re.M)  # [ref]: /path
    lead = f"*Cross-posted from [{site['title']}]({base}/{slug}/).*\n\n"
    return meta["title"], lead + body.lstrip("\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("new").add_argument("title")
    sub.add_parser("publish").add_argument("slug")
    c = sub.add_parser("crosspost")
    c.add_argument("slug")
    c.add_argument("--copy", action="store_true", help="copy the Markdown to the clipboard (macOS)")
    a = ap.parse_args()
    if a.cmd == "new":
        print(f"draft: {new(a.title)}")
    elif a.cmd == "publish":
        print(f"published: {publish(a.slug)} (commit and push to put it online)")
    else:
        title, text = crosspost(a.slug)
        if a.copy:
            subprocess.run(["pbcopy"], input=text.encode("utf-8"), check=True)
            print(f"copied the Markdown for “{title}” ({len(text.split())} words); paste it into LessWrong's Markdown editor")
        else:
            print(f"Title: {title}\n\n{text}")


if __name__ == "__main__":
    main()
