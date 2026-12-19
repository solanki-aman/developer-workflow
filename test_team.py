import json, runpy, subprocess, sys, tempfile, time, unittest
from pathlib import Path

scripts = Path(__file__).parent / "plugins/pied-piper/skills/team-desk/scripts"
space = runpy.run_path(str(scripts / "space.py"))


class TeamTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / "private"
        self.person = {"name": "Lin", "instructions": "Review my assumptions."}

    def call(self, *args, body=None, error=False):
        p = subprocess.run(
            [
                sys.executable,
                "-I",
                str(scripts / "desk.py"),
                "--home",
                str(self.home),
                *map(str, args),
            ],
            input=json.dumps(body),
            text=True,
            capture_output=True,
        )
        self.assertEqual(p.returncode, 2 if error else 0, p.stderr)
        if not error and not "--init-team" in args:
            return json.loads(p.stdout)

    def git(self, *args):
        subprocess.run(
            [
                "git",
                "-C",
                str(self.root),
                "-c",
                "user.name=Test",
                "-c",
                "user.email=demo@example.com",
                *args,
            ],
            check=True,
            capture_output=True,
        )

    def init(self):
        self.git("init")
        self.call("--init-team", self.root)
        self.call("--init-team", self.root, error=True)
        (self.root / ".piper.json").write_text(
            json.dumps({"defaults": {"style": "project"}})
        )
        self.git("add", "piper.json", ".piper.json")
        self.git("commit", "-m", "Team")

    def test_preview_approval_scope_and_offline(self):
        self.init()
        cmd = ["--setup", self.root, "--project", self.root]
        preview = self.call(*cmd)
        self.assertFalse(self.home.exists())
        self.call(*cmd, "--approve", "bad", error=True)
        (self.root / "piper.json").write_text('{"team":"Uncommitted"}')
        self.call(*cmd, "--approve", preview["approval"])
        self.call("--incubator", "preferences", body={"coaching": "ask"})
        data = self.call("--repo", "web", self.root, "HEAD", "--next", "--json")[
            "guidance"
        ]
        self.assertEqual(data["team"], "Product Engineering")
        self.assertEqual(
            data["projects"]["web"]["preferences"],
            dict(style="project", coaching="ask"),
        )
        self.assertTrue(data["required"])
        self.git("commit", "-am", "change")
        self.call(*cmd, "--approve", preview["approval"], error=True)
        self.assertEqual(self.call("--incubator", "list")["shared"][0]["name"], "Anton")
        self.call("--incubator", "disconnect")
        self.assertFalse(self.call("--incubator", "list")["shared"])

    def test_reject_executables(self):
        self.init()
        (self.root / "piper.json").write_text('{"team":"Bad","hooks":["run"]}')
        self.git("commit", "-am", "Unexpected hook")
        self.call("--setup", self.root, error=True)

    def test_memory_and_export(self):
        self.call("--incubator", "save", body={"member": self.person})
        self.call("--incubator", "save", body={"member": self.person}, error=True)
        self.call(
            "--feature",
            "A",
            "--incubator",
            "note",
            body={"name": "Lin", "note": "Private"},
        )

        def use(feature, action):
            return self.call(
                "--feature", feature, "--incubator", action, body={"name": "lin"}
            )

        self.assertEqual(use("A", "use")["privateNote"], "Private")
        self.assertIsNone(use("B", "use")["privateNote"])
        self.assertEqual(use("A", "export"), self.person)
        self.assertFalse(
            self.call("--user", "other", "--incubator", "list")["personal"]
        )
        self.call(
            "--incubator",
            "outcome",
            body=dict(metric="review", value=-1, evidence="Unknown"),
            error=True,
        )

    def test_only_invited_model(self):
        seen = []

        def generate(model, context):
            seen.append(context)
            return "Look for a smaller test."

        config = dict(title="Review", cards=[], profiles=[self.person])
        room = space["Space"](config, "test", generate)
        req = dict(name="Sam", sid="a")
        with self.assertRaises(ValueError):
            room.sync(dict(req, name="LIN"))
        room.sync(dict(req, message="@Other what do you think?"))
        self.assertFalse(seen)
        room.sync(dict(req, message="@lin what do you think?"))
        for _ in range(100):
            if not room.busy:
                break
            time.sleep(0.01)
        self.assertEqual(seen[0]["teammate"], self.person)
        self.assertEqual(room.messages[-1]["role"], "ai")
        self.assertEqual(room.messages[-1]["name"], "Lin")
        with self.assertRaises(ValueError):
            space["server"]("", config, vault=True)
