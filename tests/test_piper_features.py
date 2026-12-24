"""Local integration checks using synthetic identities and a loopback Space."""
import concurrent.futures
import json
import shutil
import zipfile
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError

SKILLS = Path(__file__).resolve().parents[1] / "plugins/pied-piper/skills"
SCRIPTS = SKILLS / "team-desk/scripts"


class Features(unittest.TestCase):
    def test_showcase(self):
        if not all(shutil.which(t) for t in ("node", "ffmpeg", "ffprobe")):
            self.skipTest("Missing media tools")
        build = SKILLS / "prepare-pr/showcase/build.cjs"
        if subprocess.run(["node", "-e", "require('pptxgenjs');require('@napi-rs/canvas')"],
                          cwd=build.parent, capture_output=True).returncode:
            self.skipTest("Install showcase dependencies")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            story = root / "story.json"
            dest = root / "export"
            scene = dict(title="Save", caption="Compare drafts", revision="head", seconds=2)
            plan = dict(feature="Example", revision="head", outcome="Both drafts survive",
                        before="A lost edit", benefit="Choose either draft",
                        scenes=[dict(scene, clip="save.mp4"), dict(scene, image="result.png")])
            def render():
                story.write_text(json.dumps(plan))
                return subprocess.run(["node", build, story, dest], capture_output=True, text=True)
            self.assertIn("approved", render().stderr)
            plan.update(approved=True, revision="other")
            self.assertIn("revision mismatch", render().stderr)
            self.assertFalse(dest.exists())
            plan.update(revision="head")
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            "color=blue:s=320x180:r=30:d=2", "-frames:v", "1", "-threads", "1",
                            root/"result.png", "-c:v", "libx264", root/"save.mp4"], check=True)
            result = render()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((dest/"demo.mp4").stat().st_size)
            with zipfile.ZipFile(dest/"executive-summary.pptx") as slides:
                self.assertIn(b"Both drafts survive", slides.read("ppt/slides/slide1.xml"))
                self.assertNotIn("ppt/slides/slide2.xml", slides.namelist())
            self.assertNotEqual(render().returncode, 0)

    def test_personal(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder) / "app"
            repo.mkdir()
            def git(*args):
                subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)
            def coach(action, *extra):
                return json.loads(subprocess.check_output(
                    [sys.executable, "-I", SCRIPTS / "coach.py", "--home", folder,
                     "--repo", repo, "--personal", action, *extra]))
            git("init", "-q")
            git("config", "user.name", "Example")
            git("config", "user.email", "one@example.invalid")
            for i in range(3):
                (repo / "save.py").write_text(f"max_retries = {i}\n")
                git("add", ".")
                git("commit", "-qm", "private-message")
            (repo / "save.py").write_text("max_retries = 4\n")
            self.assertFalse(coach("run")["enabled"])
            coach("enable")
            report = coach("run")
            self.assertEqual(report["challenge"]["matching_commits"], 3)
            self.assertNotIn("example.invalid", str(report))
            self.assertNotIn("private-message", str(report))
            self.assertNotIn("evidence", report)
            self.assertEqual(len(coach("show")["evidence"]["retry"]), 3)
            coach("mute", "--topic", "retry")
            self.assertIsNone(coach("run")["challenge"])
            coach("restore", "--topic", "retry")
            self.assertIsNotNone(coach("run")["challenge"])
            git("config", "user.email", "two@example.invalid")
            self.assertFalse(coach("run")["enabled"])
            git("config", "user.email", "one@example.invalid")
            coach("forget")
            self.assertFalse(coach("run")["enabled"])

    def test_space(self):
        server = runpy.run_path(str(SCRIPTS / "space.py"))["server"]
        http, url = server("test", {"title":"Example", "cards":[]})
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(http.server_close)
        self.addCleanup(http.shutdown)
        origin, secret = url.split("/#")
        def post(sid, endpoint="sync", token=secret, **args):
            data = json.dumps(dict(sid=sid, name=sid, **args)).encode()
            req = Request(origin + "/" + endpoint, data,
                          {"Origin":origin, "X-Space":token, "Content-Type":"application/json"})
            with urlopen(req, timeout=7) as result:
                return json.load(result)
        post("Maya")
        state = post("Leo")
        with self.assertRaises(HTTPError) as error:
            post("Leo", "updates", token="wrong", sequence=state["sequence"])
        self.assertEqual(error.exception.code, 403)
        with concurrent.futures.ThreadPoolExecutor() as pool:
            waiting = pool.submit(post,"Leo","updates",sequence=state["sequence"])
            post("Maya", message="Compare first", channel="review")
            self.assertGreater(waiting.result(timeout=2)["sequence"], state["sequence"])
        state = post("Leo")
        self.assertEqual(state["messages"][-1]["channel"], "review")
        self.assertEqual(state["messages"][-1]["text"], "Compare first")
        card = dict(id="a",parent=None,kind="Decision",ai=False,source="Author",
                    text="Keep both drafts",x=0,y=0)
        post("Maya",changes=[dict(id="a", before=None, after=card)])
        result = post("Leo","updates",sequence=state["sequence"])
        self.assertGreater(result["sequence"],state["sequence"])
        state = post("Leo", changes=[dict(id="a",before=None,after=dict(card,text="Overwrite"))])
        self.assertTrue(state["conflict"])
        self.assertEqual(state["cards"],[card])
        self.assertEqual(post("Leo")["sequence"],state["sequence"])
        post("Maya", typing=True)
        self.assertTrue(any(p["typing"] for p in post("Leo")["people"]))


if __name__ == "__main__":
    unittest.main()
