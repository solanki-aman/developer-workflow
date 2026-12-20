"""Carry a single feature from private thinking into a release review."""

import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
script = root / "plugins/pied-piper/skills/team-desk/scripts/desk.py"
desk = runpy.run_path(str(script))
site = Path(sys.argv[1]).resolve()
errors = []


def capture(tab, name):
    if os.getenv("PP_SCREEN"):
        tab.screenshot(path=str(Path(os.environ["PP_SCREEN"]) / (name + ".png")))


def button(tab, label):
    return tab.get_by_role("button", name=label, exact=True).first


with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = b.new_page(viewport=dict(width=1440, height=900), color_scheme="dark", reduced_motion="reduce")
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(7000)
    page.goto((site / "canvas.html").as_uri() + "?space=demo")
    page.click("#quiet")
    page.fill("#privateNotes", "PRIVATE-SENTINEL")
    expect(page.locator("#handoffQuestion")).to_have_value("")
    page.fill("#handoffQuestion", "Wait for approval before retrying")
    button(page, "Draft in chat").click()
    expect(page.locator("#thread")).not_to_contain_text("Wait for approval")
    page.click("#sendLine")
    message = page.locator("#thread article").last
    message.hover()
    message.locator(".pinKind").select_option("Decision")
    message.locator("button[data-message-id]").click()
    page.click('#rail [data-view=run]')
    first, second = page.locator(".tabsDemo form > button").all()
    first.click()
    page.fill("#draftTab1", "Leo original")
    second.click()
    second.click()
    expect(page.locator(".compareBox:visible")).to_contain_text("Leo original")
    page.mouse.move(10,890)
    if os.getenv("PP_SCREEN"):
        expect(page.locator("#message")).to_be_hidden()
    capture(page, "space")
    page.click("#rail [data-view=canvas]")
    capture(page, "space-canvas")
    page.click("#rail [data-view=run]")
    page.fill("#draftTab0", "Later save")
    first.click()
    second.click()
    expect(page.locator("#draftTab1")).to_have_value("Leo original")
    expect(page.locator(".compareBox:visible")).to_contain_text("Later save")
    capture(page, "compare")
    second.click()
    expect(page.locator("#draftTab1")).to_have_value("Later save")
    expect(page.locator("#copies")).to_contain_text("Leo original")
    page.click("#probeRetry")
    expect(page.locator("#probeResult")).to_contain_text("overwritten")
    page.click("#reviewResults")
    page.locator(".cardTool").last.click()
    page.fill('[aria-label="Action"]', "Test mobile recovery")
    page.select_option('[aria-label="Result"]', "pass")
    expect(button(page, "Save shared action")).to_be_disabled()
    page.fill('[aria-label="Evidence"]', "Mobile run 42")
    button(page, "Save shared action").click()
    expect(page.locator("#artifacts")).to_contain_text("Mobile run 42")
    capture(page, "release")
    button(page, "Leadership brief").click()
    expect(page.locator(".flowDialog pre")).to_contain_text("Wait for approval")
    expect(page.locator(".flowDialog pre")).to_contain_text("overwritten")
    page.keyboard.press("Escape")
    with page.expect_download() as feature:
        page.click("#saveFeature")
    raw = feature.value.path().read_bytes()
    assert b"PRIVATE-SENTINEL" not in raw and b"Leo original" not in raw
    cards = json.loads(raw)["cards"]
    runpy.run_path(str(script.with_name("space.py")))["validate"](cards)
    assert any(c.get("result") == "fail" and "Simulation only" in c["text"] for c in cards)
    action = next(c for c in cards if c["text"] == "Test mobile recovery")
    assert action["result"] == "pass" and any(c["id"] == action["parent"] and c["kind"] == "Decision" for c in cards)
    page.set_viewport_size({"width": 390, "height": 844})
    capture(page, "mobile")
    page.click('.compact [data-view="files"]')
    capture(page, "mobile-summary")
    page.close()
    journal = desk["Journal"](Path(tmp)/"test.sqlite")
    desk["seed"](journal)
    w = desk["Workspace"](journal, "Aman", "JIRA-203", [], desk["ChannelClient"](None), True)
    http, url = desk["server"](w)
    threading.Thread(target=http.serve_forever,daemon=True).start()
    try:
        t = b.new_page(viewport=dict(width=1400,height=940), color_scheme="dark")
        t.set_default_timeout(6000)
        t.on("pageerror",lambda e: errors.append(str(e)))
        t.goto(url)
        button(t,"Review").click()
        button(t,"Replay case").click()
        button(t,"Run silent retry").click()
        expect(t.locator(".flowDialog")).to_contain_text("overwritten")
        t.keyboard.press("Escape")
        button(t,"Think aloud").click()
        t.fill("#privateNotes","PRIVATE-SENTINEL")
        t.fill("#handoffQuestion","Confirm the deployment sequence?")
        button(t,"Draft a local question").click()
        t.click("#submit")
        expect(t.locator("#modal")).not_to_be_visible()
        capture(t,"review")
        button(t,"Ship").click()
        t.once("dialog",lambda dialog:dialog.accept())
        t.set_input_files("#receiveBoard",dict(name="feature.json",mimeType="application/json",buffer=raw))
        expect(t.locator("#content")).to_contain_text("Wait for approval")
        capture(t,"ship")
        button(t,"Review for PR").click()
        with t.expect_download() as notes:
            button(t,"Download Markdown ↓").click()
        text=notes.value.path().read_text()
        for label in ["Verified","Failed","Untested","Wait for approval","Mobile run 42","Confirm the deployment sequence","overwritten"]:
            assert label in text, label
        assert "PRIVATE-SENTINEL" not in text+str(journal.events())
        assert not errors, errors
    finally:
        http.shutdown()
        http.server_close()
    b.close()
print("Private thinking, pins, guarded recovery, checks, evidence and release handoff passed")
