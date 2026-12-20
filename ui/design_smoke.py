"""Test the public demo's interaction paths without connecting to a live team."""

import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

url = (Path(sys.argv[1]).resolve() / "canvas.html").as_uri()
errors = []
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = browser.new_page(
        viewport=dict(width=1440, height=900), reduced_motion="reduce"
    )
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(4000)
    page.goto(url + "?space=demo")
    page.click("#startCanvas")
    split = page.locator("#splitGrip")
    width = split.get_attribute("aria-valuenow")
    split.press("ArrowLeft")
    expect(split).not_to_have_attribute("aria-valuenow", width)
    cards = page.locator("#list option:not(:first-child)")
    n = cards.count()
    msg = page.locator("#thread article").first
    msg.hover()
    msg.locator(".dragMessage").drag_to(
        page.locator("#area"), target_position=dict(x=200, y=180)
    )
    expect(cards).to_have_count(n + 1)
    expect(cards.last).to_contain_text("What if")

    def excerpt(action):
        page.locator("#thread .ai .richMessage").first.evaluate("""p=>{
            const r=document.createRange();
            r.selectNodeContents(p);
            getSelection().removeAllRanges();
            getSelection().addRange(r);
            p.dispatchEvent(new Event('pointerup',{bubbles:true}));
        }""")
        page.click("[data-excerpt=" + action + "]")

    excerpt("reply")
    expect(page.locator("#quote")).to_contain_text("Piper")
    page.fill("#say", "Can we test it?")
    page.click("#sendLine")
    expect(page.locator("#thread article").last).to_contain_text("Can we test it?")
    excerpt("Decision")
    expect(page.locator("#draftMark")).to_have_text("AI")
    page.click("#add")
    expect(cards.last).to_contain_text("AI")
    page.goto(url)
    page.click("#deck [data-kind=Idea]")
    page.press("#draft", "ArrowDown")
    expect(page.locator("#candidate")).to_be_visible()
    page.press("#draft", "Escape")
    expect(page.locator("#candidate")).to_be_hidden()
    page.click("#new")
    for kind, text in [
        ("Question", "Why?"),
        ("API", "GET /document\n200 OK"),
        ("Text", "Plan B"),
        ("Decision", "Keep draft"),
    ]:
        page.click("#deck [data-kind=" + kind + "]")
        page.fill("#draft", text)
        page.press("#draft", "Control+Enter")
    expect(cards).to_have_count(4)
    expect(page.locator("#overviewMap button")).to_have_count(4)
    page.click("#undo")
    expect(cards).to_have_count(3)
    page.click("#redo")
    expect(cards).to_have_count(4)
    page.click("#present")
    page.keyboard.press("ArrowRight")
    expect(page.locator(".studioPanel")).to_contain_text("Card 2 of 4")
    page.keyboard.press("Escape")
    for tool in ("compare", "sequence", "versions"):
        page.click("#menu summary")
        page.click("#" + tool)
        if tool == "compare":
            expect(page.locator(".branches article")).to_have_count(4)
        elif tool == "sequence":
            expect(page.locator(".apiSteps")).to_contain_text("Response")
        else:
            page.locator(".studioPanel input").press("ArrowLeft")
            page.get_by_text("Restore this revision").click()
            expect(cards).to_have_count(3)
            page.click("#undo")
            expect(cards).to_have_count(4)
            break
        page.keyboard.press("Escape")
    assert not errors, errors
    browser.close()
