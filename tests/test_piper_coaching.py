import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "plugins/pied-piper/skills"
GUIDE = SKILLS / "coach/scripts/guide.py"
DESK = SKILLS / "team-desk/scripts/desk.py"
coach = runpy.run_path(str(GUIDE))
flow = runpy.run_path(str(ROOT / "checks/devflow.py"))


class Coaching(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def test_one_hint_and_reset(self):
        route = coach["route"]
        self.assertEqual(route("build", ["api/readme.md"])["guidance"], "")
        self.assertEqual(route("build", ["api/save.py"], routine=True)["level"], "observe")
        self.assertEqual(route("build", ["migrations/01.sql", "ui/card.tsx"])["topic"], "migration")
        self.assertEqual(route("build", ["agent.py"])["level"], "suggest")
        self.assertEqual(route("build", ["package.json"])["topic"], "dependency")
        self.assertEqual(route("build", ["permissions.py"])["level"], "challenge")
        self.assertEqual(route("build", routine=True, consequential=True)["level"], "confirm")
        for stage, target in coach["STAGES"].items():
            result = route(stage)
            self.assertEqual(result["skills"], [] if stage == "build" else [target])
            self.assertTrue((SKILLS / target / "SKILL.md").exists())

    def test_memory_between_processes(self):
        def read():
            return json.loads(subprocess.check_output(
                [sys.executable, "-I", GUIDE, "context", "A", "--home", self.home]))

        def add(kind, text, feature="A", **fields):
            return json.loads(subprocess.check_output(
                [sys.executable, "-I", DESK, "--home", self.home, "--feature", feature, "--record"],
                input=json.dumps(dict(kind=kind, text=text, **fields)).encode()))

        self.assertIsNone(read())
        self.assertFalse((self.home / "desk.sqlite").exists())
        add("feature", "Keep both titles")
        add("feature", "Unrelated", "B")
        add("decision", "Compare", reason="Protect the original draft")
        add("chat", "Private")
        ref = add("question", "Retry?", owner="Author")["id"]
        self.assertEqual(read()["open"][0]["id"], ref)
        add("answer", "No retry", ref=ref)
        add("checkpoint", "Draft kept", nextStep="Check older clients")
        state = read()
        self.assertEqual(state["open"], [])
        self.assertEqual(state["decisions"][0]["choice"], "Compare")
        self.assertEqual(state["next"], "Check older clients")
        self.assertNotIn("Private", str(state))
        self.assertNotIn("Unrelated", str(state))

    def test_batch(self):
        issue = dict(kind="confirmed", impact="high", claim="Retry", check="Two tabs",
                     question="Why retry?")
        proof = dict(command="python3 -m unittest test_save", output="200", expected="412")
        lower = dict(issue, impact="low", claim="Extra call", evidence="Trace", **proof)
        real = dict(issue, claim="Dropped draft", evidence="save.py:12 at abc123", **proof)
        result = coach["batch"]([lower, dict(issue, impact="low"), issue, real])
        self.assertEqual(len(result["findings"]["concerns"]), 1)
        self.assertEqual(result["findings"]["concerns"][0]["impact"], "high")
        self.assertEqual(result["findings"]["confirmed"][0]["claim"], "Dropped draft")
        self.assertEqual(result["ask_once"], "Why retry?")
        self.assertNotIn("question", str(result["findings"]))
        self.assertIsNone(coach["batch"]([lower])["ask_once"])
        self.assertIsNone(coach["batch"]([])["ask_once"])
        with self.assertRaises(ValueError):
            coach["batch"]([{"kind": "pass"}])

    def test_confirmed_needs_a_run(self):
        proven = dict(kind="confirmed", impact="high", claim="Stale save accepted", check="Send v7 to v8",
                      evidence="save.py:12 at abc123", command="python3 probe.py", output="200", expected="412")
        self.assertEqual(len(coach["batch"]([proven])["findings"]["confirmed"]), 1)
        for key in ("evidence", "command", "output", "expected"):
            with self.subTest(missing=key):
                found = coach["batch"]([{**proven, key: " "}])["findings"]
                self.assertEqual(found["confirmed"], [])
                self.assertIn(key, found["concerns"][0]["unproven"])
        found = coach["batch"]([{**proven, "output": "412"}])["findings"]
        self.assertEqual(found["confirmed"], [])
        self.assertIn("differs", found["concerns"][0]["unproven"])

    def test_adapters(self):
        app = self.home / "app"
        app.mkdir()
        path = self.home / "profile.json"
        path.write_text(json.dumps(dict(id="A", goal="Keep drafts", repos={"app":"app"},
                                        acceptance=["Keep text"], coaching=True)))
        cfg, roots = flow["profile"](path)
        for host in ("claude", "cursor", "codex"):
            def edit(file):
                return flow["hook"](cfg, roots, host, "edited", dict(
                    cwd=str(app), tool_name="Write", tool_input={"file_path":file}))
            self.assertEqual(edit("../api/save.py"), {})
            self.assertEqual(edit("README.md"), {})
            self.assertIn("unchanged consumer", str(edit("api/save.py")))
            patch = dict(cwd=str(app), tool_name="apply_patch",
                         tool_input={"input":"*** Update File: ui/card.tsx"})
            self.assertIn("keyboard", str(flow["hook"](cfg, roots, host, "edited", patch)))
        for cmd in ("review", "verify"):
            result = subprocess.run([sys.executable, "-I", ROOT / "checks/devflow.py",
                                     "--profile", path, cmd], capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"No contracts configured", result.stderr)


if __name__ == "__main__":
    unittest.main()
