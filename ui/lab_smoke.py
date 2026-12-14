"""Exercise the local lab with synthetic study choices and a simulated local model."""

from contextlib import contextmanager
import json, os, runpy, subprocess, sys, tempfile, threading, time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
scripts = root / "plugins/pied-piper/skills/team-desk/scripts"
lab = runpy.run_path(str(scripts / "lab.py"))
study = root / "examples/research/first-action.json"


def run(*args, name="lab", code=0):
    r = subprocess.run(
        [sys.executable, "-I", scripts / (name + ".py"), *args],
        text=True,
        capture_output=True,
        timeout=75,
    )
    assert r.returncode == code, (r.stderr, r.stdout)
    return r.stdout


@contextmanager
def simulated(page):
    ai = lab["assistant"]

    def generate(context, model, names):
        if context["draft"] == "slow":
            time.sleep(1)
        return [{"kind": "Comment", "text": "Response for " + context["draft"]}]

    ai["server"].__globals__["generate"] = generate
    server, url = ai["server"](page, "test", [])
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield url
    finally:
        server.shutdown()
        server.server_close()


with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    folder = Path(tmp)
    out = folder / "board.html"
    form = folder / "study.html"
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    components = folder / "components"
    components.mkdir()
    (components / "ResultCard.tsx").write_text("SECRET_COMPONENT_BODY")
    run(
        "canvas",
        "--out",
        out,
        "--handoff",
        root / "examples/handoff/handoff.json",
        "--components",
        components,
        "--suggestions",
        root / "examples/research/ideas.json",
        "--audit",
    )
    assert "SECRET_COMPONENT_BODY" not in out.read_text()
    run("study", "--study", study, "--out", form, "--audit")
    tab = browser.new_page(offline=True, viewport={"width": 1380, "height": 850})
    tab.set_default_timeout(4500)
    errors = []
    tab.on("pageerror", lambda e: errors.append(str(e)))
    blank = folder / "empty.html"
    run("canvas", "--out", blank, "--audit")
    tab.goto(blank.as_uri())
    expect(tab.locator("#empty")).to_be_visible()
    assert tab.locator(".hero").evaluate("img=>img.naturalWidth>0 && img.src===document.querySelector('.piper').src")
    tab.evaluate("Promise.all(document.getAnimations().map(a=>a.finished))")
    if os.getenv("PP_SCREEN"):
        tab.screenshot(path=os.environ["PP_SCREEN"] + "/canvas-start.png")
    expect(tab.locator("#results")).to_be_hidden()
    expect(tab.locator("#editor")).to_be_hidden()
    tab.locator("#area").click(position={"x": 455, "y": 323})
    expect(tab.locator("#draft")).to_be_focused()
    tab.fill("#draft","Place me here")
    tab.click("#add")
    tab.locator("#area").click(position={"x": 455, "y": 323})
    expect(tab.locator("#draft")).to_have_value("Place me here")
    tab.click("#branch")
    tab.fill("#draft","Try a branch")
    tab.click("#add")
    expect(tab.locator("#list option")).to_have_count(3)
    tab.click("#undo")
    tab.click("#undo")
    tab.locator('[data-kind="Question"]').drag_to(tab.locator("#area"),target_position={"x":700,"y":310})
    expect(tab.locator("#kind")).to_have_value("Question")
    tab.click("#new")
    tab.click("#start")
    expect(tab.locator("#results")).to_be_visible()
    tab.press("#draft", "Escape")
    expect(tab.locator("#results")).to_be_hidden()
    expect(tab.locator("#draft")).to_be_focused()
    tab.fill("#draft", "Where do we start?")
    tab.press("#draft", "Control+Enter")
    expect(tab.locator("#empty")).to_be_hidden()
    tab.click("#undo")
    expect(tab.locator("#empty")).to_be_visible()
    tab.emulate_media(reduced_motion="reduce")
    tab.locator(".seed.left").click()
    expect(tab.locator("#list option").last).to_contain_text("AI · Idea")
    tab.click("#undo")
    assert tab.evaluate("document.getAnimations().length") == 0
    tab.on("dialog", lambda dialog: dialog.accept())
    tab.goto(out.as_uri())
    expect(tab.locator("#empty")).to_be_hidden()
    expect(tab.locator("#live")).to_be_hidden()
    tab.locator("#menu summary").first.click()
    tab.select_option("#list", index=1)
    tab.fill("#draft", "chart")
    expect(tab.locator("#choices")).to_contain_text("AI ·")
    tab.press("#draft", "ArrowDown")
    tab.press("#draft", "Enter")
    expect(tab.locator("#list option").last).to_contain_text("AI ·")
    tab.locator("#menu summary").first.click()
    tab.select_option("#list", index=6)
    tab.fill("#draft", "Check a delayed chart with a screen reader.")
    tab.click("#edit")
    tab.click('[data-kind="Component"]')
    tab.select_option("#starters select", "ResultCard")
    expect(tab.locator("#draft")).to_have_value("ResultCard")
    tab.fill("#draft", "result")
    expect(tab.locator("#choices")).to_contain_text("Library · Component")
    tab.locator("#choices button").first.click()
    if os.getenv("PP_SCREEN"):
        tab.screenshot(path=os.environ["PP_SCREEN"] + "/canvas.png")
    with tab.expect_download() as saved:
        tab.click("#save")
    board = folder / "board.json"
    saved.value.save_as(board)
    cards = json.loads(board.read_text())["cards"]
    assert (
        cards[-2]["ai"]
        and cards[-2]["edited"]
        and cards[-2]["parent"] == cards[0]["id"]
    )
    assert cards[-1]["text"] == "ResultCard" and not cards[-1]["ai"]
    tab.reload()
    tab.set_input_files("#file", board)
    expect(tab.locator("#list")).to_contain_text("AI ·")
    with tab.expect_download() as image:
        tab.click("#png")
    assert image.value.path().read_bytes().startswith(b"\x89PNG")
    if os.getenv("PP_SCREEN"):
        flow = folder / "flow.html"
        (components / "VarianceChart.tsx").touch()
        run("canvas", "--title", "What if the chart arrives late?", "--out", flow,
            "--components", components, "--suggestions", root / "examples/research/ideas.json")
        tab.goto(flow.as_uri())
        tab.click('[data-kind="Question"]')
        tab.fill("#draft", "How do we show results in the right order?")
        tab.click("#add")
        tab.locator("#menu summary").first.click()
        tab.select_option("#list", index=1)
        tab.fill("#draft", "summary")
        tab.locator("#choices button").first.click()
        tab.locator("#menu summary").first.click()
        tab.select_option("#list", index=1)
        tab.click("#branch")
        tab.fill("#draft", "preliminary")
        tab.locator("#choices button").first.click()
        tab.locator("#menu summary").first.click()
        tab.select_option("#list", index=2)
        tab.fill("#draft", "VarianceChart")
        tab.locator("#choices button").first.click()
        tab.locator("#menu summary").first.click()
        tab.select_option("#list", index=3)
        tab.click("#branch")
        tab.select_option("#kind", "Decision")
        tab.fill("#draft", "")
        tab.fill("#draft", "Test the wording with finance users.")
        tab.click("#add")
        expect(tab.locator("#message")).to_be_empty()
        tab.screenshot(path=os.environ["PP_SCREEN"] + "/canvas-branches.png")
        tab.locator("#menu summary").first.click()
        tab.select_option("#list", index=2)
        tab.click("#branch")
        tab.fill("#draft", "chart")
        tab.press("#draft", "ArrowDown")
        tab.screenshot(path=os.environ["PP_SCREEN"] + "/canvas-editor.png")
    tab.goto(form.as_uri())
    tab.click("#start")
    for i in range(2):
        if os.getenv("PP_SCREEN") and i == 0:
            tab.wait_for_selector("button.jspsych-btn")
            tab.screenshot(path=os.environ["PP_SCREEN"] + "/study.png")
        tab.get_by_role("button", name="Keep as draft").or_(
            tab.get_by_role("button", name="Save a copy")
        ).click()
        tab.locator("input[value='4']").check()
        tab.click("input[type=submit]")
    with tab.expect_download() as answers:
        tab.click("#download")
    result = folder / "session.json"
    answers.value.save_as(result)
    run("create", "TEST", "--text", "Which action?", "--home", folder, name="ux")
    report = run(
        "results", "--study", study, "--home", folder, "--room", "TEST", result
    )
    assert report.count("1/1 target") == 2 and "confidence 5/5" in report
    assert "jsPsych" in run("show", "TEST", "--home", folder, name="ux")
    run("results", "--study", study, result, result, code=2)
    tab.close()
    with simulated(out.read_text()) as url:
        tab = browser.new_page()
        tab.set_default_timeout(5000)
        tab.goto(url)
        assert tab.request.post(url.split("#")[0] + "ideas", data={}).status == 403
        tab.keyboard.press("n")
        tab.fill("#draft", "slow")
        with tab.expect_request("**/ideas"):
            tab.check("#live")
        tab.fill("#draft", "fresh")
        expect(tab.locator("#choices")).to_contain_text(
            "AI · CommentResponse for fresh"
        )
        expect(tab.locator("#choices")).not_to_contain_text("Response for slow")
        assert tab.locator("#list option").count() == 6
        tab.locator("#choices button").first.click()
        expect(tab.locator("#list option").last).to_contain_text("AI · Comment")
        tab.keyboard.press("n")
        tab.uncheck("#live")
        tab.close()
    browser.close()
    assert not errors, errors
    print(
        "Canvas, provenance, offline study, accessibility, room import and simulated live typeahead passed"
    )
