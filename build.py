#!/usr/bin/env python3
"""Vitrine build script: data/achievements.json -> dist/ (static HTML).

Usage:
    python build.py                 # validate + build into dist/
    python build.py --validate-only # validate only
Only the Python standard library is used.
"""
from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
SAMPLE_FILE = ROOT / "data" / "sample.json"          # public placeholder content (tracked in git)
USER_FILE = ROOT / "my-data" / "achievements.json"   # your real content (git-ignored, never published to the tool repo)
DATA_FILE = SAMPLE_FILE                              # fixed reference used by tests and CI


def data_file() -> Path:
    """Your own data when it exists, otherwise the sample."""
    return USER_FILE if USER_FILE.is_file() else SAMPLE_FILE
STATIC_DIR = ROOT / "static"
DIST_DIR = ROOT / "dist"

LEVELS = ("Intern", "Junior", "Mid-level", "Senior")
ALLOWED_SCHEMES = ("http", "https", "mailto")
LANGS = {"fa": "rtl", "en": "ltr"}

PROFILE_KEYS = {"name", "title", "tagline", "about", "location", "lang", "links", "photo"}
PHOTO_RE = re.compile(r"^[A-Za-z0-9_-]{1,60}\.(jpg|jpeg|png|webp)$")
LEVEL_LABELS = {
    "fa": {"Intern": "کارآموز", "Junior": "جونیور", "Mid-level": "میدلول", "Senior": "سنیور"},
    "en": {level: level for level in LEVELS},
}
ACHIEVEMENT_KEYS = {"date", "title", "description", "category", "links", "tags", "level", "featured"}
DATE_RE = re.compile(r"^\d{4}(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?)?$")

# Strings for the page UI, per language.
UI = {
    "fa": {
        "skip": "رفتن به محتوا",
        "featured": "دستاوردهای ویژه",
        "all": "همه دستاوردها",
        "search": "جست‌وجو در عنوان و توضیحات",
        "placeholder": "جست‌وجو…",
        "all_cats": "همه",
        "categories": "دسته‌بندی",
        "count": "مورد",
        "empty": "موردی پیدا نشد.",
        "about": "درباره من",
        "links": "پیوندها",
        "external": "(باز شدن در تب جدید)",
        "level": "سطح",
        "undated": "بدون تاریخ",
        "theme": "حالت تاریک",
        "top": "بازگشت به بالا",
        "soon": "این ویترین در حال چیدمان است.",
    },
    "en": {
        "skip": "Skip to content",
        "featured": "Featured",
        "all": "All achievements",
        "search": "Search titles and descriptions",
        "placeholder": "Search…",
        "all_cats": "All",
        "categories": "Category",
        "count": "items",
        "empty": "No results found.",
        "about": "About",
        "links": "Links",
        "external": "(opens in a new tab)",
        "level": "Level",
        "undated": "Undated",
        "theme": "Dark mode",
        "top": "Back to top",
        "soon": "This showcase is being arranged.",
    },
}

# Patterns that must never end up in public data or output.
SECRET_PATTERNS = {
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    "Slack token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    "Google API key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    "generic API key (sk-)": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"),
    "credential assignment": re.compile(
        r"(?i)\b(api[_-]?key|secret|token|passwd|password)\b\"?\s*[:=]\s*\"?[^\s\"',;]{8,}"
    ),
}


