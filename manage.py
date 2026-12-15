#!/usr/bin/env python3
"""Edit data/achievements.json through prompts, so you never write JSON by hand.

    python manage.py add        # add an achievement
    python manage.py list       # list achievements (numbered)
    python manage.py remove N   # remove achievement number N (from `list`)
    python manage.py profile    # set or edit your profile

Press Enter to skip an optional question (or keep the current value).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import build

def load(path: Path | None = None) -> dict:
    """Your data (my-data/) or, before you have any, the public sample."""
    path = path or build.data_file()
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"profile": {"name": ""}, "achievements": []}


def save(data: dict, path: Path | None = None) -> None:
    path = path or build.USER_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    errors = build.validate(data)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    secrets = build.find_secrets(text)
    errors += [f"looks like a secret ({s}); not saved" for s in secrets]
    if errors:
        raise build.ValidationError(errors)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def ask(label: str, default: str = "", ask_fn=input) -> str:
    suffix = f" [{default}]" if default else ""
    answer = ask_fn(f"{label}{suffix}: ").strip()
    return answer or default


def ask_valid(label, check, default="", ask_fn=input) -> str:
    """Ask until check(value) returns None (valid). Empty answer is accepted if check allows ''."""
    while True:
        value = ask(label, default, ask_fn)
        err = check(value)
        if err is None:
            return value
        print(f"  ✗ {err}")


def ask_links(label: str, ask_fn=input) -> list[dict]:
    links = []
    print(f"{label} (Enter on title to finish)")
    while True:
        title = ask("  title", ask_fn=ask_fn)
        if not title:
            return links
        url = ask_valid("  url", lambda u: build.check_url(u), ask_fn=ask_fn)
        links.append({"title": title, "url": url})


def ask_yes(label: str, ask_fn=input) -> bool:
    return ask_fn(f"{label} [y/N]: ").strip().lower() in ("y", "yes", "ب", "بله")


def prompt_achievement(ask_fn=input) -> dict:
    item: dict = {}
    item["title"] = ask_valid("Title (required)", lambda v: None if v else "required", ask_fn=ask_fn)
    date = ask_valid(
        "Date YYYY / YYYY-MM / YYYY-MM-DD",
        lambda v: None if not v or build.DATE_RE.match(v) else "use YYYY, YYYY-MM or YYYY-MM-DD",
        ask_fn=ask_fn,
    )
    if date:
        item["date"] = date
    for key, label in (("description", "Description"), ("category", "Category (e.g. project, skill, experience)")):
        v = ask(label, ask_fn=ask_fn)
        if v:
            item[key] = v
    tags = [t.strip() for t in ask("Tags (comma separated)", ask_fn=ask_fn).split(",") if t.strip()]
    if tags:
        item["tags"] = tags
    level = ask_valid(
        f"Level ({'/'.join(build.LEVELS)})",
        lambda v: None if not v or v in build.LEVELS else f"one of: {', '.join(build.LEVELS)}",
        ask_fn=ask_fn,
    )
    if level:
        item["level"] = level
    if ask_yes("Featured?", ask_fn):
        item["featured"] = True
    links = ask_links("Links", ask_fn)
    if links:
        item["links"] = links
    return item


def cmd_add(ask_fn=input) -> None:
    data = load()
    data["achievements"].append(prompt_achievement(ask_fn))
    save(data)
    print("✓ Added. Run `python make.py` to rebuild the site.")


def cmd_list() -> None:
    items = load()["achievements"]
    if not items:
        print("No achievements yet. Use: python manage.py add")
    for i, a in enumerate(items, 1):
        star = "★ " if a.get("featured") else ""
        print(f"{i:>3}. {a.get('date', '----')}  {star}{a['title']}  [{a.get('category', '')}]")


def cmd_remove(num: str, ask_fn=input) -> None:
    data = load()
    try:
        idx = int(num) - 1
        item = data["achievements"][idx]
        if idx < 0:
            raise IndexError
    except (ValueError, IndexError):
        sys.exit(f"No achievement number {num}. See: python manage.py list")
    if ask_yes(f"Delete '{item['title']}'?", ask_fn):
        del data["achievements"][idx]
        save(data)
        print("✓ Removed.")


def cmd_profile(ask_fn=input) -> None:
    data = load()
    p = data.get("profile", {})
    new = {}
    new["name"] = ask_valid("Name (required)", lambda v: None if v else "required", p.get("name", ""), ask_fn)
    for key, label in (("title", "Job title"), ("tagline", "Tagline"), ("about", "About"), ("location", "Location")):
        v = ask(label, p.get(key, ""), ask_fn)
        if v:
            new[key] = v
    new["lang"] = ask_valid("Language (fa/en)", lambda v: None if v in build.LANGS else "fa or en", p.get("lang", "fa"), ask_fn)
    if p.get("links"):
        print(f"Current links kept: {', '.join(l['title'] for l in p['links'])}")
    links = ask_links("Profile links (replaces current ones if you add any)", ask_fn)
    if links or p.get("links"):
        new["links"] = links or p["links"]
    data["profile"] = new
    save(data)
    print("✓ Profile saved. Run `python make.py` to rebuild the site.")


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else ""
    try:
        if cmd == "add":
            cmd_add()
        elif cmd == "list":
            cmd_list()
        elif cmd == "remove" and len(argv) == 2:
            cmd_remove(argv[1])
        elif cmd == "profile":
            cmd_profile()
        else:
            print(__doc__)
            return 2
    except build.ValidationError as exc:
        print("Not saved:", file=sys.stderr)
        for err in exc.errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled; nothing saved.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
