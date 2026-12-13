import json, tempfile, unittest, subprocess, sys
from pathlib import Path
import pluginctl as pc


class Packaging(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cfg = pc.spec(Path(__file__).resolve().parent)
        self.out = self.root / "release"
        (self.root / "plugin-spec.json").write_text(json.dumps(self.cfg))
        self.src = self.root / "plugins" / self.cfg["name"] / "skills" / "fixture"
        self.src.mkdir(parents=True)
        native = self.src.parents[1] / "claude"
        native.mkdir()
        (native / "hooks.json").write_text('{"modules":["./register.js"]}')
        (native / "register.js").write_text("export function register(on) {}")
        (self.src / "SKILL.md").write_text(
            "---\nname: fixture\ndescription: Packaging test only\n---\nReturn OK."
        )
        self.data = pc.payload(self.root, self.cfg)

    def test_tracked_marketplaces(self):
        root = Path(__file__).resolve().parent
        for path, expected in pc.catalogs(self.cfg).items():
            self.assertEqual(json.loads((root / path).read_text()), expected)
        self.assertEqual(
            (root / "plugins/pied-piper/.claude-plugin/icon.png").read_bytes(),
            (root / "assets/pied-piper.png").read_bytes(),
        )

    def test_one_shared_copy(self):
        pc.build(self.out, self.data)
        self.assertEqual(len(list(self.out.rglob("SKILL.md"))), 1)
        for path in self.out.rglob("marketplace.json"):
            entry = json.loads(path.read_text())["plugins"][0]["source"]
            folder = entry if isinstance(entry, str) else entry["path"]
            self.assertTrue((self.out / folder / "skills/fixture/SKILL.md").is_file())
        self.assertEqual(len(list(self.out.rglob("marketplace.json"))), 3)

    def test_identical_build(self):
        self.assertEqual(pc.build(self.out, self.data), pc.build(self.out, self.data))

    def test_missing(self):
        (self.src / "SKILL.md").unlink()
        with self.assertRaises(ValueError):
            pc.payload(self.root, self.cfg)

    def test_tamper(self):
        pc.build(self.out, self.data)
        next(self.out.rglob("SKILL.md")).write_text("modified")
        with self.assertRaises(ValueError):
            pc.verify(self.out, self.data)

    def test_stale(self):
        pc.build(self.out, self.data)
        (self.src / "reference.md").write_text("New file")
        with self.assertRaises(ValueError):
            pc.build(self.out, pc.payload(self.root, self.cfg))
        self.assertFalse(list(self.out.rglob("reference.md")))

    def test_private_file(self):
        (self.src / ".env").write_text("FIXTURE")
        with self.assertRaises(ValueError):
            pc.payload(self.root, self.cfg)

    def test_cli_preview(self):
        pc.build(self.out, self.data)
        for target, cmd in [
            ("claude", "claude plugin install"),
            ("codex", "codex plugin add"),
        ]:
            r = subprocess.check_output(
                [
                    sys.executable,
                    pc.__file__,
                    "install",
                    "--target",
                    target,
                    "--root",
                    str(self.root),
                ],
                text=True,
            )
            self.assertIn(cmd, r)
            self.assertIn("Preview only", r)


if __name__ == "__main__":
    unittest.main()
