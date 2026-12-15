import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock

S = Path(__file__).parent.resolve() / "plugins/pied-piper/skills/team-desk/scripts"
desk = runpy.run_path(str(S / "desk.py"))
memory = desk["memory"]
Space = runpy.run_path(str(S / "space.py"))["Space"]


class FeatureMemory(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.j = desk["Journal"](self.home / "desk.sqlite")
        self.j.add(dict(feature="A", kind="feature", text="Protect editing"), "Aman")
        self.shared = (self.j.path, "A")

    def command(self, *args, data=None):
        return subprocess.run(
            [
                sys.executable,
                "-I",
                S / "desk.py",
                "--home",
                self.home,
                "--user",
                "Aman",
                *args,
            ],
            cwd=self.home,
            capture_output=True,
            input=json.dumps(data),
            text=True,
            check=True,
            timeout=12,
        ).stdout

    def add(self, kind, **kw):
        return self.j.add(dict(feature="A", kind=kind, **kw), "Aman")

    def test_two_hosts_and_agent_preserve_newer_edits(self):
        board = dict(title="Draft", cards=[["Decision", "Preserve"]])
        first = Space(board, None, shared=self.shared)
        other = Space(board, None, shared=self.shared)
        name = dict(sid="1", name="Maya")
        original = first.sync(dict(name, message="PRIVATE CHAT"))["cards"][0]

        def edit(space, text):
            return space.sync(
                dict(
                    name,
                    changes=[
                        dict(
                            id=original["id"],
                            before=original,
                            after=dict(original, text=text),
                        )
                    ],
                )
            )

        edit(first, "Keep both")
        self.assertTrue(edit(other, "Stale")["conflict"])
        self.command(
            "--feature", "A", "--pin", data=dict(kind="Question", text="Timeout?")
        )
        self.assertEqual(len(first.sync(name)["cards"]), 2)
        self.assertFalse(memory["save"](*self.shared, "Draft", 1, [], "Stale"))
        board, changes = memory["read_board"](*self.shared, True)
        self.assertEqual(len(changes), 3)
        self.assertNotIn("PRIVATE CHAT", str(changes))
        self.assertEqual(board["cards"][0]["text"], "Keep both")
        self.assertIsNone(memory["read_board"](self.j.path, "B")[0])
        self.assertIn(
            "AI suggestion · Question · Timeout?",
            self.command("--feature", "A", "--view", "board"),
        )
        self.assertIn("Keep both", self.command("--feature", "A", "--ship"))

    def test_checkpoint_and_repo_drift(self):
        args = []
        for name in ["api", "ui"]:
            root = self.home / name
            root.mkdir()

            def git(*opts):
                subprocess.run(
                    [
                        "git",
                        "-C",
                        root,
                        "-c",
                        "user.email=a@example.org",
                        "-c",
                        "user.name=A",
                        *opts,
                    ],
                    check=True,
                    capture_output=True,
                )

            git("init")
            (root / "title").write_text("Base")
            git("add", "title")
            git("commit", "-m", "Base")
            args += ["--repo", name, root, "HEAD"]
        self.command("--feature", "A", "--remember", *args, "--resume")
        (self.home / "ui/title").write_text("Updated")
        self.add("chat", text="PRIVATE")
        self.add("checkpoint", text="Work", nextStep="Test recovery")
        self.add("decision", text="Keep both", reason="Prevent loss")
        result = self.command("--resume")
        self.assertIn("scope · ui", result)
        self.assertIn("Test recovery", result)
        self.assertIn("Keep both", result)
        self.assertNotIn("PRIVATE", result)
        self.assertNotIn("scope · ui", self.command("--resume"))
        self.command("--feature", "A", "--forget-scope")
        self.assertIsNone(memory["lookup"](self.j.path, "A", "Aman", "scope"))
        self.assertIsNone(memory["lookup"](self.j.path, "A", "Leo", "baseline"))

    def test_learning_and_regression_chain(self):
        decision = self.add("decision", text="Use version check", reason="Prevent loss")
        self.add("rejected", text="Silent retry", reason="Would lose an edit")
        incident = self.add(
            "incident", ref=decision["id"], text="Double write", evidence="INC-03"
        )
        self.assertIn(
            "Double write",
            str(
                json.loads(self.command("--feature", "A", "--ship"))["evidence"][
                    "Failed"
                ]
            ),
        )
        self.add("lesson", ref=incident["id"], text="Two-tab test", evidence="run 62")
        with self.assertRaises(ValueError):
            self.add("lesson", ref=incident["id"], text="Duplicate", evidence="run 62")
        self.assertIn(
            "Two-tab test",
            str(
                json.loads(self.command("--feature", "A", "--ship"))["evidence"][
                    "Verified"
                ]
            ),
        )
        with self.assertRaises(ValueError):
            self.add("incident", ref="bad", text="No source", evidence="INC-4")
        for outcome, level in [
            ("fail", "Guided"),
            ("pass", "Start"),
            ("pass", "Stretch"),
        ]:
            self.add("practice", topic="contract", status=outcome)
            self.assertEqual(
                json.loads(self.command("--feature", "A", "--challenge"))["coaching"][
                    "level"
                ],
                level,
            )
        timeline = self.command("--feature", "A", "--timeline")
        self.assertIn("Silent retry", timeline)
        self.assertNotIn("practice", timeline)

    def test_review_lenses_and_privacy(self):
        self.add("chat", text="PRIVATE")
        packet = json.loads(self.command("--feature", "A", "--challenge"))
        generate = Mock(
            side_effect=["architecture", "performance", TimeoutError(), "ux"]
        )
        results = memory["challenge"](packet, "model", generate)
        self.assertEqual(
            [r["role"] for r in results],
            ["Architecture", "Performance", "Reliability", "UX"],
        )
        self.assertIn("error", results[2])
        self.assertNotIn("PRIVATE", str(generate.call_args_list))
        self.assertEqual(generate.call_count, 4)
        self.assertFalse(any(r["kind"] == "decision" for r in self.j.events()))
