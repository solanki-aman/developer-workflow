import importlib.util
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT/"plugins/pied-piper/skills/team-desk/scripts"
BRIEF = ROOT/"examples/handoff/handoff.json"


class Design(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.prototype = self.root/"prototype.html"

    def cli(self, *args, fail=False):
        p = subprocess.run([sys.executable, "-I", SCRIPTS/"piper.py", "design", *args],
                           capture_output=True, text=True, cwd=self.root, timeout=45)
        if fail:
            self.assertNotEqual(p.returncode, 0)
        else:
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads(p.stdout)

    def build(self, *args):
        return self.cli("prototype", BRIEF, "--out", self.prototype, "--home", self.root, *args)

    def test_discovery_and_text_only(self):
        (self.root/"DESIGN.md").write_text("</script><script>alert(1)</script>")
        (self.root/"tokens.css").write_text(":root{--accent:#123456;}")
        (self.root/"components.json").write_text('{"Chart":"Spending"}')
        (self.root/"components").mkdir()
        (self.root/"components/Chart.tsx").write_text("private implementation")
        self.cli("discover", self.root, "--out", "pack.json")
        result = self.build("--system", self.root, "--ui", self.root)
        self.assertEqual((result["tokens"], result["components"]), (1, 1))
        page = self.prototype.read_text()
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("private implementation", page)
        self.assertIn("Partial failure", page)
        js = page.split("<script>")[1].split("</script>")[0]
        subprocess.run(["node", "--check"], input=js, text=True, check=True)

    def test_enterprise_precedence(self):
        api = runpy.run_path(str(SCRIPTS/"team.py"))
        org = api["validate_org"](dict(organization="Example", required=[], recommend=[],
                     assistants=["claude"], challenge=[], design={"tokens.css":"--accent:#012345;"}))
        user = api["validate_config"](dict(team="Editors", enterprise="Example",
                     design={"tokens.css":"--accent:#ffffff;", "DESIGN.md":"Example rules"}))
        api["memory"]["remember"](self.root/"desk.sqlite", "", "dev", "team",
                                 dict(team=api["combine"](user, org),digest="fixture"))
        self.build("--user","dev")
        page = self.prototype.read_text()
        self.assertIn("#012345",page)
        self.assertNotIn("#ffffff",page)
        self.assertIn("Example rules",page)

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow is optional")
    def test_review(self):
        from PIL import Image
        result = self.build()
        image = Image.new("RGB", (100, 80), "white")
        image.save(self.root/"before.png")
        image.putpixel((10, 20), (60,0,0))
        image.save(self.root/"after.png")
        selection = dict(fingerprint=result["fingerprint"], direction="Focus",
                         operation="explainVariance", scenario="Complete stream", events=4)
        (self.root/"choice.json").write_text(json.dumps(selection))
        args = ["compare", "--selection", "choice.json", "--prototype", self.prototype,
                "--reference", "before.png", "--actual", "after.png", "--out", "diff.png"]
        self.assertEqual(self.cli(*args)["changed_pixels"], 1)
        self.prototype.write_text(self.prototype.read_text()+"changed")
        self.cli(*args[:-1], "second.png", fail=True)
        self.assertFalse((self.root/"second.png").exists())

    @unittest.skipUnless(importlib.util.find_spec("mcp") and sys.platform != "win32", "Needs MCP SDK and POSIX")
    def test_read_only_mcp(self):
        fake = self.root/"server"
        fake.write_text("#!" + sys.executable + "\n" + """
import sys,json
from pathlib import Path
assert sys.argv[1:] == ["mcp"]
for line in sys.stdin:
    req = json.loads(line)
    with Path(__file__).with_suffix(".log").open("a") as out:
        out.write(line)
    if "id" not in req:
        continue
    if req["method"]=="initialize":
        result=dict(protocolVersion=req["params"]["protocolVersion"],capabilities={"tools":{}},
                    serverInfo={"name":"test","version":"1"})
    elif req["method"]=="tools/list":
        result=dict(tools=[dict(name="get_file",inputSchema={"type":"object"})])
    else:
        assert req["method"]=="tools/call" and req["params"]["name"]=="get_file"
        result=dict(content=[dict(type="text",text="# Example")])
    print(json.dumps(dict(jsonrpc="2.0",id=req["id"],result=result)),flush=True)
""")
        fake.chmod(0o700)
        args = ["import","--binary",fake,"--out",self.root,"--project","10000000-0000-4000-a000-000000000000","--file"]
        self.cli(*args, "../file",fail=True)
        self.cli(*args, "DESIGN.md")
        self.assertEqual((self.root/"DESIGN.md").read_text(),"# Example")
        calls = [json.loads(line) for line in (self.root/"server.log").read_text().splitlines()]
        self.assertEqual([v["params"]["name"] for v in calls if v["method"]=="tools/call"],["get_file"])
