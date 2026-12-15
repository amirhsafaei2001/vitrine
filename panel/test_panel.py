import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ghpublish  # noqa: E402
import server  # noqa: E402


class FakeGitHub:
    """Records calls and answers like the GitHub API. `repo` None = does not exist."""

    def __init__(self, repo=None, root=None, empty=False, private=False, pages=201, ref_status=200):
        self.repo, self.root, self.empty, self.private, self.pages, self.ref_status = repo, root or [], empty, private, pages, ref_status
        self.calls = []

    def __call__(self, method, url, headers, body):
        path = url.replace(ghpublish.API, "")
        data = json.loads(body) if body else None
        self.calls.append((method, path, data))
        assert "Bearer tok" in headers["Authorization"]
        j = lambda o: json.dumps(o).encode()  # noqa: E731
        if path == "/user":
            return 200, j({"login": "ali"})
        if path == "/repos/ali/ali.github.io" and method == "GET":
            return (404, j({})) if self.repo is None else (200, j({"private": self.private, "default_branch": "main"}))
        if path.startswith("/repos/ali/ali.github.io/contents/?"):
            return (404, j({})) if self.empty else (200, j([{"name": n} for n in self.root]))
        if path == "/user/repos":
            self.repo = True
            return 201, j({"default_branch": "main"})
        if "/git/ref/heads/" in path:
            return self.ref_status, j({"object": {"sha": "p1"}})
        if path.endswith("/git/blobs"):
            return 201, j({"sha": "b" + str(len(self.calls))})
        if path.endswith("/git/trees"):
            return 201, j({"sha": "t1"})
        if path.endswith("/git/commits"):
            return 201, j({"sha": "c1"})
        if "/git/refs/heads/" in path:
            return 200, j({})
        if "/contents/" in path and method == "PUT":
            return 201, j({})
        if path.endswith("/pages"):
            return self.pages, j({})
        return 500, j({"message": "unexpected " + path})


FILES = {"index.html": b"<html></html>", "style.css": b"a{}"}


class GitHubTests(unittest.TestCase):
    def gh(self, fake):
        return ghpublish.GitHub("tok", fake)

    def test_whoami(self):
        self.assertEqual(self.gh(FakeGitHub()).whoami(), "ali")

    def test_new_repo_flow_makes_one_commit_and_enables_pages(self):
        fake = FakeGitHub()
        res = self.gh(fake).publish("ali", "ali.github.io", FILES)
        self.assertEqual(res["url"], "https://ali.github.io/")
        self.assertTrue(res["created"])
        self.assertTrue(any(m == "POST" and p.endswith("/pages") for m, p, _ in fake.calls))
        tree = next(d for m, p, d in fake.calls if p.endswith("/git/trees"))
        paths = {t["path"] for t in tree["tree"]}
        self.assertEqual(paths, {"index.html", "style.css", ghpublish.MARKER})
        self.assertNotIn("base_tree", tree)  # removed files must disappear

    def test_foreign_repo_needs_explicit_overwrite(self):
        fake = FakeGitHub(repo=True, root=["index.html", "my-old-site.js"])
        with self.assertRaises(ghpublish.GitHubError):
            self.gh(fake).publish("ali", "ali.github.io", FILES)
        self.assertFalse(any(m in ("POST", "PUT", "PATCH") for m, _, _ in fake.calls))
        self.gh(fake).publish("ali", "ali.github.io", FILES, overwrite=True)

    def test_own_repo_updates_without_overwrite_flag(self):
        fake = FakeGitHub(repo=True, root=["index.html", ghpublish.MARKER])
        self.assertFalse(self.gh(fake).publish("ali", "ali.github.io", FILES)["created"])

    def test_private_repo_refused(self):
        with self.assertRaises(ghpublish.GitHubError):
            self.gh(FakeGitHub(repo=True, private=True)).publish("ali", "ali.github.io", FILES)

    def test_empty_repo_uses_contents_api(self):
        fake = FakeGitHub(repo=True, empty=True, ref_status=409)
        self.gh(fake).publish("ali", "ali.github.io", FILES)
        puts = [p for m, p, _ in fake.calls if m == "PUT" and "/contents/" in p]
        self.assertEqual(len(puts), 3)

    def test_pages_failure_is_a_warning_not_an_error(self):
        res = self.gh(FakeGitHub(pages=422)).publish("ali", "ali.github.io", FILES)
        self.assertTrue(res["warnings"])

    def test_repo_name_and_url(self):
        self.assertFalse(ghpublish.valid_repo_name("../x"))
        self.assertFalse(ghpublish.valid_repo_name("a b"))
        self.assertTrue(ghpublish.valid_repo_name("my-site_1.0"))
        self.assertEqual(ghpublish.site_url("Ali", "ali.github.io"), "https://Ali.github.io/")
        self.assertEqual(ghpublish.site_url("ali", "cv"), "https://ali.github.io/cv/")

    def test_token_never_in_error_messages(self):
        def transport(*a):
            return 401, b'{"message":"Bad credentials"}'
        with self.assertRaises(ghpublish.GitHubError) as ctx:
            ghpublish.GitHub("SECRET-TOKEN", transport).whoami()
        self.assertNotIn("SECRET-TOKEN", str(ctx.exception))


class PanelTests(unittest.TestCase):
    def test_clean_drops_empty_values(self):
        out = server.clean({
            "profile": {"name": " A ", "title": "", "links": [{"title": "", "url": ""}, {"title": "x", "url": "https://e.com"}]},
            "achievements": [{"title": "T", "date": "", "tags": ["", " a "], "featured": False, "links": []}],
        })
        self.assertEqual(out["profile"], {"name": "A", "links": [{"title": "x", "url": "https://e.com"}]})
        self.assertEqual(out["achievements"], [{"title": "T", "tags": ["a"]}])

    def test_safe_join_blocks_traversal(self):
        base = server.ROOT / "static"
        self.assertIsNone(server.safe_join(base, "../build.py"))
        self.assertIsNotNone(server.safe_join(base, "style.css"))

    def test_confirm_needs_valid_one_time_id(self):
        self.assertFalse(server.publish_confirm("wrong", False)["ok"])

    def test_settings_live_outside_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["VITRINE_HOME"] = tmp
            try:
                ghpublish.save_settings({"token": "x"})
                self.assertEqual(ghpublish.load_settings(), {"token": "x"})
                self.assertNotIn(str(server.ROOT), str(ghpublish.settings_path()))
            finally:
                del os.environ["VITRINE_HOME"]

    def test_photo_type_is_checked_by_content(self):
        self.assertEqual(server.photo_ext(b"\xff\xd8\xff\xe0rest"), "jpg")
        self.assertEqual(server.photo_ext(b"RIFF1234WEBPVP8 "), "webp")
        self.assertIsNone(server.photo_ext(b"<svg onload=alert(1)>"))

    def test_connect_rejects_junk_token(self):
        with self.assertRaises(ghpublish.GitHubError):
            server.connect("has space")


if __name__ == "__main__":
    unittest.main()
