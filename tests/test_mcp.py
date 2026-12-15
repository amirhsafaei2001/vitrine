import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "mcp"))
import build  # noqa: E402
import server as mcp  # noqa: E402


def call(tool, **args):
    reply = mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": args}})
    result = reply["result"]
    return result["isError"], result["content"][0]["text"]


class McpToolTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = build.USER_FILE
        build.USER_FILE = Path(self.tmp.name) / "my-data" / "achievements.json"

    def tearDown(self):
        build.USER_FILE = self.saved
        self.tmp.cleanup()

    def data(self):
        return json.loads(build.USER_FILE.read_text(encoding="utf-8"))

    def test_full_editing_flow(self):
        self.assertIn("No portfolio yet", call("get_portfolio")[1])
        self.assertTrue(call("add_achievement", title="x")[0])  # needs a name first
        self.assertFalse(call("set_profile", name="Sara", lang="en")[0])
        err, text = call("add_achievement", title="Launch", date="2025-06", tags=[" Go ", ""], level="Senior", featured=True)
        self.assertFalse(err, text)
        self.assertEqual(self.data()["achievements"][0], {"title": "Launch", "date": "2025-06", "tags": ["Go"], "level": "Senior", "featured": True})
        self.assertFalse(call("update_achievement", index=0, date=None, featured=False, description="Shipped v1")[0])
        self.assertEqual(self.data()["achievements"][0], {"title": "Launch", "tags": ["Go"], "level": "Senior", "description": "Shipped v1"})
        self.assertIn('"index": 0', call("get_portfolio")[1])
        self.assertFalse(call("remove_achievement", index=0)[0])
        self.assertEqual(self.data()["achievements"], [])

    def test_invalid_input_is_reported_and_not_saved(self):
        call("set_profile", name="Sara")
        err, text = call("add_achievement", title="x", level="Guru")
        self.assertTrue(err)
        self.assertIn("level", text)
        self.assertTrue(call("add_achievement", title="x", links=[{"title": "a", "url": "javascript:alert(1)"}])[0])
        self.assertTrue(call("add_achievement", title="x", colour="red")[0])
        self.assertTrue(call("update_achievement", index=5, title="y")[0])
        self.assertEqual(self.data()["achievements"], [])

    def test_no_publish_tool(self):
        reply = mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        names = {t["name"] for t in reply["result"]["tools"]}
        self.assertFalse(any("publish" in n or "push" in n for n in names))


class McpProtocolTests(unittest.TestCase):
    def test_stdio_round_trip(self):
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "nope"},
        ]
        proc = subprocess.run(
            [sys.executable, str(ROOT / "mcp" / "server.py")],
            input="\n".join(json.dumps(m) for m in messages) + "\nnot json\n",
            capture_output=True, text=True, encoding="utf-8", timeout=30,
        )
        replies = [json.loads(line) for line in proc.stdout.splitlines()]
        self.assertEqual([r.get("id") for r in replies], [1, 2, 3, None])
        self.assertEqual(replies[0]["result"]["serverInfo"]["name"], "vitrine")
        self.assertEqual(len(replies[1]["result"]["tools"]), len(mcp.TOOLS))
        self.assertEqual(replies[2]["error"]["code"], -32601)
        self.assertEqual(replies[3]["error"]["code"], -32700)


if __name__ == "__main__":
    unittest.main()
