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
        for name in ("site.json", "static", "pages"):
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
        self.assertIn('href="/aligned-to-what/"', home)
        self.assertIn("A test post.", home)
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
        self.assertIn("Nothing published yet", (self.out / "index.html").read_text(encoding="utf-8"))
        ET.parse(self.out / "feed.xml")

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
