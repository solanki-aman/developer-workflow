"""Two independent participants and one simulated model in the served canvas."""

import os
from pathlib import Path
import runpy
import sys
import threading

from playwright.sync_api import sync_playwright, expect

scripts = (
    Path(__file__).resolve().parents[1] / "plugins/pied-piper/skills/team-desk/scripts"
)
lab = runpy.run_path(str(scripts / "lab.py"))
space = runpy.run_path(str(scripts / "space.py"))
contexts = []
ready = threading.Event()


def generate(model, context):
    contexts.append(context)
    ready.wait(8)
    return "Reject the stale draft with 412 and preserve both titles."


def exercise(page, data, model, args):
    http, url = space["server"](page, data, model, generate=generate)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            errors = []

            def join(who):
                tab = browser.new_page(
                    viewport=dict(width=1440, height=900), reduced_motion="reduce"
                )
                tab.set_default_timeout(5500)
                tab.on("pageerror", lambda e: errors.append(str(e)))
                tab.goto(url)
                tab.fill("#nickname", who)
                tab.click("#joinForm button")
                expect(tab.locator("#spacePanel")).to_be_visible()
                return tab

            a, b = join("Maya"), join("Leo")
            expect(a.locator("#who")).to_contain_text("Leo")
            assert a.request.post(url.split("#")[0] + "sync", data={}).status == 403
            assert "Save draft" not in a.request.get(url.split("#")[0]).text()
            a.fill("#say", "Can we protect both titles?")
            expect(b.locator("#activity")).to_contain_text("Maya")
            a.press("#say", "Enter")
            expect(b.locator("#thread")).to_contain_text("both titles")
            assert not contexts
            a.fill("#say", "Unsent thought")
            a.click('[data-channel="review"]')
            expect(a.locator("#say")).to_have_value("")
            a.fill("#say", "Review the stale save")
            a.press("#say", "Enter")
            expect(a.locator("#thread")).to_contain_text("Review the stale save")
            b.click('[data-channel="review"]')
            expect(b.locator("#thread")).to_contain_text("Review the stale save")
            for tab in (a, b):
                tab.click('[data-channel="general"]')
                expect(tab.locator("#thread")).not_to_contain_text(
                    "Review the stale save"
                )
            expect(a.locator("#say")).to_have_value("Unsent thought")
            a.fill("#say", "")
            a.route(
                "http://localhost:4173/**",
                lambda route: route.fulfill(
                    content_type="text/html", body="<p>Local build</p>"
                ),
            )
            a.click('#rail [data-view="run"]')
            a.fill("#appUrl", "http://localhost:4173/")
            a.click("#appForm button")
            expect(a.frame_locator("#frameMount iframe").locator("p")).to_have_text(
                "Local build"
            )
            a.click("#startCanvas")
            a.click('[data-kind="Question"]')
            a.fill("#draft", "Private unfinished note")
            b.fill("#say", "What do you think @piper?")
            b.press("#say", "Enter")
            expect(a.locator("#activity")).to_contain_text("replying")
            assert "both titles" in str(contexts) and "unfinished" not in str(contexts)
            ready.set()
            expect(a.locator("#thread .ai")).to_contain_text("412")
            expect(b.locator("#thread .ai")).to_contain_text("412")
            b.locator("#thread .ai").hover()
            b.click("#thread .ai button")
            expect(a.locator("#draft")).to_have_value("Private unfinished note")
            a.click("#new")
            expect(a.locator("#list")).to_contain_text("AI · Idea")
            a.select_option("#refer", index=1)
            a.fill("#say", "Can you test this?")
            a.press("#say", "Enter")
            expect(b.locator("#thread article").last).to_contain_text("412")
            for t in (a, b):
                t.click("#menu summary >> nth=0")
                t.select_option("#list", index=1)
            a.fill("#draft", "Preserve both drafts")
            b.fill("#draft", "Keep local copy")
            a.click("#edit")
            expect(b.locator("#spaceStatus")).to_contain_text("waiting")
            b.click("#edit")
            expect(b.locator("#recovery")).to_be_visible()
            expect(b.locator("#list")).to_contain_text("Preserve both")
            with b.expect_download() as download:
                b.click("#backup")
            assert "Keep local copy" in download.value.path().read_text()
            a.locator("#roster button", has_text="Anton").click()
            expect(a.locator("#say")).to_have_value("@Anton ")
            a.fill("#say", "@Anton what should we check?")
            a.press("#say", "Enter")
            expect(b.locator("#thread .ai").last).to_contain_text("Anton · AI")
            assert contexts[-1]["teammate"]["name"] == "Anton"
            assert "not for the model" not in str(contexts)
            assert (
                "not for the model" not in page and "challenge assumptions" not in page
            )
            assert not errors, errors
            browser.close()
    finally:
        http.shutdown()
        http.server_close()


import tempfile, subprocess, json

original = runpy.run_path
with tempfile.TemporaryDirectory() as home:
    for op, body in [
        (
            "save",
            {"member": {"name": "Anton", "instructions": "challenge assumptions"}},
        ),
        ("note", {"name": "Anton", "note": "not for the model"}),
    ]:
        subprocess.run(
            [
                sys.executable,
                "-I",
                str(scripts / "desk.py"),
                "--home",
                home,
                "--feature",
                "Test",
                "--incubator",
                op,
            ],
            input=json.dumps(body),
            text=True,
            check=True,
        )
    lab["build"].__globals__["runpy"].run_path = lambda path: (
        {"serve": exercise} if Path(path).name == "space.py" else original(path)
    )
    sys.argv = [
        "lab.py",
        "canvas",
        "--space",
        "--title",
        "Save draft",
        "--model",
        "test",
        "--feature",
        "Test",
        "--home",
        home,
        "--teammate",
        "Anton",
    ]
    lab["main"]()
print(
    "Shared replies, presence, card references, private drafts, sync and conflict recovery passed"
)
