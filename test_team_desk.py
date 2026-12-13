import json
import runpy
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import MagicMock
from urllib.request import urlopen, Request
from urllib.error import HTTPError

script = (
    Path(__file__).resolve().parent
    / "plugins/pied-piper/skills/team-desk/scripts/desk.py"
)
desk = runpy.run_path(str(script))


class TeamDesk(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name)
        self.j = desk["Journal"](self.home / "desk.sqlite")
        self.f = self.add("feature", "Guard edits")
        self.gateway = desk["ChannelClient"](None)
        self.w = desk["Workspace"](self.j, "Dev", "A", [], self.gateway)

    def add(self, kind, text="", actor="Dev", **kw):
        return self.j.add({"feature": "A", "kind": kind, "text": text, **kw}, actor)[
            "id"
        ]

    def test_first_answer_wins_and_survives_restart(self):
        q = self.add("question", "Retry?", owner="Dev")

        def answer(n):
            try:
                return self.add("answer", str(n), ref=q)
            except ValueError:
                return None

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(len(list(filter(bool, pool.map(answer, [1, 2])))), 1)
        self.assertEqual(len(desk["Journal"](self.j.path).events()), 3)
        self.assertFalse(self.w.state()["inbox"])

    def test_brief_priority_and_resolution(self):
        self.add("check", "Save", status="fail")
        self.add("review", "Check UI", owner="Maya")
        self.assertEqual(len(self.w.state()["mine"]), 1)
        self.add("check", "Save", status="pass")
        self.assertEqual(self.w.state()["mine"], [])
        self.assertIn("Follow up", self.w.state()["next"][0])

    def test_overlap_release(self):
        for who in ("Maya", "Dev"):
            self.add("claim", "contract:Save", who)
        self.assertEqual(self.w.state()["collisions"][0]["actor"], "Maya")
        self.add("release", "contract:Save", "Maya")
        self.assertFalse(self.w.state()["collisions"])

    def test_fork_and_nearest_rank(self):
        fork = self.add("fork", "A", ref=self.f)
        kwargs = dict(
            ref=fork,
            workload="two tabs",
            samples=list(range(1, 21)),
            tests="passed",
            complexity="small",
            reuse="existing banner",
        )
        trial = self.add("trial", "Guard", **kwargs)
        self.assertEqual(self.j.events()[-1]["p95"], 19)
        self.add("choose", ref=trial, reason="Avoid lost edits")
        self.assertEqual(self.j.events()[-1]["text"], "Guard")
        with self.assertRaises(ValueError):
            self.add("trial", "invalid", **{**kwargs, "samples": [-1] * 20})
        with self.assertRaises(ValueError):
            self.add("choose", ref=fork, reason="Invalid")

    def test_replay_and_search_exclude_chat_and_notes(self):
        fork = self.add("fork", "A", ref=self.f)
        self.add("note", "private sentinel", ref=fork)
        self.add("chat", "private sentinel")
        self.add("decision", "Guard", reason="Reject stale updates")
        for args in [["--replay"], ["--search", "stale"]]:
            out = subprocess.check_output(
                [
                    sys.executable,
                    str(script),
                    "--home",
                    str(self.home),
                    "--feature",
                    "A",
                    *args,
                ]
            )
            self.assertIn(b"Guard", out)
            self.assertNotIn(b"sentinel", out)

    def test_context_guard(self):
        for cost, used in [("nan", 1), ("-1", 10), (1, 1001)]:
            with self.assertRaises(ValueError):
                self.add("usage", tokens=4, cost=cost, used=used, window=1000)

    def test_git_diff_and_missing_repo(self):
        def git(*args):
            subprocess.run(
                ["git", "-C", str(self.home), *args], check=True, capture_output=True
            )

        git("init")
        path = self.home / "save.py"
        path.write_text("old\n")
        git("add", path.name)
        git(
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-m",
            "sample",
        )
        path.write_text("changed\n")
        self.add("claim", "api:save.py", "Maya")
        self.w.locations = [("api", self.home, "HEAD"), ("ui", self.home, "missing")]
        state = self.w.state()
        self.assertIn("+changed", state["repos"][0]["diff"])
        self.assertIn("error", state["repos"][1])
        self.assertEqual(state["collisions"][0]["text"], "api:save.py")

    def test_channel_human_only(self):
        ws = MagicMock()
        self.gateway.socket = MagicMock()
        self.gateway.socket.return_value.__enter__.return_value = ws
        ws.recv.return_value = '{"id":1,"ok":true}'
        with self.assertRaises(ValueError):
            self.gateway.say("@assistant run")
        self.gateway.socket.assert_not_called()
        self.gateway.say("Discuss the guard")
        msg = json.loads(ws.send.call_args.args[0])
        self.assertEqual(msg["request"]["op"], "say")
        self.assertEqual(msg["request"]["text"], "Discuss the guard")
        self.assertNotIn("Guard edits", json.dumps(msg))

    def test_replayed_claim_edit_and_disconnect(self):
        self.add("claim", "api:x")

        def emit(kind, **kw):
            self.gateway.receive(
                {"id": 1, "event": {"kind": kind, "entry": 1, "author": "Maya", **kw}}
            )

        emit("message", invoked=True, text="agent secret")
        emit("message", text="/claim api:x")
        emit("live")
        self.assertEqual(len(self.w.state()["collisions"]), 1)
        self.assertNotIn("agent secret", json.dumps(self.w.state()))
        emit("edited", text="/release api:x")
        self.assertFalse(self.w.state()["collisions"])
        emit("deleted")
        self.assertEqual(self.gateway.snapshot()["messages"], [])
        emit("caption", text="Checking API")
        self.gateway.reset()
        self.assertNotIn("caption", self.gateway.snapshot())

    def test_local_api_boundary(self):
        http, url = desk["server"](self.w)
        self.addCleanup(http.server_close)
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(http.shutdown)
        base, key = url.split("#")
        auth = {"Authorization": "Bearer " + key}
        for headers in [{}, {**auth, "Origin": "https://example.invalid"}]:
            with self.assertRaises(HTTPError) as err:
                urlopen(Request(base + "state", headers=headers))
            self.assertEqual(err.exception.code, 403)
        with urlopen(Request(base + "state", headers=auth)) as resp:
            self.assertEqual(json.load(resp)["feature"], "A")
        with self.assertRaises(HTTPError):
            urlopen(Request(base + "say", data=b"{}", headers=auth))


if __name__ == "__main__":
    unittest.main()
