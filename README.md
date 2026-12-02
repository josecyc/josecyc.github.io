# josecyc.github.io

Jose Cruz y Celis's blog, at https://josecyc.github.io. Posts are Markdown files; GitHub builds the
site on every push to `main` (`.github/workflows/publish.yml`) and puts it on GitHub Pages.

## Writing a post

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # once

.venv/bin/python tools/post.py new "A title"          # starts drafts/2026-12-03-a-title.md
.venv/bin/python build.py --serve                     # preview, drafts included: http://127.0.0.1:8000
.venv/bin/python tools/post.py publish a-title        # moves it to posts/, dated today
git add posts && git commit -m "A title" && git push  # online in about a minute
```

`drafts/` is never committed (it is in `.gitignore`), so drafts stay on your computer. Publishing
refuses a draft that still has a placeholder such as `[Your opening paragraph]` or `TODO`.

A post starts with front matter, then Markdown (footnotes with `[^1]`, tables, images). Don't
repeat the title as a `#` heading; the page adds it.

```markdown
---
title: Aligned to what?
summary: One sentence for the home page and link previews (otherwise the first paragraph).
lesswrong: https://www.lesswrong.com/posts/...   # once cross-posted
eaforum: https://forum.effectivealtruism.org/posts/...
---
```

## Cross-posting

```bash
.venv/bin/python tools/post.py crosspost a-title --copy
```

copies the post as Markdown, starting with "*Cross-posted from …*" and with every link to this site
made a full address. Paste it into LessWrong's editor in Markdown mode (Account settings), set the
title, and publish. Then add the LessWrong address to the post's front matter as `lesswrong:`, and
the post here will send readers to the discussion there. The EA Forum can import a LessWrong post
with its own cross-post option.

LessWrong's team can also import posts from a full-text feed automatically; this site's is
https://josecyc.github.io/feed.xml (Atom, full HTML of each post).

Before posting on LessWrong, read its policy on AI-written text: text an LLM wrote or substantially
edited goes in an "LLM content block", and new accounts face a stricter rule.

## The pieces

| File | What it does |
|---|---|
| `site.json` | the title, author, description and footer links |
| `posts/` | published posts, `YYYY-MM-DD-slug.md`, each at `/slug/` |
| `pages/about.md` | the About page |
| `static/` | the stylesheet and icon, copied as they are |
| `build.py` | writes `_site/`: pages, home, `feed.xml`, `sitemap.xml`, `404.html` |
| `tools/post.py` | new, publish and crosspost |
| `tests/` | `python -m unittest discover tests` (GitHub runs them before publishing) |

The pages have no JavaScript and a Content-Security-Policy that allows none.
