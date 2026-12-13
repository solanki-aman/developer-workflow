import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import devflow

COACH = Path(devflow.__file__).resolve().parents[1] / "plugins/pied-piper/skills/team-desk/scripts/coach.py"


class TestCoach(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name) / "api"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "me@example.test")
        self.git("config", "user.name", "Dev")

    def git(self, *args):
        return subprocess.check_output(["git", "-C", self.repo, *args], text=True).strip()

    def change(self, line, path="save.py"):
        with (self.repo / path).open("a") as f:
            f.write(line + "\n")

    def commit(self, email="me@example.test"):
        self.git("add", ".")
        self.git("commit", "-qm", "private subject", "--author", f"Dev <{email}>")

    def scan(self, *args):
        data = subprocess.check_output([sys.executable, "-I", COACH, "--repo", self.repo, *args], text=True)
        for private in ("@example", "private subject", "secret_body"):
            self.assertNotIn(private, data)
        return json.loads(data)

    def test_challenge_only_when_relevant(self):
        self.change("retry(secret_body)")
        self.commit()
        self.change("max_retries = 2")
        self.commit()
        self.assertIsNone(self.scan()["challenge"])
        self.change("x = 1  # type: ignore")
        self.assertEqual(self.scan()["challenge"]["topic"], "suppression")
        self.change("backoff(3)")
        status = self.git("status", "--porcelain")
        result = self.scan()
        self.assertEqual(result["challenge"]["matching_commits"], 2)
        self.assertIn("times out", result["challenge"]["question"])
        self.assertEqual(self.git("status", "--porcelain"), status)

    def test_exact_author_and_duplicate_checkout(self):
        self.change("retry()")
        self.commit("otherme@example.test")
        self.change("retry()")
        self.commit("Me@example.test")
        result = self.scan("--topic", "retry", "--repo", self.repo)
        self.assertEqual(len(result["repos"]), 1)
        self.assertEqual(result["challenge"]["matching_commits"], 1)
        self.assertIn("safe to retry", result["challenge"]["question"])
        self.assertEqual(self.scan("--email", "none@example.test")["repos"][0]["inspected"], 0)
        self.assertEqual(self.scan("--email", "ME@example.test", "--email", "otherme@example.test")["repos"][0]["inspected"], 2)

    def test_test_pairing_and_filtered_files(self):
        self.change("except Exception:")
        self.change("it.only('case')", "save.test.js")
        self.change("retry()", "save.min.js")
        self.change("retry()", "readme.md")
        self.change("# retry()")
        self.change('message = "retry() or # type: ignore"')
        self.change('sample = "it.only()"', "another.test.js")
        self.commit()
        row = self.scan()["repos"][0]
        self.assertEqual(set(row["evidence"]), {"errors", "tests"})
        self.assertEqual(row["with_test_changes"], 1)
        self.assertTrue(self.scan("--base", "invalid")["repos"][0]["gaps"])

    def test_exclude_feature_commits(self):
        self.change("initial = True")
        self.commit()
        base = self.git("rev-parse", "HEAD")
        for _ in range(2):
            self.change("retry()")
            self.commit()
        result = self.scan("--base", base)
        self.assertEqual(result["challenge"]["matching_commits"], 0)
        self.assertEqual(result["challenge"]["topic"], "retry")

    def test_ask_for_existing_coverage_without_assuming_missing_tests(self):
        for i in range(4):
            self.change(f"x = {i}")
            self.commit()
        self.change("x = 4")
        self.assertEqual(self.scan()["challenge"]["topic"], "coverage")
        self.change("assert x == 4", "test_save.py")
        self.git("add", "test_save.py")
        self.assertIsNone(self.scan()["challenge"])

    def test_shallow_root_never_counted_as_a_contribution(self):
        self.change("retry()")
        self.commit()
        clone = self.repo.parent / "shallow"
        self.git("clone", "-q", "--depth=1", self.repo.as_uri(), str(clone))
        self.repo = clone
        row = self.scan("--email", "me@example.test")["repos"][0]
        self.assertTrue(row["gaps"])
        self.assertEqual(row["inspected"], 0)

    def test_session_hook_private_and_optional(self):
        for _ in range(2):
            self.change("retry(secret_body)")
            self.commit()
        cfg = dict(id="X", goal="save", repos={"api": "."}, acceptance=["saved"])
        def start(host):
            return devflow.hook(cfg, {"api": self.repo}, host, "start", {"cwd": str(self.repo)})
        plain = start("claude")
        self.assertNotIn("retry", str(plain))
        cfg["git_coaching"] = True
        for host in ("claude", "codex", "cursor"):
            output = str(start(host))
            self.assertIn("retry", output)
            self.assertNotIn("secret_body", output)
            self.assertNotIn(self.git("rev-parse", "HEAD")[:12], output)
        with patch("devflow.subprocess.run", side_effect=subprocess.TimeoutExpired("coach", 2)):
            self.assertEqual(start("claude"), plain)
