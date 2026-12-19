"""Pair two actual encrypted Spaces through their browser interfaces on loopback."""

import os
from pathlib import Path
import secrets
import socket
from contextlib import contextmanager
import tempfile
import sys
import pexpect
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
lab = root / "plugins/pied-piper/skills/team-desk/scripts/lab.py"
errors = []


@contextmanager
def start(name, mode, port, home, password):
    proc = pexpect.spawn(
        os.environ.get("SECURE_PYTHON", sys.executable),
        [
            "-I",
            str(lab),
            "canvas",
            "--secure",
            "--space",
            "--feature",
            "JIRA-203",
            "--name",
            name,
            "--unlock",
            "passphrase",
            "--home",
            str(home),
            "--direct",
            mode,
            "127.0.0.1",
            "127.0.0.1",
            port,
        ],
        encoding="utf-8",
        timeout=12,
    )
    try:
        proc.expect_exact("Local vault passphrase: ")
        proc.sendline(password)
        if proc.expect(["Confirm passphrase: ", "Private space"]) == 0:
            proc.sendline(password)
        proc.expect(r"http://127.0.0.1:\d+/#[-a-zA-Z0-9_]+")
        yield proc.match.group(0)
    finally:
        proc.terminate(force=True)


def tap(t, label):
    t.get_by_role("button", name=label, exact=True).first.click()


def open_space(browser, url):
    tab = browser.new_page(
        viewport=dict(width=1380, height=870),
        color_scheme="dark",
        reduced_motion="reduce",
    )
    tab.on("pageerror", lambda e: errors.append(str(e)))
    tab.on(
        "request",
        lambda r: (
            errors.append("external URL")
            if not r.url.startswith("http://127.0.0.1:")
            else None
        ),
    )
    tab.set_default_timeout(6000)
    tab.goto(url)
    tap(tab, "Open Space")
    expect(tab.locator("#spacePanel")).to_be_visible()
    return tab


def note(t, text):
    t.fill("#say", text)
    t.press("#say", "Enter")
    expect(t.locator("#thread")).to_contain_text(text)


def shot(t, name):
    if os.getenv("PP_SCREEN"):
        t.screenshot(path=str(Path(os.environ["PP_SCREEN"]) / (name + ".png")))


with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
    password = secrets.token_hex(24)
    home = Path(tmp)
    with start("Aman", "listen", port, home / "A", password) as one, start(
        "Maya", "connect", port, home / "B", password
    ) as two:
        left = open_space(b, one)
        right = open_space(b, two)
        note(left, "Private before pairing")
        expect(left.locator("#thread")).to_contain_text("Only you")
        note(left, "Keep both drafts after a rejected save.")
        article = left.locator("#thread article").last
        article.hover()
        article.locator(".pinKind").select_option("Decision")
        article.locator("button").click()
        expect(left.locator("#artifactCount")).to_have_text("1")
        left.fill("#say", "Personal draft")
        assert left.input_value("#say") == "Personal draft"
        for tab in (left, right):
            tap(tab, "Devices")
        tap(left, "Invite teammate")
        tap(right, "Accept invitation")
        right.get_by_label("Paste invitation").fill(
            left.get_by_label("Pairing text").input_value()
        )
        tap(right, "Create reply")
        left.get_by_label("Paste their reply").fill(
            right.get_by_label("Pairing text").input_value()
        )
        tap(left, "Compare codes")
        assert (
            left.locator(".matchCode").inner_text()
            == right.locator(".matchCode").inner_text()
        )
        for tab in (left, right):
            tab.locator(".checkCard input").check()
            tap(tab, "Confirm device")
            expect(tab.locator(".peerCard")).to_be_visible()
        tap(left, "Send update")
        left.locator(".pickCards input").check()
        with left.expect_download() as dl:
            tap(left, "Download encrypted update")
        wire = dl.value.path().read_bytes()
        assert b"Keep both" not in wire
        tap(right, "Open update")
        right.get_by_label("Encrypted update").set_input_files(dl.value.path())
        tap(right, "Review update")
        expect(right.locator(".pickCards")).to_contain_text("Keep both")
        tap(right, "Apply update")
        expect(right.locator("#artifactCount")).to_have_text("1")
        for tab in (left, right):
            tap(tab, "Go live")
            tap(tab, "Start live sharing")
            expect(tab.locator(".devices")).to_contain_text("Stop live sharing")
            tab.keyboard.press("Escape")
        for tab in (left, right):
            expect(tab.locator("#spaceStatus")).to_contain_text("Live ·", timeout=12000)
        left.once("dialog", lambda d: d.dismiss())
        left.press("#say", "Enter")
        assert left.input_value("#say") == "Personal draft"
        left.fill("#say", "")
        note(right, "Which title should we show first?")
        expect(left.locator("#thread")).to_contain_text("Which title")
        expect(right.locator("#thread")).not_to_contain_text("Private before pairing")
        note(left, "Show both. Keep the draft until the author chooses.")
        expect(right.locator("#thread")).to_contain_text("Show both")
        expect(right.locator("#thread")).not_to_contain_text("Personal draft")
        expect(right.locator("#thread")).to_contain_text("Live with Aman")
        right.mouse.move(0, 0)
        shot(right, "secure")
        tap(right, "Devices")
        right.set_viewport_size(dict(width=390, height=844))
        assert right.evaluate("document.documentElement.scrollWidth<=innerWidth")
        right.once("dialog", lambda d: d.accept())
        tap(right, "Revoke")
        expect(right.locator(".devices")).to_contain_text("Device removed")
        expect(left.locator("#spaceStatus")).to_contain_text("Offline", timeout=12000)
        left.close()
        right.close()
    assert not list(home.rglob("desk.sqlite"))
    assert all(b"Private before" not in f.read_bytes() for f in home.rglob("*.sqlite"))
    with start("Aman", "listen", port, home / "A", password) as again:
        tab = open_space(b, again)
        expect(tab.locator("#thread")).to_contain_text("Show both")
        expect(tab.locator("#spaceStatus")).to_contain_text("Offline")
        tap(tab, "Devices")
        tap(tab, "Hand off to Team Desk")
        tab.locator(".pickCards input").first.check()
        tap(tab, "Preview local copy")
        assert not list(home.rglob("desk.sqlite"))
        expect(tab.get_by_role("button", name="Copy to Team Desk")).to_be_disabled()
        tab.locator(".checkCard input").check()
        tap(tab, "Copy to Team Desk")
        expect(tab.locator(".devices")).to_contain_text("1 new items copied")
        raw = (home / "A" / "desk.sqlite").read_bytes()
        assert (
            b"Keep both drafts" in raw
            and b"Private before" not in raw
            and b"Which title" not in raw
        )
    b.close()
    assert not errors, errors
print(
    "Pairing, selective exchange, live chat, local storage, restart and revocation passed"
)
