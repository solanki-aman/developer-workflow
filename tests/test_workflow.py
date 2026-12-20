"""Exercise the website plan, Git checkouts, local evidence and Team Desk PR draft."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DESK = ROOT / "plugins/pied-piper/skills/team-desk"


def node(js, data=None):
    return subprocess.check_output(["node", "-e", js], input=json.dumps(data),
                                   cwd=ROOT, text=True)


class Workflow(unittest.TestCase):
    def test_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            canvas = home / "recovery.json"
            canvas.write_text(node("""
                const site = require('fs').readFileSync('site/site.js','utf8');
                const source = site.slice(site.indexOf('const options='),site.indexOf('function drawStory'));
                eval(source + 'console.log(JSON.stringify(recoveryCanvas(options[1])))');
            """))
            api, client = home / "api", home / "client"
            api.mkdir()
            client.mkdir()
            (api / "save.py").write_text("def save(version): return 200\n")
            caller = client / "editor.py"
            caller.write_text("from save import save\nassert save(8) == 200\nassert save(7) == 412\n")
            for repo in (api, client):
                for args in (["init", "-q"], ["add", "."],
                             ["-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                              "commit", "-qm", "baseline"]):
                    subprocess.run(["git", *args], cwd=repo, check=True)
            profile = home / "review.json"
            profile.write_text(json.dumps({"dependencies": [["api:save.py", "client:editor.py"]]}))
            base = [sys.executable, "-I", str(DESK / "scripts/desk.py"), "--home", tmp,
                    "--feature", "JIRA-203", "--title", "Protect both edits",
                    "--repo", "api", str(api), "HEAD", "--repo", "client", str(client), "HEAD",
                    "--review-config", str(profile)]

            def run(*args, expected=0):
                result = subprocess.run([*base, *args], cwd=home, capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stderr + result.stdout[:850])
                return json.loads(result.stdout)

            def ship():
                return run("--ship", "--from-canvas", str(canvas))

            (api / "save.py").write_text("def save(version): return 200 if version >= 7 else 412\n")
            ship()  # Initialize the local feature journal.
            scan = run("--scan", expected=2)  # Missing benchmarks must stay visible.
            self.assertIn("client:editor.py", str(scan["routes"]))
            check = ["--verify", "Two editor saves", "--", sys.executable, "-I", "-B", "-c",
                     f"import sys,runpy;sys.path.insert(0,{str(api)!r});runpy.run_path({str(caller)!r})"]
            run(*check, expected=1)
            self.assertIn("Two editor saves", str(ship()["evidence"]["Failed"]))
            (api / "save.py").write_text("def save(version): return 200 if version == 8 else 412\n")
            run(*check)
            current = ship()
            self.assertIn("Two editor saves", str(current["evidence"]["Verified"]))
            self.assertIn("Keep a separate copy", str(current["decisions"]))
            self.assertIn("reopen his copy", str(current["evidence"]["Untested"]))
            caller.write_text(caller.read_text() + "# New client revision\n")
            stale = ship()
            self.assertIn("Two editor saves", stale["stale"])
            self.assertNotIn("Two editor saves", str(stale["evidence"]["Verified"]))
            drafts = json.loads(node("""
                const fs = require("fs"), vm = require("vm");
                const ctx = vm.createContext({});
                for (const f of ["flow","review"])
                  vm.runInContext(fs.readFileSync("plugins/pied-piper/skills/team-desk/assets/"+f+".js","utf8"),ctx);
                const results = JSON.parse(fs.readFileSync(0,"utf8")).map(release => {
                  ctx.state = {release, report: {snapshot:release.snapshot}, feature:release.feature,
                    rows:[{feature:release.feature,kind:"feature",text:"Protect both edits"}],
                    repos:[{repo:"api",files:["save.py"]},{repo:"client",files:[]}]};
                  return vm.runInContext("PiperFlow.markdown(currentRelease())",ctx);
                });
                console.log(JSON.stringify(results));
            """, [current, stale]))
            self.assertIn("Draft PR · JIRA-203", drafts[0])
            self.assertIn("client · 0 changed files", drafts[0])
            self.assertIn("Re-run on current code", drafts[1])
            self.assertNotEqual(*drafts)


if __name__ == "__main__":
    unittest.main()
