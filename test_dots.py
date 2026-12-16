"""Real CLI tests with two synthetic local repositories and no remote services."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = (
    Path(__file__).resolve().parent
    / "plugins/pied-piper/skills/team-desk/scripts/desk.py"
)


class PersonalWorkflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / "private"
        self.api = self.root / "api"
        self.client = self.root / "client"
        for project in (self.api, self.client):
            project.mkdir()
            for command in (
                ["init", "-q", "-b", "main"],
                ["add", "."],
                ["commit", "-qm", "initial"],
            ):
                (project / "save.py").write_text("def save(): return 412\n")
                subprocess.run(
                    [
                        "git",
                        "-c",
                        "user.name=Example",
                        "-c",
                        "user.email=a@example.invalid",
                        *command,
                    ],
                    cwd=project,
                    check=True,
                )
        self.rule = dict(
            name="Save",
            trigger="change",
            path="api:*.py",
            goal="Inspect the first unchanged caller",
        )

    def cmd(self, *args, data=None, user="Aman", feature="T-3", cwd=None, code=0):
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                SCRIPT,
                "--home",
                self.home,
                "--user",
                user,
                *(["--feature", feature] if feature else []),
                *args,
            ],
            cwd=cwd or self.api,
            input=json.dumps(data) if isinstance(data, dict) else data,
            text=True,
            capture_output=True,
            timeout=15,
        )
        self.assertEqual(
            result.returncode, code, result.stderr + " " + result.stdout[:250]
        )
        return json.loads(result.stdout) if result.stdout.strip() else None

    def test_preview_and_save_discovery(self):
        if os.name != "nt":
            (self.root / "alias").symlink_to(self.client, target_is_directory=True)
        found = self.cmd("--discover", self.root)
        self.assertEqual([r["alias"] for r in found["repositories"]], ["api", "client"])
        self.assertFalse(self.home.exists())
        (self.api / "save.py").write_text("changed")
        self.assertEqual(self.cmd("--scan", code=2)["files"], ["api:save.py"])
        self.cmd("--discover", self.root, "--remember")
        self.cmd("--resume", "--json", cwd=self.root)
        self.cmd(
            "--record",
            data=dict(kind="checkpoint", text="Hold draft", nextStep="Ask Maya"),
        )
        self.cmd(
            "--record",
            data=dict(kind="decision", text="Keep edits", reason="Prevent loss"),
        )
        self.cmd("--record", data=dict(kind="chat", text="PRIVATE NOTE"))
        (self.client / "save.py").write_text("changed")
        packet = self.cmd("--next", "--json", cwd=self.root, feature=None)
        self.assertEqual(packet["changed"], ["client"])
        self.assertEqual(packet["next"], "Ask Maya")
        self.assertIn("Keep edits", str(packet["decisions"]))
        self.assertNotIn("PRIVATE NOTE", str(packet))
        self.assertNotIn(
            "Ask Maya",
            str(self.cmd("--next", "--json", user="Maya", cwd=self.root, feature=None)),
        )

    def test_stale_and_retested(self):
        self.cmd("--discover", self.root, "--remember")
        self.cmd("--verify", "Retry", "--", sys.executable, "-c", "pass")
        self.assertIn("Retry", str(self.cmd("--ship")["evidence"]["Verified"]))
        (self.client / "save.py").write_text("stale")
        report = self.cmd("--ship")
        self.assertFalse(report["evidence"]["Verified"])
        self.assertEqual(report["stale"], ["Retry"])
        self.assertIn("Re-run", self.cmd("--next", "--json")["next"])
        self.assertEqual(
            self.cmd(
                "--dot", "preview", data=dict(self.rule, trigger="stale", path="")
            )["matches"],
            ["Retry"],
        )
        self.cmd(
            "--verify",
            "Retry",
            "--",
            sys.executable,
            "-c",
            "raise SystemExit(4)",
            code=1,
        )
        self.assertTrue(self.cmd("--ship")["evidence"]["Failed"])
        self.cmd("--verify", "Retry", "--", sys.executable, "-c", "pass")
        self.assertFalse(self.cmd("--ship")["stale"])
        self.assertTrue(self.cmd("--ship")["evidence"]["Verified"])

    def test_changes_during_run_and_manual_reports(self):
        result = self.cmd(
            "--verify",
            "Retry",
            "--",
            sys.executable,
            "-c",
            "open('save.py','w').write('changed')",
            code=2,
        )
        self.assertTrue(result["changedDuringRun"])
        self.cmd(
            "--record",
            data=dict(
                kind="check",
                text="manual",
                status="pass",
                receipt={"exit": 0, "snapshot": self.cmd("--ship")["snapshot"]},
            ),
        )
        report = self.cmd("--ship")
        self.assertFalse(report["evidence"]["Verified"])
        self.assertIn("Reported pass", str(report["evidence"]["Untested"]))

    def test_custom_dot_lifecycle(self):
        preview = self.cmd("--dot", "preview", data=self.rule)
        self.assertEqual(preview["status"], "Watching")
        self.assertFalse(self.cmd("--dot", "list"))
        self.cmd("--dot", "create", data=self.rule)
        self.cmd("--dot", "create", data=self.rule, code=2)
        self.assertFalse(self.cmd("--dot", "list", user="Dev"))
        self.assertFalse(self.cmd("--dot", "list", feature="T-4"))
        (self.api / "save.py").write_text("version 2")
        fire = self.cmd("--dot", "run", "Save")
        self.assertEqual(fire["matches"], ["api:save.py"])
        self.assertEqual(self.cmd("--next", "--json")["view"], "Dots")
        self.assertNotIn(self.rule["goal"], str(self.cmd("--ship")))
        seen = self.cmd("--dot", "acknowledge", "Save", data=fire["revision"])
        self.assertEqual(seen["status"], "Seen")
        (self.api / "save.py").write_text("version 3")
        self.cmd("--dot", "acknowledge", "Save", data=fire["revision"], code=2)
        self.assertEqual(self.cmd("--dot", "list")[0]["status"], "Ready")
        self.assertEqual(self.cmd("--dot", "pause", "Save")["status"], "Paused")
        self.cmd("--dot", "edit", "Save", data=dict(self.rule, path="client:*"))
        self.assertEqual(self.cmd("--dot", "resume", "Save")["status"], "Watching")
        self.cmd("--dot", "remove", "Save")
        self.assertFalse(self.cmd("--dot", "list"))

    def test_unsafe_fields_rejected(self):
        self.cmd("--dot", "create", data=dict(self.rule, command="echo wrong"), code=2)
        self.cmd("--dot", "create", data=dict(self.rule, trigger="shell"), code=2)
        self.cmd("--dot", "create", data=dict(self.rule, name=""), code=2)
        self.assertFalse(self.cmd("--dot", "list"))