class ValidationError(Exception):
    """Raised with a list of human-readable problems."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("\n".join(errors))


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------
def _is_text(value, required: bool = False) -> bool:
    return isinstance(value, str) and (bool(value.strip()) or not required)


def check_url(url) -> str | None:
    """Return an error message, or None if the URL is acceptable."""
    if not isinstance(url, str) or not url.strip():
        return "must be a non-empty string"
    if url != url.strip() or re.search(r"\s", url):
        return "must not contain whitespace"
    parsed = urlparse(url)
    if parsed.scheme not in ALLOWED_SCHEMES:
        return f"scheme must be one of {', '.join(ALLOWED_SCHEMES)} (got {parsed.scheme or 'none'!r})"
    if parsed.scheme in ("http", "https") and not parsed.netloc:
        return "missing host"
    if parsed.scheme == "mailto" and not parsed.path:
        return "missing address"
    return None


def _check_links(links, where: str, errors: list[str]) -> None:
    if not isinstance(links, list):
        errors.append(f"{where}: must be a list of {{title, url}}")
        return
    for i, link in enumerate(links):
        w = f"{where}[{i}]"
        if not isinstance(link, dict):
            errors.append(f"{w}: must be an object with title and url")
            continue
        extra = set(link) - {"title", "url"}
        if extra:
            errors.append(f"{w}: unknown field(s): {', '.join(sorted(extra))}")
        if not _is_text(link.get("title"), True):
            errors.append(f"{w}.title: required, non-empty string")
        err = check_url(link.get("url"))
        if err:
            errors.append(f"{w}.url: {err}")


def validate(data) -> list[str]:
    """Return a list of error strings (empty list = valid)."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["root: must be a JSON object with 'profile' and 'achievements'"]
    extra = set(data) - {"profile", "achievements"}
    if extra:
        errors.append(f"root: unknown field(s): {', '.join(sorted(extra))}")

    profile = data.get("profile")
    if not isinstance(profile, dict):
        errors.append("profile: required object")
    else:
        extra = set(profile) - PROFILE_KEYS
        if extra:
            errors.append(f"profile: unknown field(s): {', '.join(sorted(extra))}")
        if not _is_text(profile.get("name"), True):
            errors.append("profile.name: required, non-empty string")
        for key in ("title", "tagline", "about", "location"):
            if key in profile and not _is_text(profile[key]):
                errors.append(f"profile.{key}: must be a string")
        if "lang" in profile and profile["lang"] not in LANGS:
            errors.append(f"profile.lang: must be one of {', '.join(LANGS)}")
        if "links" in profile:
            _check_links(profile["links"], "profile.links", errors)
        if "photo" in profile and not (isinstance(profile["photo"], str) and PHOTO_RE.match(profile["photo"])):
            errors.append("profile.photo: must be a file name like photo.jpg (jpg, jpeg, png or webp) next to the data file")

    items = data.get("achievements")
    if not isinstance(items, list):
        errors.append("achievements: required list")
        return errors

    for i, item in enumerate(items):
        w = f"achievements[{i}]"
        if not isinstance(item, dict):
            errors.append(f"{w}: must be an object")
            continue
        label = item.get("title") if _is_text(item.get("title")) else None
        if label:
            w = f"{w} ({label[:40]})"
        extra = set(item) - ACHIEVEMENT_KEYS
        if extra:
            errors.append(f"{w}: unknown field(s): {', '.join(sorted(extra))} "
                          f"(allowed: {', '.join(sorted(ACHIEVEMENT_KEYS))})")
        if not _is_text(item.get("title"), True):
            errors.append(f"{w}.title: required, non-empty string")
        if "date" in item:
            d = item["date"]
            if not isinstance(d, str) or not DATE_RE.match(d):
                errors.append(f"{w}.date: must be YYYY, YYYY-MM or YYYY-MM-DD (got {d!r})")
            elif len(d) == 10:
                try:
                    datetime.date.fromisoformat(d)
                except ValueError:
                    errors.append(f"{w}.date: not a real calendar date ({d!r})")
        for key in ("description", "category"):
            if key in item and not _is_text(item[key]):
                errors.append(f"{w}.{key}: must be a string")
        if "level" in item and item["level"] not in LEVELS:
            errors.append(f"{w}.level: must be one of {', '.join(LEVELS)} (got {item['level']!r})")
        if "featured" in item and not isinstance(item["featured"], bool):
            errors.append(f"{w}.featured: must be true or false")
        if "tags" in item:
            tags = item["tags"]
            if not isinstance(tags, list) or not all(_is_text(t, True) for t in tags):
                errors.append(f"{w}.tags: must be a list of non-empty strings")
        if "links" in item:
            _check_links(item["links"], f"{w}.links", errors)
    return errors


def find_secrets(text: str) -> list[str]:
    """Names of secret-like patterns found in text."""
    return [name for name, rx in SECRET_PATTERNS.items() if rx.search(text)]


