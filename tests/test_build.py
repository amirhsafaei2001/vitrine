import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402

BASE = {
    "profile": {"name": "Test User", "lang": "en"},
    "achievements": [{"title": "One"}],
}


def make(**changes):
    data = copy.deepcopy(BASE)
    data["achievements"][0].update(changes)
    return data


class ValidationTests(unittest.TestCase):
    def test_minimal_is_valid(self):
        self.assertEqual(build.validate(BASE), [])

    def test_real_data_file_is_valid(self):
        build.load_data(build.DATA_FILE)

    def test_title_required(self):
        data = make()
        del data["achievements"][0]["title"]
        self.assertTrue(any("title" in e for e in build.validate(data)))

    def test_unknown_field_rejected(self):
        self.assertTrue(any("tittle" in e for e in build.validate(make(tittle="x"))))

    def test_bad_level_and_date(self):
        self.assertTrue(build.validate(make(level="Guru")))
        for bad in ("2024-13", "24-01", "2023-02-30", 2024):
            self.assertTrue(build.validate(make(date=bad)), bad)
        for good in ("2024", "2024-05", "2024-05-31"):
            self.assertEqual(build.validate(make(date=good)), [], good)

    def test_dangerous_urls_rejected(self):
        for url in ("javascript:alert(1)", "data:text/html,x", "ftp://x.com", "https://", "/relative"):
            data = make(links=[{"title": "x", "url": url}])
            self.assertTrue(build.validate(data), url)

    def test_types(self):
        self.assertTrue(build.validate(make(featured="yes")))
        self.assertTrue(build.validate(make(tags="a,b")))
        self.assertTrue(build.validate(make(tags=[""])))

    def test_secret_detection(self):
        self.assertTrue(build.find_secrets("key AKIAABCDEFGHIJKLMNOP"))
        self.assertTrue(build.find_secrets('"api_key": "abcd1234efgh5678"'))
        self.assertFalse(build.find_secrets("A normal description about tokens and passwords."))


class RenderTests(unittest.TestCase):
    def test_html_is_escaped(self):
        data = make(title="<script>alert(1)</script>", description='"><img src=x onerror=alert(1)>')
        page = build.render_page(data)
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("<img src=x", page)
        self.assertIn("&lt;script&gt;", page)

    def test_external_links_are_safe(self):
        page = build.render_page(make(links=[{"title": "Site", "url": "https://example.com/?a=1&b=2"}]))
        self.assertIn('rel="noopener noreferrer external"', page)
        self.assertIn('target="_blank"', page)
        self.assertIn("a=1&amp;b=2", page)

    def test_sorting_newest_first_undated_last(self):
        data = copy.deepcopy(BASE)
        data["achievements"] = [
            {"title": "old", "date": "2020"},
            {"title": "none"},
            {"title": "new", "date": "2024-05"},
            {"title": "mid", "date": "2022-01-15"},
        ]
        order = [a["title"] for a in build.sort_achievements(data["achievements"])]
        self.assertEqual(order, ["new", "mid", "old", "none"])

    def test_featured_section_first(self):
        data = copy.deepcopy(BASE)
        data["achievements"] = [{"title": "plain", "date": "2025"}, {"title": "star", "date": "2020", "featured": True}]
        page = build.render_page(data)
        self.assertLess(page.index('id="featured"'), page.index('id="all"'))

    def test_optional_fields_absent(self):
        page = build.render_page(BASE)
        self.assertNotIn('class="tags"', page)
        self.assertNotIn("<time", page)


class LocalizationTests(unittest.TestCase):
    def test_dates_are_localized(self):
        self.assertEqual(build.format_date("2025-06", "en"), "Jun 2025")
        self.assertEqual(build.format_date("2025-06-05", "en"), "5 Jun 2025")
        self.assertEqual(build.format_date("2025", "fa"), "۲۰۲۵")
        self.assertEqual(build.format_date("2025-06", "fa"), "ژوئن ۲۰۲۵")

    def test_persian_page_uses_persian_digits_but_keeps_iso_datetime(self):
        data = copy.deepcopy(BASE)
        data["profile"]["lang"] = "fa"
        data["achievements"][0]["date"] = "2024-03"
        page = build.render_page(data)
        self.assertIn('datetime="2024-03"', page)
        self.assertIn("مارس ۲۰۲۴", page)
        self.assertIn('class="year">۲۰۲۴<', page)

    def test_theme_switch_and_script_present(self):
        page = build.render_page(BASE)
        self.assertIn('<script src="theme.js"></script>', page)
        self.assertIn('id="theme"', page)

    def test_empty_showcase_has_a_message(self):
        data = copy.deepcopy(BASE)
        data["achievements"] = []
        self.assertIn('class="shelf soon"', build.render_page(data))


