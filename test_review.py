"""Review evidence, ratings and session boundaries."""

import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

script = (
    Path(__file__).resolve().parent
    / "plugins/pied-piper/skills/team-desk/scripts/desk.py"
)
desk = runpy.run_path(str(script))
lab = desk["review"]


class ReviewTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = lab["load_config"](desk["ASSETS"] / "sample.json")
        self.j = desk["Journal"](self.root / "journal.sqlite")
        self.add("feature", text="Test feature")

    def add(self, kind, **data):
        return self.j.add(dict(kind=kind, feature="A", **data), "Aman")

    def test_transitive_impact_and_cycles(self):
        paths = lab["impact"](
            {"a"}, [["a", "b"], ["a", "d"], ["b", "c"], ["b", "d"], ["c", "a"]]
        )
        self.assertEqual(paths, [["a", "b"], ["a", "d"], ["b", "c"]])

    def test_performance_equality_missing_and_workload(self):
        perf = self.config["performance"]
        self.assertEqual(
            [v["status"] for v in lab["budgets"](perf)],
            ["fail", "fail", "pass", "pass"],
        )
        perf["head"]["p95_ms"] = 87
        self.assertEqual(lab["budgets"](perf)[0]["status"], "pass")
        perf["head"]["tokens"] = None
        self.assertEqual(lab["budgets"](perf)[3]["status"], "unknown")
        perf["head"]["workload"] = "different"
        self.assertTrue(all(v["status"] == "unknown" for v in lab["budgets"](perf)))

    def test_snapshot_rejects_stale_fixtures(self):
        self.config["snapshot"] = "outdated"
        report = lab["inspect"]([], [], self.config)
        self.assertFalse(report["cases"])
        self.assertTrue(any("stale" in s for s in report["gaps"]))
        self.assertFalse(report["findings"])

    def test_release_uses_only_selected_feature_and_latest_check(self):
        rows = [
            dict(feature="B", kind="question", id="q", text="Another feature"),
            dict(feature="A", kind="note", text="Private draft"),
            dict(feature="A", kind="check", text="Recovery", status="fail"),
            dict(feature="A", kind="check", text="Recovery", status="pass"),
        ]
        result = desk["release_context"]("A", rows, None)
        self.assertEqual(result["evidence"]["Verified"], [])
        self.assertIn("Reported pass · Recovery · needs a current run", result["evidence"]["Untested"])
        self.assertEqual(result["evidence"]["Failed"], [])
        self.assertTrue(result["evidence"]["Untested"])
        self.assertNotIn("Private draft", str(result))
        self.assertEqual(result["questions"], [])
        with self.assertRaises(ValueError):
            desk["release_context"]("A", rows, None, contract={"feature": "B"})

    def test_case_evidence_and_replay(self):
        result = lab["inspect"]([], [], self.config, demo=True)
        for group in ["Verified", "Failed", "Untested"]:
            self.assertTrue(result["evidence"][group])
        failure = next(f for f in result["findings"] if "case_index" in f)
        case = result["cases"][failure["case_index"]]
        self.assertEqual(case["status"], "fail")
        self.assertEqual(case["name"], failure["source"])

    def test_results_are_personal_and_latest_rating_wins(self):
        for rating in ("useful", "dismissed", "incorrect"):
            self.add(
                "rating",
                key="k",
                outcome=rating,
                text="old finding",
                topic="tests",
                reason="reviewed",
            )
        self.add("miss", topic="tests", text="Missed case", evidence="issue 123")
        feedback = lab["feedback"](self.j.events(), "Aman")
        self.assertEqual(feedback["counts"], {"incorrect": 1})
        self.assertFalse(feedback["recurring"])
        self.add(
            "rating",
            key="k",
            outcome="useful",
            text="finding",
            topic="tests",
            reason="confirmed",
        )
        self.assertEqual(
            lab["feedback"](self.j.events(), "Aman")["recurring"],
            [dict(topic="tests", count=2)],
        )
        self.assertFalse(lab["feedback"](self.j.events(), "Other")["rated"])

    def test_human_rule_decision(self):
        p = self.add("proposal", text="Add test", reason="missed twice")
        with self.assertRaises(ValueError):
            self.add("verdict", ref=p["id"], outcome="automatic", reason="invalid")
        self.add("verdict", ref=p["id"], outcome="declined", reason="scope")
        with self.assertRaises(ValueError):
            self.add("verdict", ref=p["id"], outcome="approved", reason="stale")
        self.assertEqual(self.j.events()[-1]["outcome"], "declined")

    def test_checkpoint_excludes_notes_and_closed_questions(self):
        self.add("chat", text="secret")
        q = self.add("question", text="closed", owner="Aman")
        self.add("answer", ref=q["id"], text="done")
        self.add("decision", text="Retry choice", reason="protect edits")
        self.add("question", text="remaining", owner="Aman")
        c = self.add("checkpoint", text="Done", nextStep="test")
        self.assertEqual(c["open"], ["remaining"])
        self.assertEqual(c["progress"], ["Retry choice"])
        self.assertNotIn("secret", json.dumps(c))

    def test_scan_multiple_git_repos(self):
        repos = []
        for alias in ["api", "client"]:
            folder = self.root / alias
            folder.mkdir()

            def git(*args):
                subprocess.run(
                    ["git", "-C", str(folder), *args], check=True, capture_output=True
                )

            git("init")
            f = folder / "save.py"
            f.write_text(
                "def retry_save(): pass\n" if alias == "client" else "# test\n"
            )
            git("add", "save.py")
            git(
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.invalid",
                "commit",
                "-m",
                "Version check (#42)",
            )
            if alias == "api":
                f.write_text("def retry_save(): pass\n")
            repos.append((alias, folder, "HEAD"))
        snapshots = [desk["git_snapshot"](*r) for r in repos]
        result = lab["inspect"](snapshots, repos, self.config)
        self.assertIn("Version check", result["history"][0]["text"])
        self.assertIn("client:save.py", result["similar"][0]["source"])
        self.assertEqual(len(result["routes"]), 3)
        self.assertTrue(result["patterns"])
        self.assertTrue(any("downstream" in s for s in result["gaps"]))

    def test_snapshot_refresh_and_focused_test(self):
        result = lab["inspect"](
            [dict(repo="api", files=["x.js"], diff="+test.only('x')")], [], {}
        )
        self.assertEqual(result["findings"][0]["topic"], "tests")
        self.assertTrue(result["gaps"])

    def test_invalid_profile_is_incomplete(self):
        f = self.root / "invalid.json"
        f.write_text('{"cases":[1]}')
        w = desk["Workspace"](self.j, "Aman", "A", [], desk["ChannelClient"](None), profile=f)
        self.assertIn("error", w.state(immediate=True)["report"])
        self.assertEqual(
            subprocess.run(
                [sys.executable, str(script), "--review-config", str(f), "--scan"],
                capture_output=True,
            ).returncode,
            2,
        )

    def test_demo_cli_read_only(self):
        home = self.root / "missing"
        r = subprocess.run(
            [sys.executable, str(script), "--scan", "--demo", "--home", str(home)],
            capture_output=True,
        )
        self.assertEqual(r.returncode, 1)
        self.assertEqual(len(json.loads(r.stdout)["findings"]), 3)
        self.assertFalse(home.exists())


if __name__ == "__main__":
    unittest.main()