def load_data(path: Path | None = None) -> dict:
    """Read, scan and validate the JSON file; raise ValidationError on problems."""
    path = Path(path) if path else data_file()
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValidationError([f"cannot read {path}: {exc}"])
    secrets = find_secrets(raw)
    if secrets:
        raise ValidationError(
            [f"{path.name}: looks like it contains a secret ({s}); public data must not." for s in secrets]
        )
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValidationError([f"{path.name}: invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"])
    errors = validate(data)
    if errors:
        raise ValidationError(errors)
    return data


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------
def e(value) -> str:
    return html.escape(str(value), quote=True)


def normalize(text: str) -> str:
    """Lowercase and unify Arabic/Persian letter variants (mirrored in app.js)."""
    return text.replace("ي", "ی").replace("ك", "ک").lower()


def date_key(date: str | None) -> str:
    if not date:
        return ""
    parts = (date.split("-") + ["00", "00"])[:3]
    return "-".join(parts)


def sort_achievements(items: list[dict]) -> list[dict]:
    """Newest first; undated items last; ties keep file order."""
    return sorted(items, key=lambda a: date_key(a.get("date")), reverse=True)


def initials(name: str) -> str:
    words = [w for w in re.split(r"\s+", name.strip()) if w]
    letters = [w[0] for w in words if w[0].isalpha()][:2]
    return "‌".join(letters) if letters else "V"


FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
MONTHS = {
    "fa": ("ژانویه", "فوریه", "مارس", "آوریل", "مه", "ژوئن", "ژوئیه", "اوت", "سپتامبر", "اکتبر", "نوامبر", "دسامبر"),
    "en": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
}


def localize_digits(text: str, lang: str) -> str:
    return text.translate(FA_DIGITS) if lang == "fa" else text


def format_date(date: str, lang: str) -> str:
    """2025 -> 2025, 2025-06 -> Jun 2025, 2025-06-15 -> 15 Jun 2025 (Persian digits and month names for fa)."""
    parts = date.split("-")
    words = [parts[0]]
    if len(parts) >= 2:
        words.insert(0, MONTHS[lang][int(parts[1]) - 1])
    if len(parts) == 3:
        words.insert(0, str(int(parts[2])))
    return localize_digits(" ".join(words), lang)


def render_avatar(name: str) -> str:
    """A seal (stamp): rounded square, double rule, saffron dot."""
    return (
        '<svg class="seal" viewBox="0 0 96 96" width="96" height="96" role="img" '
        f'aria-label="{e(name)}" xmlns="http://www.w3.org/2000/svg">'
        '<rect class="seal-bg" x="2" y="2" width="92" height="92" rx="24"/>'
        '<rect class="seal-line" x="9" y="9" width="78" height="78" rx="18" fill="none" stroke-width="1.5"/>'
        '<circle class="seal-dot" cx="72" cy="24" r="5"/>'
        f'<text class="seal-text" x="48" y="54" text-anchor="middle" dominant-baseline="central">{e(initials(name))}</text>'
        "</svg>"
    )


def render_favicon(name: str) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96">'
        '<rect x="2" y="2" width="92" height="92" rx="24" fill="#1d3f9e"/>'
        '<circle cx="72" cy="24" r="6" fill="#f0b73a"/>'
        '<text x="48" y="54" text-anchor="middle" dominant-baseline="central" '
        f'font-family="sans-serif" font-size="38" font-weight="700" fill="#fff">{e(initials(name))}</text>'
        "</svg>"
    )


def render_link(link: dict, ui: dict) -> str:
    url = link["url"]
    external = urlparse(url).scheme in ("http", "https")
    attrs = ' target="_blank" rel="noopener noreferrer external"' if external else ""
    hint = f'<span class="visually-hidden"> {e(ui["external"])}</span>' if external else ""
    return f'<a href="{e(url)}"{attrs}>{e(link["title"])}{hint}</a>'


def render_level(level: str, ui: dict, lang: str = "en") -> str:
    """Four steps, filled up to the level; the word stays for screen readers and sighted users."""
    n = LEVELS.index(level) + 1
    steps = "".join(f'<i class="{"on" if i < n else ""}"></i>' for i in range(len(LEVELS)))
    label = LEVEL_LABELS[lang][level]
    return f'<span class="level" title="{e(ui["level"])}"><span class="steps" aria-hidden="true">{steps}</span>{e(label)}</span>'


