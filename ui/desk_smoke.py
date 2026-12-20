"""Browser integration test for the packaged Team Desk."""

import os, runpy, tempfile, threading
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
desk = runpy.run_path(str(root / "plugins/pied-piper/skills/team-desk/scripts/desk.py"))
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
    journal = desk["Journal"](Path(tmp) / "demo.sqlite")
    desk["seed"](journal)
    w = desk["Workspace"](journal, "Aman", "JIRA-203", [], desk["ChannelClient"](None), True)
    http, url = desk["server"](w)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    b = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(4000)
    page.goto(url)

    def click(s):
        page.get_by_role("button", name=s, exact=True).first.click()

    def field(key, text):
        page.locator('[name="' + key + '"]').fill(text)

    def submit():
        page.locator("#submit").click()
        expect(page.locator("dialog")).not_to_be_visible()

    page.click('[data-mode=dark]')
    expect(page.locator('html')).to_have_attribute('data-theme','dark')
    if os.getenv("PP_SCREEN"):
        page.mouse.move(0, 0)
        page.screenshot(path=str(Path(os.environ["PP_SCREEN"]) / "pulse.png"))
    click("Resolve")
    field("text", "Keep the draft")
    submit()
    expect(
        page.get_by_text("Should the editor retry a rejected save?", exact=True)
    ).to_have_count(0)
    click("Spaces")
    click("Arena")
    click("Discuss")
    field("text", "private sentinel")
    submit()
    expect(page.get_by_text("private sentinel")).to_be_visible()
    click("Choose")
    field("reason", "Preserves edits")
    submit()
    expect(page.get_by_text("Selected", exact=True)).to_be_visible()
    page.reload()
    expect(page.get_by_text("Selected", exact=True)).to_be_visible()
    click("Library")
    click("Replay")
    expect(page.get_by_text("private sentinel")).to_have_count(0)
    expect(page.get_by_text("Preserves edits")).to_be_visible()
    click("Memory")
    page.locator("#filter").fill("JIRA-205")
    expect(page.locator("#history .row:visible")).to_have_count(2)
    page.keyboard.press("Control+k")
    page.fill("#query", "record a decision")
    page.press("#query", "ArrowDown")
    expect(page.locator("#results .cursor")).to_have_count(1)
    page.keyboard.press("Enter")
    field("text", "<img src=x onerror=alert(1)>")
    field("reason", "Test markup escaping")
    submit()
    click("Replay")
    expect(page.get_by_text("<img src=x onerror=alert(1)>", exact=True)).to_be_visible()
    assert not page.locator("#history img").count()
    click("Review")
    expect(page.get_by_text("3 findings to review")).to_be_visible()
    click("Roast my PR")
    expect(
        page.get_by_text("Your performance budget", exact=False).first
    ).to_be_visible()
    click("Rate")
    field("reason", "A real extra network call")
    submit()
    click("Update rating")
    page.select_option("[name=outcome]", "incorrect")
    field("reason", "The workload changed")
    submit()
    click("Playground")
    page.select_option("#policy", "retry")
    click("Replay save")
    expect(page.locator("#outcome")).to_contain_text("Lost update")
    click("Replay fixture")
    expect(page.locator("#fixtureResult")).to_contain_text("200")
    page.fill("#fixtureRequest", "{}")
    click("Replay fixture")
    expect(page.locator("#fixtureResult")).to_contain_text("No fixture matches")
    click("Home")
    click("Coach")
    click("Report a miss")
    field("text", "Missed a retry")
    field("topic", "contract")
    field("evidence", "Ticket 42")
    submit()
    click("Propose a rule")
    field("text", "Add a retry check")
    field("reason", "Prevent overwrites")
    submit()
    click("Review proposal")
    page.select_option("[name=outcome]", "approved")
    field("reason", "Evidence confirmed")
    submit()
    expect(page.locator("#content").get_by_text("approved", exact=True)).to_be_visible()
    click("Enable Silicon Valley mode")
    submit()
    click("Save checkpoint")
    field("text", "Tested the retry")
    field("nextStep", "Measure stale saves")
    submit()
    page.reload()
    expect(page.get_by_text("Measure stale saves")).to_be_visible()
    expect(page.get_by_text("Disable Silicon Valley mode")).to_be_visible()
    click("Brief")
    expect(page.get_by_text("Measure stale saves")).to_be_visible()
    page.set_viewport_size({"width": 390, "height": 844})
    for name in [
        "Brief",
        "Spaces","Arena",
        "Review","Diff",
        "Library","Memory",
        "Replay",
        "Incubator","Settings","Outcomes",
        "Home","Coach",
        "Review","Playground",
        "Review",
    ]:
        page.locator("nav").get_by_text(name, exact=True).click()
        assert page.evaluate("document.body.scrollWidth<=innerWidth"), name
    assert not errors, errors
    b.close()
    http.shutdown()
    http.server_close()
    print("Team Desk browser checks passed.")
