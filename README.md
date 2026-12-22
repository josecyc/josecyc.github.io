# josecyc.github.io

Jose Cruz y Celis's blog, at https://josecyc.github.io. Posts are Markdown files; GitHub builds the
site on every push to `main` (`.github/workflows/publish.yml`) and puts it on GitHub Pages.

## Writing in the browser

Open https://josecyc.github.io/admin/. It is [Sveltia CMS](https://sveltiacms.app): an editor that
saves the same Markdown files below straight into this repo on GitHub.

**Once per browser, sign in with a token that can only touch this repo.** On GitHub: Settings →
Developer settings → Personal access tokens → Fine-grained tokens → Generate new token. Under
Repository access pick *Only select repositories* → `josecyc.github.io`, and under Permissions set
**Contents** to *Read and write*. On the editor's sign-in screen choose
**Sign In Using Access Token** and paste it. (The "Sign in with GitHub" button needs a login server this site
doesn't have.) The browser remembers the token.

**Writing:** Posts → New Post. Fill in the title and date, then write. **Save** publishes:
it commits to `main`, and the site updates in about a minute. To save something unfinished, switch
**Draft** on first; switch it off and save again to publish. Switching Draft on for a post that is
already online takes it off the site. Pictures you add go to `static/media/`. For footnotes (`[^1]`) and tables, switch
the body to Markdown mode. The About page is under Pages; the home page is `home.md` (edit it on
GitHub or here).

Drafts are not on the site, but the repo is public, so anyone browsing it on GitHub can find them.
For a draft nobody should see, use `tools/post.py new` below, which keeps it on your computer.

**Offline:** run `.venv/bin/python build.py --serve`, open http://localhost:8000/admin/ in Chrome,
choose **Work with Local Repository** and pick this folder. Edits are saved into the folder; commit
and push as usual.

## Writing a post on your computer

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # once

.venv/bin/python tools/post.py new "A title"          # starts drafts/2026-12-03-a-title.md
.venv/bin/python build.py --serve                     # preview, drafts included: http://127.0.0.1:8000
.venv/bin/python tools/post.py publish a-title        # moves it to posts/, dated today
git add posts && git commit -m "A title" && git push  # online in about a minute
```

`drafts/` is never committed (it is in `.gitignore`), so drafts stay on your computer. Publishing
refuses a draft that still has a placeholder such as `[Your opening paragraph]` or `TODO`.

A post starts with front matter, then Markdown (footnotes with `[^1]`, tables, images). Footnotes also
open in a card when a reader points at the number. Don't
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
| `home.md` | the home page: who you are, links, projects. The list of posts goes where it says `<!-- writing -->` |
| `site.json` | the title, author and description (for link previews and the feed) |
| `posts/` | posts, `YYYY-MM-DD-slug.md`, each at `/slug/`; `draft: true` in the front matter keeps one off the site |
| `pages/about.md` | the About page |
| `static/` | the stylesheet (plain 1990s HTML look), icon, pictures (`media/`) and the browser editor (`admin/`), copied as they are |
| `build.py` | writes `_site/`: pages, home, `feed.xml`, `sitemap.xml`, `404.html` |
| `tools/post.py` | new, publish and crosspost |
| `tests/` | `python -m unittest discover tests` (GitHub runs them before publishing) |

The pages have no JavaScript and a Content-Security-Policy that allows none.