def render_card(a: dict, ui: dict, featured: bool, hue: int | None, lang: str = "en") -> str:
    category = a.get("category", "")
    tags = a.get("tags", [])
    haystack = normalize(" ".join([a["title"], a.get("description", ""), " ".join(tags)]))
    cls = ["card"]
    if featured:
        cls.append("featured")
    if hue is not None:
        cls.append(f"hue-{hue}")
    heading = "h3" if featured else "h4"
    out = [f'<article class="{" ".join(cls)}" data-category="{e(category)}" data-search="{e(haystack)}">']
    meta = []
    if category:
        meta.append(f'<span class="cat">{e(category)}</span>')
    if a.get("date"):
        meta.append(f'<time datetime="{e(a["date"])}">{e(format_date(a["date"], lang))}</time>')
    if meta:
        out.append(f'<div class="meta">{"".join(meta)}</div>')
    out.append(f"<{heading}>{e(a['title'])}</{heading}>")
    if a.get("description"):
        out.append(f"<p>{e(a['description'])}</p>")
    if tags:
        out.append('<ul class="tags">' + "".join(f"<li>{e(t)}</li>" for t in tags) + "</ul>")
    foot = []
    if a.get("level"):
        foot.append(render_level(a["level"], ui, lang))
    if a.get("links"):
        foot.append('<span class="card-links">' + "".join(render_link(l, ui) for l in a["links"]) + "</span>")
    if foot:
        out.append(f'<div class="card-foot">{"".join(foot)}</div>')
    out.append("</article>")
    return "".join(out)


def summary(p: dict) -> str:
    """Meta description: the tagline, else the start of 'about', else the job title."""
    text = p.get("tagline") or p.get("about") or p.get("title") or p["name"]
    text = " ".join(text.split())
    return text if len(text) <= 160 else text[:157].rsplit(" ", 1)[0] + "…"


def json_ld(data: dict) -> str:
    """JSON for a <script type="application/ld+json"> block; '<' is escaped so it can never close the tag."""
    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")


def render_seo(p: dict, lang: str, title: str, description: str, site_url: str | None, items: list[dict]) -> str:
    out = []
    image = site_url + p["photo"] if site_url and p.get("photo") else None
    if site_url:
        out.append(f'<link rel="canonical" href="{e(site_url)}">')
    out += [
        '<meta property="og:type" content="profile">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(description)}">',
        f'<meta property="og:locale" content="{"fa_IR" if lang == "fa" else "en_US"}">',
        '<meta name="twitter:card" content="summary">',
    ]
    if site_url:
        out.append(f'<meta property="og:url" content="{e(site_url)}">')
    if image:
        out.append(f'<meta property="og:image" content="{e(image)}">')

    person: dict = {"@type": "Person", "name": p["name"]}
    if p.get("title"):
        person["jobTitle"] = p["title"]
    if p.get("about") or p.get("tagline"):
        person["description"] = p.get("about") or p["tagline"]
    if site_url:
        person["url"] = site_url
    if image:
        person["image"] = image
    same_as = [l["url"] for l in p.get("links", []) if l["url"].startswith(("http://", "https://"))]
    if same_as:
        person["sameAs"] = same_as
    skills = list(dict.fromkeys(t for a in items for t in a.get("tags", [])))[:30]
    if skills:
        person["knowsAbout"] = skills
    page = {"@context": "https://schema.org", "@type": "ProfilePage", "inLanguage": lang, "mainEntity": person}
    out.append(f'<script type="application/ld+json">{json_ld(page)}</script>')
    return "".join(line + "\n" for line in out)


def normalize_site_url(url: str | None) -> str | None:
    if not url:
        return None
    if check_url(url) or not url.startswith(("http://", "https://")):
        raise ValidationError([f"site URL must be an http(s) address: {url!r}"])
    return url if url.endswith("/") else url + "/"


