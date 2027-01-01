from datetime import date
import json
from pathlib import Path
import runpy, subprocess, sys, tempfile, unittest

ROOT = Path(__file__).resolve().parent
D = ROOT / "plugins/pied-piper/skills/team-desk"
S = D / "scripts"
A = D / "assets"
desk = runpy.run_path(str(S / "desk.py"))
review = desk["review"]
rules = review["quality"]
replay = runpy.run_path(str(S / "replay.py"))


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.profile = json.loads((A / "rollout.json").read_text())
        self.flag = self.profile["rollout"]
        self.flag["reviewBy"] = "2099-01-01"

    def call(self, name, *args, stdin="", code=0):
        r = subprocess.run(
            [sys.executable, "-I", S / (name + ".py"), *args],
            cwd=self.home,
            input=stdin,
            text=True,
            capture_output=True,
            timeout=10,
        )
        self.assertEqual(r.returncode, code, r.stderr + r.stdout)
        return r.stdout

    def repo(self, name, file, body):
        path = self.home / name
        path.mkdir()
        for cmd in (
            ["init", "-q"],
            ["add", "."],
            [
                "-c",
                "user.name=Tester",
                "-c",
                "user.email=t@example.com",
                "commit",
                "-qm",
                "base",
            ],
        ):
            (path / file).write_text(body)
            subprocess.run(["git", "-C", path, *cmd], check=True, capture_output=True)
        return path

    def test_reuse_and_distinct_rollout(self):
        result = rules["rollout"](self.flag)
        self.assertEqual(result["action"], "reuse")
        self.assertFalse(result["issues"])
        self.flag["existing"][0]["sameAudience"] = False
        self.assertTrue(rules["rollout"](self.flag)["issues"])
        self.flag["key"] = "recover_editor_drafts"
        self.assertTrue(rules["rollout"](self.flag)["issues"])
        self.flag["interaction"] = (
            "Cohorts are disjoint. Check both assignments before removing the old control."
        )
        self.assertEqual(rules["rollout"](self.flag)["action"], "create")
        self.assertFalse(rules["rollout"](self.flag)["issues"])

    def test_flag_expires_on_its_review_date(self):
        self.flag["reviewBy"] = "2030-06-02"
        self.assertFalse(rules["rollout"](self.flag, date(2030, 6, 1))["issues"])
        for today in (date(2030, 6, 2), date(2030, 6, 3)):
            self.assertIn("Review date reached", str(rules["rollout"](self.flag, today)["issues"]))

    def test_policy_and_retirement(self):
        self.flag.update(change="internal", key=None)
        self.assertTrue(rules["rollout"](self.flag)["issues"])
        self.flag["mode"] = "risk"
        self.assertEqual(rules["rollout"](self.flag)["action"], "omit")
        self.flag.update(
            change="experiment", key="new_feature", reviewBy="2025-01-01", owner=""
        )
        self.assertGreaterEqual(len(rules["rollout"](self.flag)["issues"]), 3)

    def test_gate_tracks_line_and_scope(self):
        api = self.repo("api", "save.py", "pass\n")
        (api / "save.py").write_text(
            "pass\ndef helper():\n    pass # next agent: finish\n"
        )
        cfg = self.home / "profile.json"
        cfg.write_text(json.dumps(self.profile))
        params = ["--repo", "api", api, "HEAD", "--review-config", cfg]
        result = json.loads(self.call("gate", *params, code=1))
        self.assertEqual(
            [r[2] for r in result["findings"]], ["api:save.py:2", "api:save.py:3"]
        )
        (api / "save.py").write_text(
            'pass\ndef save_draft():\n    return "# next agent: test"\n'
        )
        self.call("gate", *params)
        params[3] = "unknown"
        self.call("gate", *params, code=2)

    def test_consumer_outside_map(self):
        api = self.repo("api", "save.py", "pass\n")
        ui = self.repo("ui", "editor.ts", "const reason = 'draft_conflict';\n")
        (api / "save.py").write_text("def save_draft(): pass\n")
        locations = [("api", api, "HEAD"), ("ui", ui, "HEAD")]
        r = review["inspect"](
            [desk["git_snapshot"](*l) for l in locations], locations, self.profile
        )
        self.assertEqual(r["candidates"][0]["consumer"], "ui:editor.ts")
        self.assertFalse(r["routes"])

    def test_incidents_and_false_positive(self):
        suite = json.loads((A / "incidents.json").read_text())
        self.assertEqual(replay["evaluate"](suite)["matched"], 6)
        suite[0]["expected"] = ["missing"]
        result = replay["evaluate"](suite)["cases"][0]
        self.assertEqual(result["missed"], ["missing"])
        self.assertEqual(result["unexpected"], ["contract"])

    def test_resume_private_boundary(self):
        j = desk["Journal"](self.home / "desk.sqlite")

        def add(kind, text, user="A", **extra):
            j.add(dict(kind=kind, text=text, feature="CAN-1", **extra), user)

        add("feature", "Save")
        add("decision", "Old decision", reason="test")
        add("checkpoint", "Paused", nextStep="Check the second tab")
        add("checkpoint", "Other private step", user="B", nextStep="Private")
        add("chat", "Private text", user="B")
        add("decision", "Retain draft", user="B", reason="test")
        output = self.call(
            "desk", "--home", self.home, "--user", "A", "--feature", "CAN-1"
        )
        self.assertIn("Retain draft", output)
        self.assertIn("Check the second tab", output)
        self.assertNotIn("Private", output)
        self.assertNotIn("Old decision", output)

    def test_research_session(self):
        def ux(action, *args, **kw):
            return self.call("ux", action, "CAN-1", "--home", self.home, *args, **kw)

        ux("create", "--user", "Research", "--text", "Avoid data loss")
        ux("option", "--user", "Dev", "--text", "Inline alert")
        ux("option", "--text", "Compare panel")
        ux("choose", "--option", "1", "--text", "Faster", code=2)
        events = subprocess.check_output(
            ["node", ROOT / "examples/research/sample.mjs"], text=True
        )
        self.assertNotIn("example detail", events)
        self.assertNotIn("privateField", events)
        args = ["--schema", A / "ux-schema.json"]
        raw = json.loads(events)
        raw[0]["body"] = "secret"
        ux("capture", *args, stdin=json.dumps(raw), code=2)
        ux("capture", *args, stdin=events)
        ux("observe", "--user", "Research", "--text", "Recovered without help")
        ux("choose", "--user", "Dev", "--option", "1", "--text", "Fewer steps")
        output = ux("show")
        for evidence in ("conflict 412", "Unobserved", "Research", "Option 1", "Dev"):
            self.assertIn(evidence, output)
        self.assertNotIn("secret", output)

    def test_order_at_each_boundary(self):
        trace = json.loads((A / "incidents.json").read_text())[-1]["profile"]["order"]
        self.assertEqual(rules["check_order"](trace), [])
        for stage in ("sent", "received", "revealed", "announced"):
            for bad in ([2, 1, 3], [1, 3], [1, 1, 2, 3]):
                self.assertTrue(rules["check_order"]({**trace, stage: bad}))
        for stage in ("reading", "visual"):
            self.assertTrue(
                rules["check_order"]({**trace, stage: [[1], [1, 2], [2, 1]]})
            )
        with self.assertRaises(ValueError):
            rules["check_order"]({})
        api = self.repo("api", "save.py", "pass")
        path = self.home / "profile.json"
        args = [
            "--repo",
            "api",
            api,
            "HEAD",
            "--review-config",
            path,
            "--ordered-blocks",
        ]
        path.write_text(json.dumps(self.profile))
        self.call("gate", *args, code=2)
        path.write_text(json.dumps({**self.profile, "order": trace}))
        self.call("gate", *args)
        path.write_text(
            json.dumps({**self.profile, "order": dict(trace, sent=[2, 1, 3])})
        )
        self.call("gate", *args, code=1)

    def test_observer_disabled_and_bounds(self):
        subprocess.run(
            [
                "node",
                "--input-type=module",
                "-e",
                """
import {createObserver} from "./plugins/pied-piper/skills/team-desk/assets/observe.mjs";
import assert from "node:assert/strict";
const schema={read:["items"]};
const off=createObserver(schema);
off.observe("read","success");
assert.equal(off.drain().length,0);
const live=createObserver(schema,{enabled:true,limit:1});
live.observe("other","success");
live.observe("read","empty",{body:{items:[],secret:"secret"},url:"private"});
live.observe("read","success");
assert.deepEqual(live.drain(),[{operation:"read",state:"empty",fields:{items:"empty-array"},timing:"unknown",status:null}]);
assert.deepEqual(live.drain(),[]);
""",
            ],
            cwd=ROOT,
            check=True,
        )
