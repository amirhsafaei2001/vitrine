#!/usr/bin/env python3
"""Vitrine panel: edit locally, then publish your site to your own GitHub Pages.

    python panel/server.py [--port 8765] [--no-browser]

- Listens on 127.0.0.1 only.
- Your content lives in my-data/ (git-ignored). The GitHub token lives in ~/.vitrine/ (outside the project).
- Publishing uses the GitHub web API directly: no git or GitHub account setup on this computer is required.
- Nothing is published without an explicit confirmation of the exact files, every time.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import mimetypes
import secrets
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PANEL_DIR = Path(__file__).resolve().parent
ROOT = PANEL_DIR.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PANEL_DIR))
import build  # noqa: E402
import ghpublish  # noqa: E402
import manage  # noqa: E402

TOKEN = secrets.token_urlsafe(24)
PENDING: dict = {"id": None, "digest": None, "repo": None}
LOCK = threading.Lock()
MAX_BODY = 4_000_000
MAX_PHOTO = 1_500_000
PHOTO_TYPES = {b"\xff\xd8\xff": "jpg", b"\x89PNG": "png"}
ASSETS = {"/panel.js": "text/javascript", "/panel.css": "text/css"}


# ---------------------------------------------------------------- data
def clean(data: dict) -> dict:
    """Drop empty optional values so the JSON stays tidy."""

    def tidy(d: dict) -> dict:
        out = {}
        for k, v in d.items():
            if isinstance(v, str):
                v = v.strip()
            if v in ("", [], None) or v is False:
                continue
            out[k] = v
        return out

    def tidy_links(links):
        if not isinstance(links, list):
            return links
        tidied = [tidy(l) if isinstance(l, dict) else l for l in links]
        return [l for l in tidied if l not in ([], {}, "")]

    profile = dict(data.get("profile") or {})
    if "links" in profile:
        profile["links"] = tidy_links(profile["links"])
    items = []
    for a in data.get("achievements") or []:
        if isinstance(a, dict):
            a = dict(a)
            if "links" in a:
                a["links"] = tidy_links(a["links"])
            if isinstance(a.get("tags"), list):
                a["tags"] = [t.strip() for t in a["tags"] if isinstance(t, str) and t.strip()]
            a = tidy(a)
        items.append(a)
    return {"profile": tidy(profile), "achievements": items}


def save_and_build(data: dict) -> None:
    manage.save(clean(data))
    build.build()


def photo_ext(raw: bytes) -> str | None:
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "webp"
    for magic, ext in PHOTO_TYPES.items():
        if raw.startswith(magic):
            return ext
    return None


def set_photo(data_url: str) -> dict:
    """Store an uploaded portrait as my-data/photo.<ext> and point the profile at it. Empty = remove."""
    if not onboarded():
        return {"ok": False, "problem": "ابتدا اطلاعات خودتان را ثبت کنید."}
    data = manage.load(build.USER_FILE)
    folder = build.USER_FILE.parent
    for old in folder.glob("photo.*"):
        old.unlink()
    if not data_url:
        data["profile"].pop("photo", None)
        save_and_build(data)
        return {"ok": True, "photo": None}
    try:
        raw = base64.b64decode(data_url.split(",", 1)[-1], validate=True)
    except ValueError:
        return {"ok": False, "problem": "فایل تصویر خوانده نشد."}
    ext = photo_ext(raw)
    if not ext:
        return {"ok": False, "problem": "فقط تصویر JPG، PNG یا WebP پذیرفته می‌شود."}
    if len(raw) > MAX_PHOTO:
        return {"ok": False, "problem": "حجم تصویر زیاد است؛ تصویری کوچک‌تر انتخاب کنید."}
    name = f"photo.{ext}"
    (folder / name).write_bytes(raw)
    data["profile"]["photo"] = name
    save_and_build(data)
    return {"ok": True, "photo": name}


def onboarded() -> bool:
    return build.USER_FILE.is_file()


# ---------------------------------------------------------------- publishing
def site_files() -> dict[str, bytes]:
    root = build.DIST_DIR
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def digest_of(files: dict[str, bytes]) -> str:
    h = hashlib.sha256()
    for path in sorted(files):
        h.update(path.encode() + b"\0" + files[path] + b"\0")
    return h.hexdigest()


def client() -> tuple[ghpublish.GitHub, dict]:
    st = ghpublish.load_settings()
    if not st.get("token"):
        raise ghpublish.GitHubError("ابتدا به GitHub وصل شوید.")
    return ghpublish.GitHub(st["token"]), st


def state() -> dict:
    st = ghpublish.load_settings()
    login = st.get("login") if st.get("token") else None
    return {
        "onboarded": onboarded(),
        "data": manage.load(build.USER_FILE) if onboarded() else {"profile": {}, "achievements": []},
        "github": {"connected": bool(login), "login": login},
        "repo": st.get("repo") or (f"{login}.github.io" if login else ""),
        "token_url": ghpublish.TOKEN_URL,
    }


def connect(token: str) -> dict:
    token = token.strip()
    if not token or len(token) > 255 or any(c.isspace() for c in token):
        raise ghpublish.GitHubError("توکن را همان‌طور که GitHub نشان داده، بدون فاصله، بچسبانید.")
    login = ghpublish.GitHub(token).whoami()
    st = ghpublish.load_settings()
    st.update(token=token, login=login)
    ghpublish.save_settings(st)
    return {"ok": True, "login": login}


def disconnect() -> dict:
    st = ghpublish.load_settings()
    st.pop("token", None)
    st.pop("login", None)
    ghpublish.save_settings(st)
    return {"ok": True}


def publish_preview(repo: str) -> dict:
    if not onboarded():
        return {"ok": False, "problem": "ابتدا اطلاعات خودتان را ثبت کنید."}
    gh, st = client()
    login = st["login"]
    repo = (repo or f"{login}.github.io").strip()
    if not ghpublish.valid_repo_name(repo):
        return {"ok": False, "problem": "نام مخزن فقط می‌تواند شامل حروف انگلیسی، عدد، نقطه، خط تیره و زیرخط باشد."}
    build.build(site_url=ghpublish.site_url(login, repo))  # fresh, validated, secret-scanned output
    files = site_files()
    info = gh.inspect(login, repo)
    if info["private"]:
        return {"ok": False, "problem": "این مخزن خصوصی است و GitHub Pages در حساب رایگان برای آن کار نمی‌کند. نام دیگری انتخاب کنید."}
    with LOCK:
        PENDING.update(id=secrets.token_urlsafe(16), digest=digest_of(files), repo=repo)
        confirm_id = PENDING["id"]
    return {
        "ok": True, "confirm_id": confirm_id, "login": login, "repo": repo,
        "url": ghpublish.site_url(login, repo), "exists": info["exists"], "foreign": info["foreign"],
        "files": [{"path": p, "size": len(b)} for p, b in files.items()],
    }


def publish_confirm(confirm_id: str, overwrite: bool) -> dict:
    with LOCK:
        valid = PENDING["id"] is not None and secrets.compare_digest(str(confirm_id), PENDING["id"])
        digest, repo = PENDING["digest"], PENDING["repo"]
        PENDING.update(id=None, digest=None, repo=None)  # one-time use
    if not valid:
        return {"ok": False, "problem": "تأیید منقضی شده است. دوباره از ابتدای انتشار شروع کنید."}
    gh, st = client()
    build.build(site_url=ghpublish.site_url(st["login"], repo))
    files = site_files()
    if digest_of(files) != digest:
        return {"ok": False, "problem": "محتوا بعد از تأیید تغییر کرده است. دوباره از ابتدای انتشار شروع کنید."}
    result = gh.publish(st["login"], repo, files, overwrite=bool(overwrite))
    st["repo"] = repo
    ghpublish.save_settings(st)
    return {"ok": True, **result}


# ---------------------------------------------------------------- http
def safe_join(base: Path, url_path: str) -> Path | None:
    rel = url_path.lstrip("/") or "index.html"
    target = (base / rel).resolve()
    if target != base.resolve() and base.resolve() not in target.parents:
        return None
    if target.is_dir():
        target = target / "index.html"
    return target if target.is_file() else None


class Handler(BaseHTTPRequestHandler):
    server_version = "VitrinePanel"

    def log_message(self, *a):
        pass

    def _host_ok(self) -> bool:
        port = self.server.server_address[1]
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200) -> None:
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self):  # noqa: N802
        if not self._host_ok():
            return self._send(403, b"forbidden", "text/plain")
        path = self.path.split("?")[0]
        if path == "/":
            html = (PANEL_DIR / "index.html").read_text(encoding="utf-8").replace("__TOKEN__", TOKEN)
            csp = ("default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
                   "frame-src 'self'; img-src 'self' blob:; font-src 'self'; base-uri 'none'; form-action 'none'")
            return self._send(200, html.encode("utf-8"), "text/html; charset=utf-8", {"Content-Security-Policy": csp})
        if path == "/theme.js":
            return self._send(200, (build.STATIC_DIR / "theme.js").read_bytes(), "text/javascript; charset=utf-8")
        if path in ASSETS:
            return self._send(200, (PANEL_DIR / path.lstrip("/")).read_bytes(), ASSETS[path] + "; charset=utf-8")
        if path == "/api/state":
            return self._json(state())
        if path.startswith("/site/"):
            f = safe_join(build.DIST_DIR, path[len("/site/"):])
            if f is None:
                return self._send(404, b"not built yet", "text/plain")
            ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
            return self._send(200, f.read_bytes(), ctype + ("; charset=utf-8" if ctype.startswith("text/") else ""))
        return self._send(404, b"not found", "text/plain")

    def do_POST(self):  # noqa: N802
        if not self._host_ok():
            return self._send(403, b"forbidden", "text/plain")
        if self.headers.get("X-Vitrine-Token") != TOKEN or "application/json" not in (self.headers.get("Content-Type") or ""):
            return self._json({"ok": False, "problem": "unauthorized"}, 403)
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self._json({"ok": False, "problem": "too large"}, 413)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._json({"ok": False, "problem": "bad JSON"}, 400)
        try:
            if self.path == "/api/data":
                save_and_build(body)
                return self._json({"ok": True})
            if self.path == "/api/photo":
                return self._json(set_photo(str(body.get("image", ""))))
            if self.path == "/api/github/connect":
                return self._json(connect(str(body.get("token", ""))))
            if self.path == "/api/github/disconnect":
                return self._json(disconnect())
            if self.path == "/api/publish/preview":
                return self._json(publish_preview(str(body.get("repo", ""))))
            if self.path == "/api/publish/confirm":
                return self._json(publish_confirm(body.get("confirm_id", ""), bool(body.get("overwrite"))))
        except build.ValidationError as exc:
            return self._json({"ok": False, "errors": exc.errors}, 400)
        except ghpublish.GitHubError as exc:
            return self._json({"ok": False, "problem": str(exc)}, 200)
        except OSError as exc:
            return self._json({"ok": False, "problem": str(exc)}, 500)
        return self._json({"ok": False, "problem": "not found"}, 404)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    try:
        build.build()  # so the preview works right away
    except build.ValidationError as exc:
        print("Warning: site not built yet:", *exc.errors, sep="\n  - ")
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}/"
    print(f"Vitrine panel: {url}   (Ctrl+C to stop)")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