def render_page(data: dict, site_url: str | None = None) -> str:
    p = data["profile"]
    lang = p.get("lang", "fa")
    ui = UI[lang]
    items = sort_achievements(data["achievements"])
    featured = [a for a in items if a.get("featured")]
    rest = [a for a in items if not a.get("featured")]
    cats = sorted({a["category"] for a in items if a.get("category")}, key=normalize)
    hue_of = {c: i % 4 for i, c in enumerate(cats)}

    def card(a: dict, is_featured: bool) -> str:
        return render_card(a, ui, is_featured, hue_of.get(a.get("category", "")), lang)

    description = summary(p)
    page_title = p["name"] + (f" — {p['title']}" if p.get("title") else "")

    ident = [f'<h1>{e(p["name"])}</h1>']
    if p.get("title"):
        ident.append(f'<p class="role">{e(p["title"])}</p>')
    if p.get("tagline"):
        ident.append(f'<p class="tagline">{e(p["tagline"])}</p>')
    if p.get("location"):
        ident.append(f'<p class="location">{e(p["location"])}</p>')
    nav = ""
    if p.get("links"):
        nav = (
            f'<nav class="profile-links" aria-label="{e(ui["links"])}">'
            + "".join(render_link(l, ui) for l in p["links"])
            + "</nav>"
        )
    portrait = (
        f'<img class="photo" src="{e(p["photo"])}" alt="{e(p["name"])}" width="160" height="160">'
        if p.get("photo") else render_avatar(p["name"])
    )
    about = f'<p class="about">{e(p["about"])}</p>' if p.get("about") else ""
    theme = (
        f'<button class="theme" id="theme" type="button" aria-pressed="false" hidden>'
        f'<span class="visually-hidden">{e(ui["theme"])}</span>'
        '<svg class="i-moon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>'
        '<svg class="i-sun" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><circle cx="12" cy="12" r="4.5"/>'
        '<path d="M12 1.5v3M12 19.5v3M1.5 12h3M19.5 12h3M4.6 4.6l2.1 2.1M17.3 17.3l2.1 2.1M4.6 19.4l2.1-2.1M17.3 6.7l2.1-2.1"/></svg>'
        "</button>"
    )
    hero = (
        '<div class="wall" id="top"><header class="hero">'
        f"{theme}"
        f'<div class="seal-wrap">{portrait}</div>'
        f'<div class="ident">{"".join(ident)}{about}</div>{nav}</header></div>'
    )

    tools = ""
    if items:
        buttons = [f'<button type="button" class="chip" data-filter="" aria-pressed="true">{e(ui["all_cats"])}</button>']
        buttons += [
            f'<button type="button" class="chip" data-filter="{e(c)}" aria-pressed="false">'
            f'<span class="dot hue-{hue_of[c]}" aria-hidden="true"></span>{e(c)}</button>'
            for c in cats
        ]
        tools = (
            f'<div class="tools" id="tools" hidden data-count-label="{e(ui["count"])}">'
            f'<label class="visually-hidden" for="q">{e(ui["search"])}</label>'
            f'<input id="q" type="search" placeholder="{e(ui["placeholder"])}" autocomplete="off">'
            + (f'<div class="chips" role="group" aria-label="{e(ui["categories"])}">{"".join(buttons)}</div>' if cats else "")
            + '<p class="count" id="count" role="status" aria-live="polite"></p></div>'
        )

    featured_html = ""
    if featured:
        featured_html = (
            '<section class="group" id="featured" aria-labelledby="featured-h">'
            f'<h2 id="featured-h">{e(ui["featured"])}</h2>'
            f'<div class="front">{"".join(card(a, True) for a in featured)}</div></section>'
        )

    all_html = ""
    if rest:
        shelves: list[tuple[str, list[dict]]] = []
        for a in rest:
            year = a["date"][:4] if a.get("date") else ui["undated"]
            if not shelves or shelves[-1][0] != year:
                shelves.append((year, []))
            shelves[-1][1].append(a)
        shelf_html = "".join(
            f'<div class="shelf"><h3 class="year">{e(localize_digits(year, lang))}</h3>'
            f'<div class="items">{"".join(card(a, False) for a in group)}</div></div>'
            for year, group in shelves
        )
        all_html = (
            '<section class="group" id="all" aria-labelledby="all-h">'
            f'<h2 id="all-h">{e(ui["all"])}</h2>{shelf_html}</section>'
        )

    if not items:
        all_html = f'<div class="shelf soon"><div class="items"><p>{e(ui["soon"])}</p></div></div>'

    year_now = localize_digits(str(datetime.date.today().year), lang)
    body = [
        f'<a class="skip" href="#main">{e(ui["skip"])}</a>',
        hero,
        '<main id="main">',
        tools,
        featured_html,
        all_html,
        f'<p class="empty" id="empty" hidden>{e(ui["empty"])}</p>',
        "</main>",
        f'<footer><p>© {year_now} {e(p["name"])}</p><a href="#top">{e(ui["top"])}</a></footer>',
        '<script src="app.js" defer></script>',
    ]

    csp = "default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self'; font-src 'self'; base-uri 'none'; form-action 'none'"
    return (
        "<!DOCTYPE html>\n"
        f'<html lang="{lang}" dir="{LANGS[lang]}">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<meta http-equiv="Content-Security-Policy" content="{csp}">\n'
        '<meta name="referrer" content="no-referrer">\n'
        '<meta name="color-scheme" content="light dark">\n'
        f"<title>{e(page_title)}</title>\n"
        f'<meta name="description" content="{e(description)}">\n'
        + render_seo(p, lang, page_title, description, site_url, items)
        + '<meta name="theme-color" content="#183a8c">\n'
        '<link rel="icon" href="favicon.svg" type="image/svg+xml">\n'
        '<link rel="preload" href="fonts/Vazirmatn.woff2" as="font" type="font/woff2" crossorigin>\n'
        '<script src="theme.js"></script>\n'
        '<link rel="stylesheet" href="style.css">\n'
        "</head>\n<body>\n" + "\n".join(b for b in body if b) + "\n</body>\n</html>\n"
    )


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------
def build(data_path: Path | None = None, out_dir: Path = DIST_DIR, static_dir: Path = STATIC_DIR,
          site_url: str | None = None) -> Path:
    data_path = Path(data_path) if data_path else data_file()
    data = load_data(data_path)
    site_url = normalize_site_url(site_url)
    photo = data["profile"].get("photo")
    photo_file = data_path.parent / photo if photo else None
    if photo_file and not photo_file.is_file():
        raise ValidationError([f"profile.photo: {photo} not found next to {data_path.name}"])
    page = render_page(data, site_url)
    leaked = find_secrets(page)
    if leaked:
        raise ValidationError([f"generated HTML looks like it contains a secret ({s})" for s in leaked])
    out_dir = Path(out_dir)
    if out_dir.name != "dist":
        raise ValidationError([f"refusing to clean output directory not named 'dist': {out_dir}"])
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    (out_dir / "index.html").write_text(page, encoding="utf-8")
    (out_dir / "favicon.svg").write_text(render_favicon(data["profile"]["name"]), encoding="utf-8")
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")
    if photo_file:
        shutil.copyfile(photo_file, out_dir / photo)
    robots = "User-agent: *\nAllow: /\n"
    if site_url:
        robots += f"Sitemap: {site_url}sitemap.xml\n"
        (out_dir / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"  <url><loc>{e(site_url)}</loc><lastmod>{datetime.date.today().isoformat()}</lastmod></url>\n"
            "</urlset>\n",
            encoding="utf-8",
        )
    (out_dir / "robots.txt").write_text(robots, encoding="utf-8")
    for name in ("style.css", "app.js", "theme.js"):
        shutil.copyfile(Path(static_dir) / name, out_dir / name)
    fonts = Path(static_dir) / "fonts"
    if fonts.is_dir():
        shutil.copytree(fonts, out_dir / "fonts")
    return out_dir


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build the Vitrine static site.")
    ap.add_argument("--validate-only", action="store_true", help="only validate the JSON data")
    args = ap.parse_args(argv)
    try:
        if args.validate_only:
            data = load_data()
            print(f"OK: {len(data['achievements'])} achievements are valid.")
        else:
            out = build(site_url=os.environ.get("VITRINE_SITE_URL"))
            print(f"Built site into {out}")
    except ValidationError as exc:
        print("Build failed:", file=sys.stderr)
        for err in exc.errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
