import json, tempfile, subprocess, shlex, sys, unittest, shutil
from pathlib import Path
import devflow as d

src = Path(d.__file__).resolve().parent


class TestLifecycle(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name) / "test workspace"
        for repo in ["ui", "api"]:
            shutil.copytree(src / repo, self.dir / repo)
        p = self.dir / "feature.json"
        shutil.copyfile(src / "feature.json", p)
        self.cfg, self.roots = d.profile(p)
        self.cli = [sys.executable, str(src / "devflow.py"), "--profile", str(p)]
        self.input = {
            "cwd": str(self.dir / "api"),
            "tool_name": "Write",
            "tool_input": {"file_path": "events.json"},
        }

    def hook(self, host, evt, **kwargs):
        return d.hook(self.cfg, self.roots, host, evt, {**self.input, **kwargs})

    def test_contract_changes(self):
        self.assertEqual(d.inspect(self.cfg, self.roots)[0]["status"], "mismatch")
        (self.dir / "ui/subscriptions.json").write_text(
            '{"refresh":{"on":"canvas_updated"}}'
        )
        self.assertEqual(d.inspect(self.cfg, self.roots)[0]["status"], "match")
        self.assertEqual(self.hook("cursor", "edited"), {})

    def test_scope(self):
        self.assertEqual(self.hook("codex", "start", cwd=str(self.dir.parent)), {})
        self.assertEqual(
            self.hook("cursor", "edited", tool_input={"file_path": "notes.txt"}), {}
        )

    def test_non_edit(self):
        self.assertEqual(self.hook("claude", "edited", tool_name="Read"), {})

    def test_followup_limits(self):
        for client in ["codex", "claude"]:
            self.assertEqual(self.hook(client, "stop")["decision"], "block")
            self.assertEqual(self.hook(client, "stop", stop_hook_active=True), {})
        self.assertIn(
            "followup_message", self.hook("cursor", "stop", status="completed")
        )
        self.assertEqual(
            self.hook("cursor", "stop", status="completed", loop_count=1), {}
        )
        self.assertEqual(self.hook("cursor", "stop", status="aborted"), {})

    def test_incomplete(self):
        (self.dir / "ui/subscriptions.json").unlink()
        self.assertIn("unverified", self.hook("cursor", "edited")["additional_context"])
        self.assertEqual(self.hook("claude", "stop"), {})
        self.assertEqual(
            subprocess.run(self.cli + ["verify"], capture_output=True).returncode, 2
        )

    def test_evidence(self):
        res = subprocess.run(self.cli + ["review"], capture_output=True)
        self.assertEqual(res.returncode, 1)
        obj = json.loads(res.stdout)
        self.assertEqual(len(obj["contracts"][0]["producer_sha256"]), 64)
        self.assertEqual(len(obj["acceptance_not_executed"]), 3)

    def test_outside_checkout(self):
        self.cfg["contracts"][0]["consumer"][1] = "../api/events.json"
        self.assertEqual(d.inspect(self.cfg, self.roots)[0]["status"], "incomplete")

    def test_generated_configs(self):
        for host in ["claude", "cursor", "codex"]:
            config = json.loads(subprocess.check_output(self.cli + ["config", host]))
            self.assertEqual(len(config["hooks"]), 2)
            for evt, arr in config["hooks"].items():
                cmd = (
                    arr[0]["command"]
                    if host == "cursor"
                    else arr[0]["hooks"][0]["command"]
                )
                response = json.loads(
                    subprocess.check_output(
                        shlex.split(cmd), input=json.dumps(self.input).encode()
                    )
                )
                ctx = (
                    response["additional_context"]
                    if host == "cursor"
                    else response["hookSpecificOutput"]["additionalContext"]
                )
                self.assertIn(
                    (
                        "canvas-edits"
                        if evt.lower() == "sessionstart"
                        else "canvas_updated"
                    ),
                    ctx,
                )


if __name__ == "__main__":
    unittest.main()
