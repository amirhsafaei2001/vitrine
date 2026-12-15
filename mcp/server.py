#!/usr/bin/env python3
"""Vitrine MCP server: lets any MCP-capable agent read and edit your portfolio data and build the site.

    python mcp/server.py

Speaks the Model Context Protocol over stdio (newline-delimited JSON-RPC 2.0) using only the
Python standard library. It edits my-data/achievements.json with the same validation as the panel.
Publishing is deliberately not exposed: the person publishes from the panel after seeing a preview.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402
import manage  # noqa: E402

PROTOCOL_VERSION = "2025-06-18"
SERVER_INFO = {"name": "vitrine", "version": "1.0.0"}

LINKS_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {"title": {"type": "string"}, "url": {"type": "string", "description": "https://, http:// or mailto:"}},
        "required": ["title", "url"],
    },
}
ACHIEVEMENT_FIELDS = {
    "title": {"type": "string"},
    "date": {"type": "string", "description": "YYYY, YYYY-MM or YYYY-MM-DD"},
    "description": {"type": "string"},
    "category": {"type": "string", "description": "Free text, e.g. Project, Experience, Skill, Certificate"},
    "tags": {"type": "array", "items": {"type": "string"}},
    "level": {"type": "string", "enum": list(build.LEVELS)},
    "featured": {"type": "boolean", "description": "Show at the top of the page"},
    "links": LINKS_SCHEMA,
}
PROFILE_FIELDS = {
    "name": {"type": "string"},
    "title": {"type": "string", "description": "Job title"},
    "tagline": {"type": "string", "description": "One sentence under the name"},
    "about": {"type": "string"},
    "location": {"type": "string"},
    "lang": {"type": "string", "enum": list(build.LANGS), "description": "Site language: fa (RTL) or en"},
    "links": LINKS_SCHEMA,
}
INDEX = {"type": "integer", "minimum": 0, "description": "Position from list_achievements"}

TOOLS = [
    {
        "name": "get_portfolio",
        "description": "Return the whole portfolio (profile and achievements, each achievement with its index). "
                       "Call this first to see what exists.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "set_profile",
        "description": "Create or update the profile. Only the given fields change; pass an empty string to clear one. "
                       "A name is required before anything else can be saved.",
        "inputSchema": {"type": "object", "properties": PROFILE_FIELDS},
    },
    {
        "name": "add_achievement",
        "description": "Add an achievement (a project, job, skill, certificate, award…). Only the title is required.",
        "inputSchema": {"type": "object", "properties": ACHIEVEMENT_FIELDS, "required": ["title"]},
    },
    {
        "name": "update_achievement",
        "description": "Change fields of one achievement. Only the given fields change; pass null to remove an optional field.",
        "inputSchema": {"type": "object", "properties": {"index": INDEX, **ACHIEVEMENT_FIELDS}, "required": ["index"]},
    },
    {
        "name": "remove_achievement",
        "description": "Delete one achievement. Confirm with the person before calling this.",
        "inputSchema": {"type": "object", "properties": {"index": INDEX}, "required": ["index"]},
    },
    {
        "name": "build_site",
        "description": "Validate the data and build the static site into dist/. Returns the files and how to preview them. "
                       "Publishing is done by the person in the Vitrine panel, never by this server.",
        "inputSchema": {"type": "object", "properties": {
            "site_url": {"type": "string", "description": "Optional final address, used for canonical links and sitemap.xml"}}},
    },
]


class ToolError(Exception):
    """A problem the agent should read and fix (bad input, validation failure)."""


def _tidy(fields: dict, allowed: dict) -> dict:
    unknown = set(fields) - set(allowed)
    if unknown:
        raise ToolError(f"Unknown field(s): {', '.join(sorted(unknown))}. Allowed: {', '.join(allowed)}")
    return fields


def _load() -> dict:
    if not build.USER_FILE.is_file():
        return {"profile": {}, "achievements": []}
    return manage.load(build.USER_FILE)


def _save(data: dict) -> None:
    try:
        manage.save(data)
    except build.ValidationError as exc:
        raise ToolError("Not saved:\n- " + "\n- ".join(exc.errors)) from None


def _apply(target: dict, fields: dict) -> None:
    for key, value in fields.items():
        if value is None or value == "" or value == []:
            target.pop(key, None)
        elif isinstance(value, str):
            target[key] = value.strip()
        elif key == "tags":
            target[key] = [t.strip() for t in value if isinstance(t, str) and t.strip()]
        else:
            target[key] = value
    if target.get("featured") is False:
        target.pop("featured")


def _item(data: dict, index) -> dict:
    items = data["achievements"]
    if not isinstance(index, int) or not 0 <= index < len(items):
        raise ToolError(f"No achievement at index {index!r}. There are {len(items)}; call get_portfolio to see them.")
    return items[index]


def call_tool(name: str, args: dict) -> str:
    if name == "get_portfolio":
        data = _load()
        if not data["profile"]:
            return "No portfolio yet. Call set_profile with at least a name to start one."
        indexed = [{"index": i, **a} for i, a in enumerate(data["achievements"])]
        return json.dumps({"profile": data["profile"], "achievements": indexed}, ensure_ascii=False, indent=2)

    if name == "set_profile":
        data = _load()
        _apply(data["profile"], _tidy(args, PROFILE_FIELDS))
        _save(data)
        return "Profile saved."

    if name == "add_achievement":
        data = _load()
        if not data["profile"].get("name"):
            raise ToolError("Set the profile name first with set_profile.")
        item: dict = {}
        _apply(item, _tidy(args, ACHIEVEMENT_FIELDS))
        data["achievements"].append(item)
        _save(data)
        return f"Added at index {len(data['achievements']) - 1}."

    if name == "update_achievement":
        args = dict(args)
        index = args.pop("index", None)
        data = _load()
        _apply(_item(data, index), _tidy(args, ACHIEVEMENT_FIELDS))
        _save(data)
        return f"Updated index {index}."

    if name == "remove_achievement":
        data = _load()
        title = _item(data, args.get("index"))["title"]
        del data["achievements"][args["index"]]
        _save(data)
        return f"Removed “{title}”. Indexes after it moved down by one."

    if name == "build_site":
        try:
            out = build.build(site_url=args.get("site_url") or None)
        except build.ValidationError as exc:
            raise ToolError("Build failed:\n- " + "\n- ".join(exc.errors)) from None
        files = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
        return (f"Built {len(files)} files into {out}.\n"
                "Preview: python -m http.server 8000 --directory dist, then open http://localhost:8000\n"
                "To publish, the person opens the panel (start.bat or python panel/server.py) and clicks Publish.")

    raise ToolError(f"Unknown tool: {name}")


def handle(message: dict) -> dict | None:
    """Answer one JSON-RPC message; notifications get no reply."""
    method, msg_id = message.get("method"), message.get("id")
    if msg_id is None:
        return None

    def ok(result):
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}

    if method == "initialize":
        requested = (message.get("params") or {}).get("protocolVersion")
        return ok({
            "protocolVersion": requested or PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": SERVER_INFO,
            "instructions": "Edit a Vitrine portfolio: call get_portfolio first, keep only facts the person gave you, "
                            "never add phone numbers, addresses or secrets (everything becomes public), and ask before "
                            "removing anything. Publishing happens only in the Vitrine panel, by the person.",
        })
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": TOOLS})
    if method == "tools/call":
        params = message.get("params") or {}
        try:
            text = call_tool(params.get("name", ""), params.get("arguments") or {})
            return ok({"content": [{"type": "text", "text": text}], "isError": False})
        except ToolError as exc:
            return ok({"content": [{"type": "text", "text": str(exc)}], "isError": True})
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> None:
    stdin = open(sys.stdin.fileno(), encoding="utf-8", closefd=False)
    stdout = open(sys.stdout.fileno(), "w", encoding="utf-8", closefd=False, newline="\n")
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        else:
            reply = handle(message) if isinstance(message, dict) else None
        if reply is not None:
            stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            stdout.flush()


if __name__ == "__main__":
    main()