class SeoAndPhotoTests(unittest.TestCase):
    def test_seo_tags_with_site_url(self):
        data = copy.deepcopy(BASE)
        data["profile"].update(title="Designer", tagline="I design things", links=[{"title": "GH", "url": "https://github.com/x"}])
        data["achievements"][0]["tags"] = ["Figma"]
        page = build.render_page(data, "https://x.github.io/")
        self.assertIn('<link rel="canonical" href="https://x.github.io/">', page)
        self.assertIn('property="og:title"', page)
        self.assertIn('"@type": "ProfilePage"', page)
        self.assertIn('"knowsAbout": ["Figma"]', page)
        self.assertIn('<meta name="description" content="I design things">', page)

    def test_json_ld_cannot_break_out_of_script(self):
        data = copy.deepcopy(BASE)
        data["profile"]["title"] = "</script><script>alert(1)</script>"
        page = build.render_page(data)
        block = page.split('application/ld+json">', 1)[1].split("</script>", 1)[0]
        self.assertNotIn("<", block)

    def test_sitemap_and_robots(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = build.build(build.SAMPLE_FILE, Path(tmp) / "dist", site_url="https://x.github.io/cv")
            self.assertIn("<loc>https://x.github.io/cv/</loc>", (out / "sitemap.xml").read_text(encoding="utf-8"))
            self.assertIn("Sitemap: https://x.github.io/cv/sitemap.xml", (out / "robots.txt").read_text(encoding="utf-8"))
            out = build.build(build.SAMPLE_FILE, Path(tmp) / "dist")
            self.assertFalse((out / "sitemap.xml").exists())
            with self.assertRaises(build.ValidationError):
                build.build(build.SAMPLE_FILE, Path(tmp) / "dist", site_url="javascript:alert(1)")

    def test_photo_is_validated_rendered_and_copied(self):
        for bad in ("../x.jpg", "a/b.png", "x.gif", "x.svg"):
            self.assertTrue(build.validate({"profile": {"name": "A", "photo": bad}, "achievements": []}), bad)
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "data.json"
            src.write_text(json.dumps({"profile": {"name": "A", "photo": "photo.webp"}, "achievements": []}), encoding="utf-8")
            with self.assertRaises(build.ValidationError):
                build.build(src, Path(tmp) / "dist")  # file missing
            (Path(tmp) / "photo.webp").write_bytes(b"RIFF0000WEBP")
            out = build.build(src, Path(tmp) / "dist")
            self.assertTrue((out / "photo.webp").is_file())
            self.assertIn('<img class="photo" src="photo.webp"', (out / "index.html").read_text(encoding="utf-8"))

    def test_levels_are_translated_for_persian(self):
        data = copy.deepcopy(BASE)
        data["profile"]["lang"] = "fa"
        data["achievements"][0]["level"] = "Mid-level"
        self.assertIn("میدلول", build.render_page(data))


class BuildTests(unittest.TestCase):
    def test_build_outputs_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = build.build(build.DATA_FILE, Path(tmp) / "dist")
            for name in ("index.html", "style.css", "app.js", "theme.js", "favicon.svg", ".nojekyll", "robots.txt", "fonts/Vazirmatn.woff2", "fonts/OFL.txt"):
                self.assertTrue((out / name).is_file(), name)

    def test_invalid_data_stops_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text(json.dumps({"profile": {}, "achievements": [{}]}), encoding="utf-8")
            with self.assertRaises(build.ValidationError) as ctx:
                build.build(bad, Path(tmp) / "dist")
            self.assertGreaterEqual(len(ctx.exception.errors), 2)
            self.assertFalse((Path(tmp) / "dist").exists())

    def test_invalid_json_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text("{oops", encoding="utf-8")
            with self.assertRaises(build.ValidationError) as ctx:
                build.load_data(bad)
            self.assertIn("line", ctx.exception.errors[0])

    def test_refuses_non_dist_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(build.ValidationError):
                build.build(build.DATA_FILE, Path(tmp))


class ManageTests(unittest.TestCase):
    def test_prompt_achievement_builds_valid_record(self):
        import manage
        answers = iter(["My title", "2024-05", "desc", "project", "Python, Go", "Senior", "y", "Repo", "https://example.com", ""])
        item = manage.prompt_achievement(lambda _p: next(answers))
        self.assertEqual(item["tags"], ["Python", "Go"])
        self.assertTrue(item["featured"])
        self.assertEqual(build.validate({"profile": {"name": "x"}, "achievements": [item]}), [])

    def test_save_rejects_invalid_and_keeps_file(self):
        import manage
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.json"
            manage.save(copy.deepcopy(BASE), path)
            bad = copy.deepcopy(BASE)
            bad["achievements"].append({"title": "x", "level": "Guru"})
            with self.assertRaises(build.ValidationError):
                manage.save(bad, path)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), BASE)


if __name__ == "__main__":
    unittest.main()
