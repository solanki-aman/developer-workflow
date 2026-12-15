"""Exercise the same entry point as the packaged chat workflows."""

from pathlib import Path
import json
import os
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock

SCRIPT = (
    Path(__file__).resolve().parent
    / "plugins/pied-piper/skills/team-desk/scripts/desk.py"
)
desk = runpy.run_path(str(SCRIPT))
inline = runpy.run_path(str(SCRIPT.with_name("inline.py")))


class InlineTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.home = self.work / "journal"

    def invoke(self, *args, message="", success=True):
        proc = subprocess.run(
            [
                sys.executable,
                "-I",
                str(SCRIPT),
                "--home",
                str(self.home),
                *map(str, args),
            ],
            cwd=self.work,
            env=dict(os.environ, PIED_PIPER_GATEWAY_HOME=str(self.work)),
            input=message,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(proc.returncode == 0, success, proc.stderr)
        return proc.stdout if success else proc.stderr

    def test_default_is_local_and_does_not_initialize_a_journal(self):
        self.assertEqual(json.loads(self.invoke("--json"))["connection"], "Local")
        room = self.invoke("--view", "room")
        self.assertIn("No channel selected", room)
        self.assertFalse(self.home.exists())

    def test_demo_overlaps_without_private_history(self):
        pulse = self.invoke("--demo")
        self.assertIn("Sample · JIRA-203", pulse)
        self.assertIn("Overlap · Maya", pulse)
        self.assertNotIn("Refresh changed dashboards", pulse)
        self.assertNotIn("Can you check", pulse)
        self.assertIn("Can you check", self.invoke("--demo", "--view", "room"))
        self.assertIn("In progress", self.invoke("--demo", "--view", "board"))
        self.assertIn("134", self.invoke("--demo", "--view", "review"))
        self.assertFalse(self.home.exists())
        self.invoke("--demo", "--channel", "demo", success=False)

    def test_local_feature_and_release(self):
        self.home.mkdir()
        journal = desk["Journal"](self.home / "desk.sqlite")
        desk["seed"](journal)
        journal.add(dict(feature="JIRA-205", kind="release", text="api:save.py"), "Maya")
        journal.add(
            dict(feature="JIRA-203", kind="chat", text="private chat token"), "Maya"
        )
        pulse = self.invoke("--feature", "JIRA-203", "--user", "Aman")
        self.assertNotIn("Overlap", pulse)
        self.assertNotIn("private chat token", pulse)
        self.assertIn("Two-tab regression", pulse)

    def test_review_reads_two_checkouts_and_reports_missing_scope(self):
        args = ["--view", "review"]
        for repo in ["api", "ui"]:
            path = self.work / repo
            path.mkdir()

            def git(*cmd):
                subprocess.run(
                    ["git", "-C", str(path), *cmd], check=True, capture_output=True
                )

            git("init", "-q")
            f = path / (repo + ".py")
            f.write_text("pass\n")
            git("add", f.name)
            git(
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.com",
                "commit",
                "-qm",
                "base",
            )
            f.write_text("print('private diff')\n")
            args += ["--repo", repo, path, "HEAD"]
        output = self.invoke(*args, "--repo", "agent", self.work / "absent", "HEAD")
        self.assertIn("Changed · api.py", output)
        self.assertIn("Changed · ui.py", output)
        self.assertIn("agent · checkout unavailable", output)
        self.assertNotIn("private diff", output)

    def test_offline_and_message_guards(self):
        room = json.loads(self.invoke("--view", "room", "--json", "--channel", "test"))
        self.assertEqual(room["connection"], "Offline")
        self.invoke(
            "--say",
            "--channel",
            "test",
            "--confirm-channel",
            "wrong",
            message="hello",
            success=False,
        )
        self.invoke(
            "--say",
            "--channel",
            "test",
            "--confirm-channel",
            "test",
            message="@assistant start",
            success=False,
        )
        self.invoke("--dashboard", "--say", success=False)

    def test_channel_snapshot_requires_replay_barrier(self):
        def event(kind, **fields):
            return json.dumps(dict(id=1, event=dict(kind=kind, **fields)))

        with self.subTest("partial replay"):
            gateway = desk["ChannelClient"]("fixture")
            gateway.socket = MagicMock()
            recv = gateway.socket.return_value.__enter__.return_value.recv
            message = event("message", author="Teammate", entry=19, text="discard")
            recv.side_effect = [message, TimeoutError()]
            state = inline["read_channel"](gateway)
            self.assertEqual(state["status"], "Offline")
            self.assertEqual(state["messages"], [])
        with self.subTest("edits and deletes"):
            recv.side_effect = [
                message,
                event("deleted", entry=19),
                event("message", entry=20, invoked=True),
                event("message", entry=21, author="Me", text="draft"),
                event("edited", entry=21, text="final"),
                event("live"),
            ]
            state = inline["read_channel"](gateway)
            self.assertEqual(state["messages"], [dict(actor="Me", text="final", id=21)])
