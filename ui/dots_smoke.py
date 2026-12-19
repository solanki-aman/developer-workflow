"""Exercise the custom dot builder and signal inbox with synthetic Git data."""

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
        tap(tab, "Settings")
        tap(tab, "Watches")
        tap(tab, "Create watch")
        tab.fill('[name="name"]', "Save contract")
        tab.fill('[name="path"]', "api:*.py")
        tab.fill(
            '[name="goal"]', "Check whether a retry could overwrite a newer title."
        )
        tap(tab, "Preview")
        expect(tab.locator("#dotPreview")).to_contain_text("api:save.py")
        tap(tab, "Save watch")
        expect(tab.locator(".dotGrid")).to_contain_text("Ready")
        tap(tab, "Customize")
        tab.select_option('[name="trigger"]', "failure")
        tab.fill('[name="name"]', "Release checks")
        tab.fill(
            '[name="goal"]', "Find the first failing check and suggest a reproduction."
        )
        tab.fill('[name="path"]', "")
        tap(tab, "Save watch")
        expect(tab.locator(".dotGrid")).to_contain_text("Release checks")
        tab.mouse.move(0, 0)
        shot(tab, "dots")
        card = tab.locator(".dotGrid .panel").filter(has_text="Save contract")
        tap(card, "Check now")
        expect(tab.locator("#dotPrompt")).to_have_value(
            re.compile("api:save.py")
        )
        tap(tab, "Mark seen")
        expect(card).to_contain_text("Seen")
        tap(card, "Pause")
        expect(card).to_contain_text("Paused")
        tab.reload()
        expect(card).to_contain_text("Paused")
        tap(card, "Resume watch")
        tap(card, "Edit")
        tab.fill('[name="path"]', "client:*")
        tap(tab, "Save watch")
        expect(card).to_contain_text("Watching")
        tab.set_viewport_size(dict(width=390, height=844))
        assert tab.evaluate("document.documentElement.scrollWidth<=innerWidth")
        tab.once("dialog", lambda d: d.accept())
        tap(card, "Remove")
        expect(card).to_have_count(0)
        assert not errors, errors
    b.close()
print(
    "Custom dot preview, creation, prompt, acknowledgement, editing and removal passed"
)

# A change while the draft is open must invalidate the download as well as the next PR.
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    project=Path(tmp)/"api"
    project.mkdir()
    tracked=project/"save.py"
    tracked.write_text("status=412\n")
    for args in (["init","-q"],["add","."],["commit","-qm","Base"]):
        subprocess.run(["git","-c","user.name=Test","-c","user.email=test@example.invalid",*args],cwd=project,check=True)
    flags=["--feature","T-11","--repo","api",str(project),"HEAD"]
    subprocess.run([sys.executable,"-I",scripts/"desk.py","--home",tmp,*flags,"--verify","Conflict","--",sys.executable,"-c","from save import status; assert status==412"],cwd=project,check=True,capture_output=True)
    with serve(tmp,"desk.py",*flags,"--dashboard","--no-browser") as url:
        browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        tab=browser.new_page()
        tab.set_default_timeout(6000)
        tab.goto(url)
        tap(tab,"Ship")
        tap(tab,"Review for PR")
        preview=tab.locator(".flowDialog")
        expect(preview).to_contain_text("Local run · Conflict")
        tracked.write_text("status=200\n")
        tap(tab,"Download Markdown ↓")
        expect(preview).to_contain_text("Evidence changed")
        tap(tab,"Close")
        tap(tab,"Review for PR")
        expect(preview).to_contain_text("Re-run on current code · Conflict")
        expect(preview).not_to_contain_text("Local run · Conflict")
        browser.close()
print("Stale PR download blocked. Reopened draft requests a new run.")
