"""Signed review verdicts against real Git repositories and throwaway SSH keys."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

PIPER = Path(__file__).resolve().parents[1] / "plugins/pied-piper/skills/team-desk/scripts/piper.py"
CODE = "def save(draft):\n    if draft:\n        store(draft)\n    return True\n"
PROVEN = dict(kind="confirmed", impact="high", claim="Stale save accepted", check="Send v7",
              evidence="app.py:2", command="python3 probe.py", output="200", expected="412")


@unittest.skipUnless(shutil.which("ssh-keygen"), "Needs OpenSSH")
class Verdict(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.repo = self.home / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Dev")
        self.git("config", "user.email", "dev@example.com")
        self.git("config", "commit.gpgsign", "false")
        for name in ("dev", "stranger"):
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", self.home / name], check=True)
        self.write(".piper/allowed_signers", self.signer("dev"))
        self.write("app.py", "import os\n\n" + CODE)
        self.commit("base")
        self.git("switch", "-qc", "feature")
        self.write("app.py", "import os\n\n" + CODE.replace("store(draft)", "store(draft, version)"))
        self.commit("feature")

    def git(self, *args):
        return subprocess.run(["git", "-C", self.repo, *args], check=True, capture_output=True, text=True).stdout

    def write(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)

    def signer(self, key, name="dev@example.com"):
        return name + " " + (self.home / (key + ".pub")).read_text()

    def run_piper(self, action, *args, code=0):
        r = subprocess.run([sys.executable, "-I", PIPER, "verdict", action, "--repo", self.repo, "--base", "main", *args],
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return json.loads(r.stdout) if code == 0 else r.stderr

    def sign(self, key="dev", findings=(), commit=True, reviewer="dev@example.com"):
        source = self.home / "findings.json"
        source.write_text(json.dumps(list(findings)))
        args = ["--findings", source, "--key", self.home / key, "--reviewer", reviewer]
        preview = self.run_piper("sign", *args)
        self.assertFalse(preview["signed"])
        result = self.run_piper("sign", *args, "--approve", preview["payload"]["patch"])
        if commit:
            self.commit("verdict")
        return result

    def test_signed_review_passes(self):
        self.assertIn("0 of 1", self.run_piper("verify", code=1))
        self.sign()
        self.assertEqual(self.run_piper("verify")["reviewers"], {"dev@example.com": "pass"})
        self.assertIn("1 of 2", self.run_piper("verify", "--minimum", "2", code=1))

    def test_preview_writes_nothing_and_binds_approval(self):
        source = self.home / "f.json"
        source.write_text("[]")
        args = ["--findings", source, "--key", self.home / "dev"]
        self.run_piper("sign", *args)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertIn("changed since", self.run_piper("sign", *args, "--approve", "0" * 64, code=2))

    def test_clean_rebase_keeps_the_verdict(self):
        self.sign()
        self.git("switch", "-q", "main")
        self.write("app.py", "import os\n" + "# unrelated\n" * 9 + "\n" + CODE)
        self.write("other.py", "x = 1\n")
        self.commit("main moved")
        self.git("switch", "-q", "feature")
        self.git("rebase", "-q", "main")
        self.run_piper("verify")

    def test_any_change_after_review_expires_it(self):
        changed = "import os\n\n" + CODE.replace("store(draft)", "store(draft, version)")
        edits = {
            "logic": lambda: self.write("app.py", changed.replace("True", "False")),
            "indentation only": lambda: self.write("app.py", changed.replace("        store", "    store")),
            "new file": lambda: self.write("extra.py", "x = 1\n"),
            "mode": lambda: (self.repo / "app.py").chmod(0o755),
        }
        self.sign()
        reviewed = self.git("rev-parse", "HEAD").strip()
        for name, edit in edits.items():
            with self.subTest(name):
                self.git("reset", "-q", "--hard", reviewed)
                edit()
                self.commit(name)
                self.assertIn("different patch", self.run_piper("verify", code=1))

    def test_binary_change_expires_it(self):
        (self.repo / "logo.bin").write_bytes(b"\0one")
        self.commit("binary")
        self.sign()
        self.run_piper("verify")
        (self.repo / "logo.bin").write_bytes(b"\0two")
        self.commit("swap")
        self.run_piper("verify", code=1)

    def test_signer_must_be_trusted_on_base(self):
        self.write(".piper/allowed_signers", self.signer("stranger"))
        self.commit("trust myself")
        self.sign("stranger")
        self.assertIn("0 of 1", self.run_piper("verify", code=1))

    def test_edited_verdict_is_rejected(self):
        out = self.repo / self.sign(commit=False)["file"]
        data = json.loads(out.read_text())
        data["payload"]["findings"]["concerns"] = 7
        out.write_text(json.dumps(data))
        self.commit("edited")
        self.assertIn("0 of 1", self.run_piper("verify", code=1))

    def test_code_cannot_hide_in_the_verdict_folder(self):
        self.sign()
        self.write(".piper/verdicts/run.py", "print('hidden')\n")
        self.commit("hide")
        self.assertIn("Unexpected file", self.run_piper("verify", code=1))

    def test_open_findings_and_local_edits_block_signing(self):
        source = self.home / "f.json"
        source.write_text(json.dumps([PROVEN]))
        self.assertIn("Stale save accepted", self.run_piper("sign", "--findings", source, code=2))
        source.write_text("[]")
        self.write("app.py", "changed\n")
        self.assertIn("Commit tracked", self.run_piper("sign", "--findings", source, code=2))

    def test_concerns_are_counted_without_private_text(self):
        concern = dict(kind="concerns", impact="high", claim="Private worry", check="Try it")
        out = self.repo / self.sign(findings=[concern])["file"]
        self.assertNotIn("Private worry", out.read_text())
        self.assertEqual(self.run_piper("verify")["reviewers"]["dev@example.com"], "pass_with_notes")

    def test_missing_setup_is_not_a_pass(self):
        self.git("switch", "-q", "main")
        self.git("rm", "-q", ".piper/allowed_signers")
        self.commit("remove")
        self.git("switch", "-q", "feature")
        self.assertIn("allowed_signers", self.run_piper("verify", code=2))


if __name__ == "__main__":
    unittest.main()
