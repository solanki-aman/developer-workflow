"""Optional browser smoke test. Uses Playwright with Chromium."""

from pathlib import Path
import os
import tempfile
from playwright.sync_api import sync_playwright

with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
    browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = browser.new_page(viewport={"width": 1440, "height": 810})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(Path(__file__).with_name("index.html").resolve().as_uri())
    page.click("#card2")
    page.click("#think")
    page.fill("#explain", "private sentinel")
    page.click("#shareNote")
    assert page.input_value("#share") == ""
    page.fill("#share", "Can you try the two-tab case?")
    with page.expect_download() as download:
        page.click("#export")
    target = Path(tmp) / "handoff.md"
    download.value.save_as(target)
    assert "private sentinel" not in target.read_text()
    assert "two-tab" in target.read_text()
    page.reload()
    page.click("nav button:nth-child(3)")
    assert page.input_value("#explain") == ""
    assert "private sentinel" not in page.evaluate("JSON.stringify(localStorage)")
    page.click("nav button:nth-child(4)")
    for i in range(4):
        page.fill("#answer", f"Opinion {i}")
        if i == 3:
            page.select_option("#verdict", label="Revise my choice")
        page.click("#next")
    page.click("#prepare")
    assert "Opinion 3" in page.input_value("#share")
    assert "Opinion 0" not in page.input_value("#share")
    page.keyboard.press("Escape")
    page.click("nav button:nth-child(1)")
    page.click("#card2")
    page.select_option("#stage", "3")
    page.click("#edit .btn")
    page.reload()
    assert page.locator(".lane:last-child .card").count() == 3
    page.set_viewport_size({"width": 390, "height": 844})
    for i in range(1, 5):
        page.click(f"nav button:nth-child({i})")
        assert page.evaluate("document.body.scrollWidth <= innerWidth")
    browser.close()
    assert not errors, errors
    print("Board, private notes, handoff, debate and mobile layout passed.")
