"""Local Incubator, private notes, exports and outcome metrics."""

import re, os, subprocess, sys, tempfile
from contextlib import contextmanager
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

scripts = (
    Path(__file__).resolve().parents[1] / "plugins/pied-piper/skills/team-desk/scripts"
)


@contextmanager
def serve(home, name, *args):
    with subprocess.Popen(
        [sys.executable, "-I", str(scripts / name), *args, "--home", home],
        stdout=subprocess.PIPE,
        text=True,
    ) as proc:
        try:
            url = proc.stdout.readline().strip().split()[-1]
            assert url.startswith("http://127.0.0.1:")
            yield url
        finally:
            proc.terminate()
            proc.wait(timeout=5)


def tap(page, name):
    page.get_by_role("button", name=name, exact=True).first.click()


def shot(tab, name):
    if os.getenv("PP_SCREEN"):
        tab.screenshot(path=str(Path(os.environ["PP_SCREEN"]) / (name + ".png")))


with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    errors = []
    with serve(home, "desk.py", "--dashboard", "--demo", "--no-browser") as url:
        tab = b.new_page(
            viewport=dict(width=1370, height=890),
            color_scheme="dark",
            reduced_motion="reduce",
        )
        tab.set_default_timeout(6000)
        tab.on("pageerror", lambda e: errors.append(str(e)))
        tab.goto(url)
        tap(tab, "Incubator")
        tap(tab, "Start with Anton")
        tap(tab, "Save teammate")
        tap(tab, "Create teammate")
        tab.fill("[name=name]", "Mira")
        tab.fill(
            "[name=instructions]",
            "Think like a product designer. Help me sketch the simplest recovery flow. Check it against the actual API response.",
        )
        tap(tab, "Save teammate")
        expect(tab.get_by_text("@Mira", exact=True)).to_be_visible()
        tap(tab, "Memory")
        tab.fill(
            "[name=note]",
            "Keep both drafts until the author chooses which version to save.",
        )
        tap(tab, "Save memory")
        tab.reload()
        expect(tab.locator(".privateNote")).to_contain_text("Keep both drafts")
        tab.mouse.move(0, 0)
        shot(tab, "incubator")
        tap(tab, "Work together")
        assert "both drafts" in tab.locator("#personBrief").input_value()
        tap(tab, "Close")
        tap(tab, "Export")
        assert "both drafts" not in tab.locator("dialog").inner_text()
        with tab.expect_download() as download:
            tap(tab, "Download profile")
        import json

        assert set(json.load(open(download.value.path()))) == {"name", "instructions"}
        tap(tab, "Close")
        tap(tab, "Settings")
        tap(tab, "Edit preferences")
        tab.fill("[name=style]", "Concise")
        tap(tab, "Save preferences")
        expect(tab.get_by_text("Concise", exact=True)).to_be_visible()
        tap(tab, "Outcomes")
        for metric, value, evidence in [
            ("review", "12", "Compared with a 30-minute manual review."),
            ("defects", "1", "Reproduced a silent overwrite in two tabs."),
            (
                "resumes",
                "1",
                "Recovered the agreed retry policy after switching tools.",
            ),
        ]:
            tap(tab, "Log outcome")
            tab.select_option("[name=metric]", metric)
            tab.fill("[name=value]", value)
            tab.fill("[name=evidence]", evidence)
            tap(tab, "Save outcome")
            expect(tab.locator("#content")).to_contain_text(evidence)
        tab.mouse.move(0, 0)
        shot(tab, "outcomes")
        tab.set_viewport_size(dict(width=320, height=740))
        for name in ["Incubator", "Home", "Spaces", "Settings", "Outcomes"]:
            tap(tab, name)
            assert tab.evaluate(
                "document.documentElement.scrollWidth<=innerWidth"
            ), name
        assert not errors, errors
        b.close()

with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    with serve(
        home, "desk.py", "--dashboard", "--feature", "PP-1", "--no-browser"
    ) as url:
        tab = b.new_page()
        tab.goto(url)
        tap(tab, "Spaces")
        with tab.expect_popup(timeout=7000) as view:
            tap(tab, "Open local Space")
        page = view.value
        page.set_default_timeout(7000)
        page.fill("#nickname", "Maya")
        page.click("#joinForm button")
        expect(page.locator("#spacePanel")).to_be_visible()
        expect(page.locator("#askPiper")).to_be_disabled()
        page.close()
        tab.close()
    b.close()
