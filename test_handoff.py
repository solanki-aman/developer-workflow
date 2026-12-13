import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
DESK = ROOT / "plugins/pied-piper/skills/team-desk"
SAMPLE = DESK / "assets/handoff.json"


class Handoff(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.folder = Path(t.name)
        self.home = self.folder / "research"
        self.out = self.folder / "brief"
        self.brief = json.loads(SAMPLE.read_text())

    def run_script(self, name, *args, code=0):
        r = subprocess.run(
            [sys.executable, "-I", DESK / "scripts" / (name + ".py"), *args],
            capture_output=True,
            text=True,
            cwd=self.folder,
            timeout=6,
        )
        self.assertEqual(r.returncode, code, r.stderr + r.stdout)
        return r.stdout

    def ux(self, action, *args, code=0):
        return self.run_script(
            "ux", action, "study-1", "--home", self.home, *args, code=code
        )

    def save(self, name, obj):
        path = self.folder / name
        path.write_text(json.dumps(obj))
        return path

    def export(self, *args, code=0):
        self.run_script(
            "handoff",
            "export",
            self.save("draft.json", self.brief),
            "--out",
            self.out,
            *args,
            code=code
        )
        return self.out / "handoff.json"

    def test_read_without_room_or_source(self):
        source = self.export()
        self.assertEqual(
            {f.name for f in self.out.iterdir()}, {"README.md", "handoff.json"}
        )
        for f in self.out.iterdir():
            self.assertEqual(
                f.read_bytes(), (ROOT / "examples/handoff" / f.name).read_bytes()
            )
        summary = (self.out / "README.md").read_text()
        self.export(code=2)
        (self.folder / "draft.json").unlink()
        self.assertEqual(
            self.run_script("handoff", "read", source).strip(), summary.strip()
        )
        self.assertFalse(self.home.exists())
        self.assertIn("403", summary)
        self.assertIn("No order audit", summary)

    def test_new_room_keeps_research_independent(self):
        source = self.export()
        self.ux("create", "--handoff", source)
        source.unlink()
        summary = self.ux("show")
        self.assertIn("Developer input", summary)
        self.assertIn("FIN-204", summary)
        self.assertIn("No independent room capture", summary)
        self.ux("option", "--text", "A")
        self.ux("option", "--text", "B")
        self.ux("observe", "--text", "Research note")
        self.ux("choose", "--option", "1", "--text", "Faster", code=2)

    def test_optional_attach_to_existing_room(self):
        self.ux("create", "--text", "My original question")
        self.assertNotIn("Developer input", self.ux("show"))
        source = self.export()
        self.ux("attach", "--handoff", source)
        self.ux("attach", "--handoff", source, code=2)
        result = self.ux("show")
        self.assertIn("My original question", result)
        self.assertEqual(result.count("Developer input"), 1)

    def test_evidence_and_order(self):
        schema = self.save("approved.json", {"explainVariance": ["amount"]})
        event = dict(
            operation="explainVariance",
            fields={"amount": "number"},
            state="partial",
            status=200,
            timing="slow",
        )
        trace = json.loads((DESK / "assets/incidents.json").read_text())[-2]["profile"][
            "order"
        ]
        order = self.save(
            "order.json",
            dict(source="Test audit", operation="explainVariance", trace=trace),
        )
        bad = self.save("raw.json", [{**event, "body": 123}])
        self.export("--events", bad, "--schema", schema, "--source", "Test", code=2)
        self.assertFalse(self.out.exists())
        src = self.export(
            "--events",
            self.save("events.json", [event]),
            "--schema",
            schema,
            "--source",
            "Test",
            "--order",
            order,
        )
        summary = self.run_script("handoff", "read", src)
        self.assertIn("amount=number", summary)
        self.assertIn("revealed diverged", summary)
        self.assertIn("visual block order changed", summary)

    def test_detect_credentials_and_unknown_versions(self):
        for value in (
            {"Authorization": "sensitive"},
            {"nested": [{"access_token": "123"}]},
            "Bearer xyz",
            "https://example.test/?key=test",
        ):
            self.brief["api"][0]["examples"][0]["request"] = value
            self.export(code=2)
            self.assertFalse(self.out.exists())
        self.brief["version"] = 99
        self.ux("create", "--handoff", self.save("invalid.json", self.brief), code=2)
        self.assertFalse(self.home.exists())

    def test_check_component_paths_and_exclude_code(self):
        self.brief["components"] = self.brief["components"][:1]
        src = self.folder / "ui"
        target = src / self.brief["components"][0]["path"]
        target.parent.mkdir(parents=True)
        external = self.folder / "outside.tsx"
        external.write_text("private-source-code")
        target.symlink_to(external)
        self.export("--ui", src, code=2)
        target.unlink()
        target.write_text("private-source-code")
        self.export("--ui", src)
        for f in self.out.iterdir():
            self.assertNotIn("private-source-code", f.read_text())
