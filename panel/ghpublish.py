"""Publish the built site to the user's own GitHub Pages using only the GitHub REST API.

No git, no gh CLI, no Actions: just a personal access token. The transport is
injectable so everything can be tested without network access.
"""
from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.github.com"
MARKER = ".vitrine"  # marks a repo as managed by Vitrine, so we never overwrite someone else's site by accident
REPO_RE = re.compile(r"^[A-Za-z0-9._-]{1,100}$")
HARMLESS_ROOT_FILES = {"readme.md", "license", ".gitignore", "license.md"}
TOKEN_URL = "https://github.com/settings/tokens/new?description=Vitrine&scopes=public_repo"


class GitHubError(Exception):
    """An error whose message is safe and useful to show to the user."""


# ---------------------------------------------------------------- settings (outside the project folder)
def settings_path() -> Path:
    return Path(os.environ.get("VITRINE_HOME") or Path.home() / ".vitrine") / "settings.json"


def load_settings() -> dict:
    try:
        return json.loads(settings_path().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def save_settings(settings: dict) -> None:
    p = settings_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        p.chmod(0o600)
    except OSError:
        pass


# ---------------------------------------------------------------- transport
def default_transport(method: str, url: str, headers: dict, body: bytes | None) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
    except (urllib.error.URLError, TimeoutError, OSError):
        raise GitHubError("اتصال به GitHub برقرار نشد. اینترنت را بررسی کنید و دوباره تلاش کنید.") from None


def valid_repo_name(name: str) -> bool:
    return bool(REPO_RE.match(name)) and name not in (".", "..") and not name.endswith(".git")


def site_url(login: str, repo: str) -> str:
    if repo.lower() == f"{login}.github.io".lower():
        return f"https://{login}.github.io/"
    return f"https://{login}.github.io/{repo}/"


class GitHub:
    def __init__(self, token: str, transport=default_transport):
        self._token = token
        self._transport = transport

    def call(self, method: str, path: str, payload: dict | None = None) -> tuple[int, object]:
        headers = {
            "Authorization": f"Bearer {self._token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "Vitrine-Panel",
        }
        body = None
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        status, raw = self._transport(method, API + path, headers, body)
        try:
            data = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            data = {}
        return status, data

    def need(self, status: int, data, ok: tuple[int, ...], what: str):
        if status in ok:
            return data
        if status == 401:
            raise GitHubError("توکن معتبر نیست یا منقضی شده است. یک توکن تازه بسازید و دوباره متصل شوید.")
        if status == 403:
            raise GitHubError(f"GitHub اجازهٔ «{what}» را نداد. مطمئن شوید توکن دسترسی public_repo دارد. (محدودیت تعداد درخواست هم ممکن است؛ کمی بعد دوباره امتحان کنید.)")
        msg = data.get("message", "") if isinstance(data, dict) else ""
        raise GitHubError(f"«{what}» انجام نشد (کد {status}). {msg}".strip())

    # ---- account
    def whoami(self) -> str:
        status, data = self.call("GET", "/user")
        return self.need(status, data, (200,), "خواندن حساب")["login"]

    # ---- what would publishing do?
    def inspect(self, login: str, repo: str) -> dict:
        info = {"exists": False, "empty": True, "foreign": False, "private": False, "branch": "main"}
        status, data = self.call("GET", f"/repos/{login}/{repo}")
        if status == 404:
            return info
        data = self.need(status, data, (200,), "خواندن مخزن")
        info.update(exists=True, private=bool(data.get("private")), branch=data.get("default_branch") or "main")
        status, listing = self.call("GET", f"/repos/{login}/{repo}/contents/?ref={info['branch']}")
        if status == 200 and isinstance(listing, list):
            names = {i.get("name", "").lower() for i in listing}
            real = names - HARMLESS_ROOT_FILES
            info["empty"] = not real
            info["foreign"] = bool(real) and MARKER not in names
        return info

    # ---- publish
    def publish(self, login: str, repo: str, files: dict[str, bytes], overwrite: bool = False) -> dict:
        if not valid_repo_name(repo):
            raise GitHubError("نام مخزن فقط می‌تواند شامل حروف انگلیسی، عدد، نقطه، خط تیره و زیرخط باشد.")
        info = self.inspect(login, repo)
        if info["private"]:
            raise GitHubError("این مخزن خصوصی است و GitHub Pages در حساب رایگان برای آن کار نمی‌کند. نام دیگری انتخاب کنید یا مخزن را عمومی کنید.")
        if info["foreign"] and not overwrite:
            raise GitHubError("این مخزن محتوای دیگری دارد و تأیید جایگزینی داده نشده است.")
        files = dict(files)
        files[MARKER] = b"Managed by Vitrine\n"

        if not info["exists"]:
            status, data = self.call("POST", "/user/repos", {
                "name": repo, "description": "My portfolio, built with Vitrine",
                "homepage": site_url(login, repo), "auto_init": True, "private": False,
            })
            data = self.need(status, data, (201,), "ساخت مخزن")
            info["branch"] = data.get("default_branch") or "main"

        branch = info["branch"]
        self._commit(login, repo, branch, files)
        warnings = self._enable_pages(login, repo, branch)
        return {"url": site_url(login, repo), "created": not info["exists"], "warnings": warnings}

    def _commit(self, login: str, repo: str, branch: str, files: dict[str, bytes]) -> None:
        base = f"/repos/{login}/{repo}"
        message = "Update site (Vitrine)"
        status, ref = self.call("GET", f"{base}/git/ref/heads/{branch}")
        if status in (404, 409):  # empty repository: the Contents API can create the first commit
            for path, content in files.items():
                s, d = self.call("PUT", f"{base}/contents/{path}", {
                    "message": message, "branch": branch, "content": base64.b64encode(content).decode()})
                self.need(s, d, (200, 201), f"ارسال {path}")
            return
        parent = self.need(status, ref, (200,), "خواندن شاخه")["object"]["sha"]
        tree = []
        for path, content in files.items():
            s, d = self.call("POST", f"{base}/git/blobs", {"content": base64.b64encode(content).decode(), "encoding": "base64"})
            tree.append({"path": path, "mode": "100644", "type": "blob", "sha": self.need(s, d, (201,), f"ارسال {path}")["sha"]})
        s, d = self.call("POST", f"{base}/git/trees", {"tree": tree})  # no base_tree: removed files disappear
        tree_sha = self.need(s, d, (201,), "ساخت درخت فایل‌ها")["sha"]
        s, d = self.call("POST", f"{base}/git/commits", {"message": message, "tree": tree_sha, "parents": [parent]})
        commit_sha = self.need(s, d, (201,), "ساخت commit")["sha"]
        s, d = self.call("PATCH", f"{base}/git/refs/heads/{branch}", {"sha": commit_sha})
        self.need(s, d, (200,), "به‌روزرسانی شاخه")

    def _enable_pages(self, login: str, repo: str, branch: str) -> list[str]:
        source = {"source": {"branch": branch, "path": "/"}}
        status, data = self.call("POST", f"/repos/{login}/{repo}/pages", source)
        if status == 409:  # already enabled: make sure it points at the right branch
            status, data = self.call("PUT", f"/repos/{login}/{repo}/pages", source)
        if status in (200, 201, 204):
            return []
        return [
            "سایت ارسال شد، اما فعال‌سازی خودکار GitHub Pages انجام نشد. "
            f"در GitHub به Settings ← Pages بروید و Branch را روی {branch} و پوشه را روی / (root) بگذارید."
        ]
