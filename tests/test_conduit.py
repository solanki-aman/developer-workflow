"""Offline tests. The user's MCP session belongs to the host."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS=Path(__file__).resolve().parents[1]/"plugins/pied-piper/skills/team-desk/scripts"
api=runpy.run_path(str(SCRIPTS/"conduit.py"))
URL="https://example.slack.com/archives/C01234567/p1735000000000123"


class Conduit(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)

    def cli(self,action,*args,user="dev",feature="F-2",fail=False):
        result=subprocess.run([sys.executable,"-I",SCRIPTS/"piper.py","mcp",action,
            "--assistant","claude","--feature",feature,"--user",user,"--home",self.home,*args],
            capture_output=True,text=True)
        if fail:
            self.assertNotEqual(result.returncode,0)
            return
        self.assertEqual(result.returncode,0,result.stderr)
        return json.loads(result.stdout)

    def test_scope(self):
        self.cli("link","--jira","APP-12","--slack",URL+"?thread_ts=1734000000.000111&foo=discardme")
        self.assertNotIn(b"discardme",(self.home/"desk.sqlite").read_bytes())
        self.assertEqual(self.cli("issue")["issue"],"APP-12")
        self.assertEqual(self.cli("thread")["target"]["thread_ts"],"1734000000.000111")
        reply=self.cli("reply")
        self.assertFalse(reply["executed"])
        self.assertTrue(reply["requires_explicit_send"])
        self.assertEqual(self.cli("show",user="other")["linked"],{})
        self.assertEqual(self.cli("show",feature="F-3")["linked"],{})
        self.cli("link","--jira","APP-13",fail=True)
        self.cli("link","--jira","APP-13","--replace")
        self.assertEqual(self.cli("issue")["issue"],"APP-13")
        self.cli("unlink")
        self.assertEqual(self.cli("show")["linked"],{})

    def test_bad_destinations(self):
        self.assertEqual(api["thread"](URL)["thread_ts"],"1735000000.000123")
        for link in (URL.replace("https","http"),URL.replace(".com",".com.invalid"),
                     URL.replace("example","x@example"),URL+"?cid=C09876543",
                     URL+"?thread_ts=x",URL.replace("/C","/D")):
            with self.assertRaises(ValueError):
                api["thread"](link)
        self.cli("link","--jira","APP-1;send",fail=True)
        self.cli("reply",fail=True)

    def test_team_boundary(self):
        args=type("Args",(),dict(home=self.home,user="dev",assistant="claude",
            action="link",feature="F",jira="ABC-1",slack=None,replace=False))
        state=dict(context={"assistants":["claude"]},digest="team1")
        with patch.dict(api["team"],load=lambda *a:state):
            api["resolve"](args)
            args.action="show"
            state["digest"]="team2"
            self.assertEqual(api["resolve"](args)["linked"],{})
            state["context"]["assistants"]=["cursor"]
            with self.assertRaises(ValueError):
                api["resolve"](args)
            state["context"]={"management":"review required"}
            with self.assertRaises(ValueError):
                api["resolve"](args)
