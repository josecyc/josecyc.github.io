"""The blog builds, keeps drafts private, and gives LessWrong a full-text feed and clean cross-posts."""
import json
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import post  # noqa: E402

ATOM = "{http://www.w3.org/2005/Atom}"

POST = """---
title: Aligned to "what"?
summary: A test post.
lesswrong: https://www.lesswrong.com/posts/abc/aligned
---
Old stories already asked whom a made being should serve.[^1] See [the about page](/about/).

| Strand | Aligned to |
|---|---|
| Golem | its maker |

![a figure](/media/figure.png)

[^1]: A footnote.
"""


class Blog(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for name in ("site.json", "home.md", "static", "pages"):
            src = ROOT / name
            (shutil.copytree if src.is_dir() else shutil.copy2)(src, self.tmp / name)
        (self.tmp / "posts").mkdir()
        (self.tmp / "drafts").mkdir()
        (self.tmp / "posts" / "2026-12-03-aligned-to-what.md").write_text(POST, encoding="utf-8")
        (self.tmp / "drafts" / "2026-12-04-secret.md").write_text("---\ntitle: Not yet\n---\nPrivate.\n", encoding="utf-8")
        self.out = self.tmp / "_site"

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_pages(self):
        build.build(self.tmp, self.out)
        page = (self.out / "aligned-to-what" / "index.html").read_text(encoding="utf-8")
        self.assertIn("<h1>Aligned to &quot;what&quot;?</h1>", page)
        self.assertIn('class="footnote"', page)
        self.assertIn("<table>", page)
        self.assertIn('href="https://www.lesswrong.com/posts/abc/aligned"', page)
        self.assertIn("3 December 2026", page)
        self.assertIn('<link rel="canonical" href="https://josecyc.github.io/aligned-to-what/">', page)
        self.assertNotIn("<script", page)
        home = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertIn('<li><a href="/aligned-to-what/">Aligned to &quot;what&quot;?</a> <span class="date">(December 2026)</span></li>', home)
        self.assertNotIn("<!-- writing -->", home)
        self.assertIn('<h1 id="jose-cruz-y-celis">Jose Cruz y Celis</h1>', home)   # home.md's own heading
        self.assertNotIn('class="nav"', home)
        self.assertIn('class="nav"', page)
        self.assertIn("Last updated ", page)
        for f in ("about/index.html", "404.html", "style.css", "favicon.svg", "sitemap.xml", "robots.txt", ".nojekyll"):
            self.assertTrue((self.out / f).exists(), f)

    def test_drafts_stay_private(self):
        build.build(self.tmp, self.out)
        self.assertFalse((self.out / "secret").exists())
        self.assertNotIn("Not yet", (self.out / "index.html").read_text(encoding="utf-8"))
        build.build(self.tmp, self.out, drafts=True)            # a local preview shows it, marked
        self.assertIn("Draft: only on your computer", (self.out / "secret" / "index.html").read_text(encoding="utf-8"))
        self.assertNotIn("Not yet", (self.out / "feed.xml").read_text(encoding="utf-8"))
        self.assertNotIn("/secret/", (self.out / "sitemap.xml").read_text(encoding="utf-8"))
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").split()
        self.assertIn("drafts/", ignored)

    def test_feed_carries_full_text_with_full_addresses(self):
        build.build(self.tmp, self.out)
        feed = ET.parse(self.out / "feed.xml").getroot()
        entries = feed.findall(f"{ATOM}entry")
        self.assertEqual(len(entries), 1)
        content = entries[0].find(f"{ATOM}content").text
        self.assertIn("A footnote.", content)
        self.assertIn('href="https://josecyc.github.io/about/"', content)
        self.assertIn('src="https://josecyc.github.io/media/figure.png"', content)
        self.assertEqual(entries[0].find(f"{ATOM}link").get("href"), "https://josecyc.github.io/aligned-to-what/")

    def test_empty_blog_builds(self):
        (self.tmp / "posts" / "2026-12-03-aligned-to-what.md").unlink()
        build.build(self.tmp, self.out)
        self.assertIn("Nothing published here yet", (self.out / "index.html").read_text(encoding="utf-8"))
        ET.parse(self.out / "feed.xml")

    def test_posts_written_in_the_browser_editor(self):
        # Sveltia CMS quotes and folds YAML, adds a Date field, and may leave odd characters in a name
        (self.tmp / "posts" / "2026-12-08-Yes_v2.0.md").write_text(
            "---\ntitle: 'Yes: a question'\ndate: 2026-12-09\nsummary: >-\n  A summary long enough that the editor\n"
            "  folds it over two lines.\n---\nBody.\n", encoding="utf-8")
        (self.tmp / "posts" / "2026-12-10-hand-written.md").write_text(
            "---\ntitle: Why: a question\n---\nBody.\n", encoding="utf-8")
        build.build(self.tmp, self.out)
        page = (self.out / "yes-v2-0" / "index.html").read_text(encoding="utf-8")
        self.assertIn("<h1>Yes: a question</h1>", page)
        self.assertIn("9 December 2026", page)
        self.assertIn("A summary long enough that the editor folds it over two lines.", page)
        self.assertIn("<h1>Why: a question</h1>", (self.out / "hand-written" / "index.html").read_text(encoding="utf-8"))
        self.assertEqual(build.front_matter("---\ntitle: Yes\n---\n")[0]["title"], "Yes")   # not a boolean

    def test_draft_flag_keeps_a_post_off_the_site(self):
        (self.tmp / "posts" / "2026-12-11-half-done.md").write_text(
            "---\ntitle: Half done\ndraft: true\n---\nNot yet.\n", encoding="utf-8")
        build.build(self.tmp, self.out)
        self.assertFalse((self.out / "half-done").exists())
        for f in ("index.html", "feed.xml", "sitemap.xml"):
            self.assertNotIn("half-done", (self.out / f).read_text(encoding="utf-8"), f)
        with self.assertRaises(SystemExit):
            post.crosspost("half-done", self.tmp)

    def test_browser_editor_is_published(self):
        build.build(self.tmp, self.out)
        self.assertIn("sveltia-cms.js", (self.out / "admin" / "index.html").read_text(encoding="utf-8"))
        config = build.yaml.safe_load((self.out / "admin" / "config.yml").read_text(encoding="utf-8"))
        self.assertEqual(config["backend"]["repo"], "josecyc/josecyc.github.io")
        posts = next(c for c in config["collections"] if c["name"] == "posts")
        self.assertEqual(posts["folder"], "posts")
        self.assertEqual(posts["slug"], "{{year}}-{{month}}-{{day}}-{{slug}}")
        self.assertNotIn("publish_mode", {**config, **posts})    # Save goes straight to main
        draft = next(f for f in posts["fields"] if f["name"] == "draft")
        self.assertEqual((draft["widget"], draft["default"]), ("boolean", False))
        self.assertIn("Disallow: /admin/", (self.out / "robots.txt").read_text(encoding="utf-8"))

    def test_footnotes_open_in_a_card(self):
        (self.tmp / "posts" / "2026-12-05-notes.md").write_text(
            "---\ntitle: Notes\n---\nOne.[^a] Two.[^b&#93; Three.[^list]\n\n[^a&#93;: **Rule:** see [this](https://example.com/a_b).\n\n"
            "[^b]: Plain.\n\n[^list]: Items:\n\n    - x\n", encoding="utf-8")
        build.build(self.tmp, self.out)
        page = (self.out / "notes" / "index.html").read_text(encoding="utf-8")
        self.assertIn('<span class="card"><span class="par"><strong>Rule:</strong> see <a href="https://example.com/a_b">this</a>.</span></span>', page)
        self.assertEqual(page.count('class="card"'), 2)             # a note with a list stays a plain footnote
        self.assertEqual(page.count("footnote-backref"), 3)         # the list at the end keeps all of them
        self.assertNotIn("&#93;", page)
        self.assertNotIn('class="card"', (self.out / "feed.xml").read_text(encoding="utf-8").replace("&quot;", '"'))

    def test_comments_only_where_asked(self):
        build.build(self.tmp, self.out)
        plain = (self.out / "aligned-to-what" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("giscus", plain)
        self.assertIn(build.CSP, plain)
        (self.tmp / "posts" / "2026-12-12-talk.md").write_text("---\ntitle: Talk\ncomments: true\n---\nHi.\n", encoding="utf-8")
        build.build(self.tmp, self.out)
        page = (self.out / "talk" / "index.html").read_text(encoding="utf-8")
        self.assertIn('src="https://giscus.app/client.js"', page)
        self.assertIn('data-repo-id="R_kgDOWEzKEA"', page)
        self.assertIn(build.CSP_COMMENTS, page)
        self.assertNotIn("giscus", (self.out / "index.html").read_text(encoding="utf-8"))

    def test_home_needs_the_writing_marker(self):
        home = self.tmp / "home.md"
        home.write_text(home.read_text(encoding="utf-8").replace("<!-- writing -->", ""), encoding="utf-8")
        with self.assertRaises(SystemExit):
            build.build(self.tmp, self.out)

    def test_bad_names_and_front_matter_are_refused(self):
        (self.tmp / "posts" / "Hello World.md").write_text("---\ntitle: x\n---\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            build.build(self.tmp, self.out)
        (self.tmp / "posts" / "Hello World.md").unlink()
        (self.tmp / "posts" / "2026-12-05-untitled.md").write_text("---\nsummary: x\n---\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            build.build(self.tmp, self.out)

    def test_new_publish_crosspost(self):
        d = post.new("Aligned to what? Seventeen traditions", self.tmp, today=date(2026, 12, 6))
        self.assertEqual(d.name, "2026-12-06-aligned-to-what-seventeen-traditions.md")
        with self.assertRaises(SystemExit):                      # the template's placeholder is still there
            post.publish("aligned-to-what-seventeen-traditions", self.tmp)
        d.write_text("---\ntitle: Aligned to what? Seventeen traditions\n---\nMy own words. See [this](/about/).\n", encoding="utf-8")
        p = post.publish("aligned-to-what-seventeen-traditions", self.tmp, today=date(2026, 12, 7))
        self.assertEqual(p.parent.name, "posts")
        self.assertTrue(p.name.startswith("2026-12-07-"))
        self.assertFalse(d.exists())
        title, text = post.crosspost("aligned-to-what-seventeen-traditions", self.tmp)
        self.assertEqual(title, "Aligned to what? Seventeen traditions")
        self.assertTrue(text.startswith("*Cross-posted from [Jose Cruz y Celis](https://josecyc.github.io/aligned-to-what-seventeen-traditions/).*"))
        self.assertIn("[this](https://josecyc.github.io/about/)", text)
        self.assertNotIn("title:", text)
        with self.assertRaises(SystemExit):                      # only published posts are cross-posted
            post.crosspost("secret", self.tmp)

    def test_site_settings(self):
        site = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
        self.assertEqual(site["url"], "https://josecyc.github.io")
        self.assertTrue(site["title"] and site["author"] and site["description"])


if __name__ == "__main__":
    unittest.main()
