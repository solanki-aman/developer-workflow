"""Exercise onboarding in throwaway worktrees without accounts or network calls."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/pied-piper/skills/team-desk/scripts"


class Setup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / "local"
        self.org, self.team, self.app = [self.root / r for r in ("org", "team", "app")]
        for path in (self.org, self.team, self.app):
            path.mkdir()
            self.git(path, "init", "-q")

    def git(self, path, *args):
        subprocess.run(["git", "-C", path, "-c", "user.name=Test",
                        "-c", "user.email=test@example.invalid", *args], check=True)

    def commit(self, path):
        self.git(path, "add", ".")
        self.git(path, "commit", "-qm", "fixture")

    def cli(self, *args, error=None):
        result = subprocess.run([sys.executable, "-I", SCRIPTS/"piper.py", *args],
                                cwd=self.root, text=True, capture_output=True)
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def configure(self):
        org = ["init", "--enterprise", "--name", "Example", "--directory", self.org]
        self.cli(*org)
        self.assertFalse((self.org/"enterprise.json").exists())
        self.cli(*org, "--write")
        self.cli(*org, "--write", error="already exists")
        self.commit(self.org)
        self.cli("init", "--team", "--name", "Editors", "--enterprise-config", self.org,
                 "--directory", self.team, "--write")
        self.commit(self.team)
        (self.app/".piper.json").write_text('{"guidance":["Preserve order"]}')
        self.commit(self.app)
        self.opts = ["--enterprise-config", self.org, "--home", self.home, "--project", self.app]

    def test_preview_join_refresh_and_read(self):
        self.configure()
        join = ["join", self.team, *self.opts]
        digest = self.cli(*join)["approval"]
        self.assertFalse(self.home.exists())
        self.cli(*join, "--approve", digest)
        doctor = ["doctor", "--config", self.team, *self.opts]
        self.assertEqual(self.cli(*doctor)["snapshot"], "current")
        context = ["context", "--home", self.home, "--project", self.app]
        data = self.cli(*context)
        self.assertEqual(data["enterprise"], "Example")
        self.assertTrue(data["required"] and data["challenge"])
        self.assertEqual(data["projects"]["current"]["guidance"], ["Preserve order"])
        path = self.org/"enterprise.json"
        policy = json.loads(path.read_text())
        policy["assistants"] = ["codex"]
        path.write_text(json.dumps(policy))
        self.assertEqual(self.cli(*doctor)["snapshot"], "current")
        self.commit(self.org)
        self.assertEqual(self.cli(*doctor)["snapshot"], "join required")
        self.cli(*join, "--approve", digest, error="Configuration changed")
        self.cli(*join, "--approve", self.cli(*join)["approval"])
        self.cli(*context, "--assistant", "claude", error="outside approved")
        self.assertEqual(self.cli(*context, "--assistant", "codex")["team"], "Editors")

    def test_hook_inspection(self):
        folder = self.app / ".codex"
        folder.mkdir()
        settings = folder / "hooks.json"
        args = ["doctor", "--project", self.app, "--home", self.home]
        settings.write_text("broken")
        self.assertEqual(self.cli(*args)["project_hooks"]["codex"], "unreadable settings")
        settings.write_text('{"hooks":{"SessionStart":[{"command":"devflow.py private"}]}}')
        result = self.cli(*args)
        self.assertEqual(result["project_hooks"]["codex"], "Piper reference found")
        self.assertNotIn("private", json.dumps(result))

    def test_wrong_organization(self):
        self.configure()
        (self.team/"piper.json").write_text('{"team":"Other","enterprise":"Other"}')
        self.commit(self.team)
        self.cli("join", self.team, *self.opts, error="do not match")

    def test_discovery_proposals_and_privacy(self):
        workspace = self.root / "workspace"
        workspace.mkdir()
        for name, deps in (("sdk", {}), ("web", {"sdk":"1"})):
            path = workspace / name
            path.mkdir()
            self.git(path, "init", "-q")
            (path/"package.json").write_text(json.dumps(dict(name=name, dependencies=deps)))
            (path/"AGENTS.md").write_text("private file content")
            self.commit(path)
        rows = [dict(user=dict(type=kind), body=body + " private review text",
                     pull_request_url="https://example.invalid/repos/org/app/pulls/" + str(pr))
                for pr, kind, body in [(1,"User","Reuse"), (2,"User","Reuse"),
                                        (1,"User","latency"), (1,"User","latency"), (3,"Bot","latency")]]
        reviews = self.root/"comments.json"
        reviews.write_text(json.dumps(rows))
        args = ["init", "--team", "--name", "Editors", "--workspace", workspace, "--reviews", reviews]
        report = self.cli(*args)
        self.assertNotIn("private", json.dumps(report))
        self.assertEqual(report["draft"]["guidance"], [])
        self.assertEqual(report["evidence"]["dependencies"], ["web depends on sdk via sdk"])
        self.assertEqual([r["topic"] for r in report["evidence"]["review_suggestions"]], ["reuse"])
        accepted = self.cli(*args, "--include-proposals", "--write")
        self.assertEqual(len(accepted["draft"]["guidance"]), 1)
        self.assertNotIn(str(workspace), (self.root/"piper.json").read_text())
