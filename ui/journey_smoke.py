"""Two real local servers and an agent command sharing one feature."""

import json, os, subprocess, sys, tempfile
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

    def open_page(url):
        tab = b.new_page(
            viewport=dict(width=1440, height=940),
            color_scheme="dark",
            reduced_motion="reduce",
        )
        tab.set_default_timeout(7500)
        tab.on("pageerror", lambda e: errors.append(str(e)))
        tab.goto(url)
        return tab

    with serve(
        home,
        "lab.py",
        "canvas",
        "--space",
        "--feature",
        "PP-6",
        "--title",
        "Conflict recovery",
    ) as space, serve(
        home, "desk.py", "--feature", "PP-6", "--dashboard", "--no-browser"
    ) as desk:
        a = open_page(space)
        a.fill("#nickname", "Maya")
        a.click("#joinForm button")
        a.fill("#say", "Preserve the newer title")
        a.press("#say", "Enter")
        m = a.locator("#thread article").last
        m.hover()
        m.locator(".pinKind").select_option("Decision")
        m.locator("button[data-message-id]").click()
        t = open_page(desk)
        tap(t, "Home")
        tap(t, "Resume")
        expect(t.locator("#content")).to_contain_text(
            "Preserve the newer title", timeout=8000
        )
        tap(t, "Pin to Space")
        t.fill("#fields textarea", "How do we recover the draft?")
        t.click("#submit")
        a.click("#rail [data-view=files]")
        expect(a.locator("#artifacts")).to_contain_text("How do we recover the draft?")
        subprocess.run(
            [
                sys.executable,
                "-I",
                str(scripts / "desk.py"),
                "--home",
                home,
                "--feature",
                "PP-6",
                "--pin",
            ],
            input=json.dumps(dict(kind="Action", text="Test the two-tab race")),
            text=True,
            check=True,
            capture_output=True,
        )
        expect(a.locator("#artifacts")).to_contain_text("Test the two-tab race")
        tap(t, "Ship")
        expect(t.locator("#content")).to_contain_text("How do we recover the draft?")
        tap(t, "Home")
        tap(t, "Resume")
        tap(t, "Timeline")
        expect(t.locator("#content")).to_contain_text("Test the two-tab race")
        t.click("#fold")
        expect(t.locator("#fold")).to_have_attribute("aria-expanded","false")
        t.click("#fold")
        t.select_option("#eventSpeed","2")
        tap(t, "Play")
        expect(t.locator("#replayCursor")).to_have_value("1")
        expect(t.locator("#replayCursor")).to_have_value("2")
        tap(t, "Pause")
        t.click("#previousEvent")
        expect(t.locator("#replayCursor")).to_have_value("1")
        t.click("#nextEvent")
        expect(t.locator("#replayCursor")).to_have_value("2")
        tap(t, "Latest")
        tap(t, "Link incident")
        t.fill('[name="text"]', "Draft lost after retry")
        t.fill('[name="evidence"]', "INC-53")
        t.click("#submit")
        tap(t, "Record fix")
        t.fill('[name="text"]', "Two-tab regression now passes")
        t.fill('[name="evidence"]', "CI run 38")
        t.click("#submit")
        expect(t.locator("#content")).to_contain_text("CI run 38")
        t.locator("#replayCursor").press("Home")
        expect(t.locator("#content")).not_to_contain_text("CI run 38")
        tap(t, "Latest")
        expect(t.locator("#content")).to_contain_text("CI run 38")
        tap(t, "Challenge")
        tap(t, "I need a hint")
        expect(t.locator("#content")).to_contain_text("Guided")
        tap(t, "Prepare AI review")
        expect(t.locator(".flowDialog textarea")).to_have_value(
            __import__("re").compile("Reliability")
        )
        t.keyboard.press("Escape")
        t.close()
        a.close()
    with serve(
        home, "desk.py", "--dashboard", "--no-browser", "--feature", "PP-6"
    ) as desk:
        t = open_page(desk)
        tap(t, "Home")
        tap(t, "Resume")
        expect(t.locator("#content")).to_contain_text("Test the two-tab race")
        t.close()
    with serve(home, "desk.py", "--dashboard", "--demo", "--no-browser") as desk:
        t = open_page(desk)
        tap(t, "Home")
        tap(t, "Resume")
        tap(t, "Impact")
        t.locator('[data-id="client:editor.ts"]').click()
        expect(t.locator(".mapArea svg path").first).to_be_attached()
        expect(t.locator(".forks")).to_contain_text("dashboard.tsx")
        t.mouse.move(0, 0)
        t.locator('[data-id="api:save.py"]').click()
        t.mouse.move(0, 0)
        shot(t, "impact")
        tap(t, "Timeline")
        t.mouse.move(0,0)
        shot(t, "timeline")
        tap(t, "Overview")
        t.mouse.move(0,0)
        shot(t, "resume")
        t.set_viewport_size(dict(width=390, height=844))
        for stage in ["Overview", "Impact", "Challenge", "Timeline"]:
            tap(t, stage)
            assert t.evaluate("document.documentElement.scrollWidth<=innerWidth"), stage
        assert not errors, errors
    b.close()
    print(
        "Live cards, agent sync, history, incidents, coaching, impact and restart passed"
    )
