"""Exercise exported macOS profiles using a simulated forced preference."""
import argparse
import json
import plistlib
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/pied-piper/skills/team-desk/scripts"


class Managed(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root/"home"
        self.db = self.home/"desk.sqlite"
        self.api = runpy.run_path(str(SCRIPTS/"team.py"))
        self.args = argparse.Namespace(home=self.home, user="dev", config=None, team=None,
                                       demo=False, project=None, enterprise_config=None)
        self.wizard = runpy.run_path(str(SCRIPTS/"onboard.py"))["Session"]
        self.org = dict(organization="Example", required=["Keep tests"], challenge=[],
                        recommend=[], assistants=["claude"])
        self.team = dict(team="Editors", enterprise="Example", required=["Test retries"])
        self.raw = json.dumps(dict(version=1, organization=self.org, team=self.team))
        source = self.api["mdm"]["assignment"].__globals__
        mock = patch.dict(source, forced_value=lambda: self.raw)
        mock.start()
        self.addCleanup(mock.stop)

    def context(self):
        return self.api["load"](self.db, "dev")["context"]

    def test_assignment_lifecycle(self):
        self.assertEqual(self.context()["management"], "review required")
        session = self.wizard(self.args, self.api)
        plan = session.preview["plan"]
        self.assertTrue(plan["team"]["managed"])
        self.assertFalse(self.home.exists())
        session.apply(dict(approval=plan["approval"], coach=False))
        self.assertEqual(self.context()["management"], "current")
        self.assertEqual(self.context()["required"], ["Keep tests", "Test retries"])
        self.assertFalse((self.home/"private-coaching").exists())
        self.raw = self.raw.replace("Test retries", "Check errors")
        self.assertEqual(self.context()["management"], "review required")
        self.assertEqual(self.context()["required"], [])
        self.raw = None
        self.assertEqual(self.context()["management"], "assignment removed")
        self.assertIsNone(self.context()["team"])

    def test_no_local_override_or_stale_approval(self):
        with self.assertRaisesRegex(ValueError, "assigned team"):
            self.api["setup"](self.db, "dev", self.root, None, None)
        self.args.team = "Other"
        with self.assertRaisesRegex(ValueError, "device assignment"):
            self.wizard(self.args, self.api)
        self.args.team = "editors"
        session = self.wizard(self.args, self.api)
        self.raw = self.raw.replace("Test retries", "Check errors")
        with self.assertRaisesRegex(ValueError, "Configuration changed"):
            session.apply(dict(approval=session.preview["plan"]["approval"], coach=False))
        self.assertFalse(self.home.exists())

    def test_invalid_assignment(self):
        for invalid in ["null", "{}", self.raw.replace("Example", "Mismatch", 1),
                        self.raw.replace('"version": 1', '"version": 9')]:
            self.raw = invalid
            with self.assertRaises(ValueError):
                self.context()

    def test_export_committed_snapshot(self):
        def git(*args):
            subprocess.run(["git", "-C", self.root, "-c", "user.name=Test",
                            "-c", "user.email=test@example.invalid", *args], check=True)
        git("init", "-q")
        (self.root/"enterprise.json").write_text(json.dumps(self.org))
        (self.root/"piper.json").write_text(json.dumps(self.team))
        git("add", ".")
        git("commit", "-qm", "approved")
        (self.root/"piper.json").write_text("uncommitted")
        dest = self.root/"test.mobileconfig"
        command = [sys.executable, "-I", SCRIPTS/"piper.py", "mdm", self.root,
                   "--enterprise-config", self.root, "--output", dest]
        subprocess.run(command, check=True, capture_output=True)
        payload = plistlib.loads(dest.read_bytes())
        self.assertEqual(payload["PayloadScope"], "System")
        inner, = payload["PayloadContent"]
        self.assertEqual(inner["PayloadType"], "com.apple.ManagedClient.preferences")
        settings = inner["PayloadContent"]["io.github.solanki-aman.piedpiper"]
        self.raw = settings["Forced"][0]["mcx_preference_settings"]["TeamAssignment"]
        self.assertEqual(self.api["managed_team"]()["team"], "Editors")
        self.assertNotIn(str(self.root), self.raw)
        self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
