"""Collect local evidence for a design review. No publishing or automatic score."""

import os, argparse, json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

weights = {
    "Hierarchy": 15,
    "Interaction": 15,
    "Density": 10,
    "Typography": 10,
    "Consistency": 10,
    "Accessibility": 10,
    "Performance": 10,
    "Originality": 10,
    "Motion": 5,
    "Copy": 5,
}


def probe(browser, url, out, width, scheme):
    name = f"{width}-{scheme}"
    context = browser.new_context(
        viewport={"width": width, "height": 900 if width > 500 else 844},
        color_scheme=scheme,
        reduced_motion="reduce" if width < 500 else "no-preference",
        service_workers="block",
    )
    page = context.new_page()
    result = {"view": name, "page_errors": 0, "blocked_requests": 0, "axe": None}

    def count_error(error):
        result["page_errors"] += 1

    page.on("pageerror", count_error)

    def route_request(route):
        target = urlsplit(route.request.url)
        if (target.scheme, target.netloc) == (url.scheme, url.netloc):
            return route.continue_()
        result["blocked_requests"] += 1
        route.abort()

    context.route("**/*", route_request)
    response = page.goto(url.geturl(), timeout=20000)
    if not response or not response.ok:
        raise RuntimeError("Local preview failed to load")
    page.evaluate("document.fonts.ready")
    page.screenshot(path=out / (name + ".png"), animations="disabled")
    result.update(page.evaluate("""() => {
        const nav=performance.getEntriesByType('navigation')[0];
        return {overflow_px: Math.max(0,document.documentElement.scrollWidth-innerWidth),
          load_ms: Math.round(nav.loadEventEnd-nav.startTime),
          reduced_motion:matchMedia('(prefers-reduced-motion: reduce)').matches};
    }"""))
    result["unnamed_buttons"] = page.get_by_role("button", name="", exact=True).count()
    if os.getenv("AXE"):
        page.add_script_tag(path=os.environ["AXE"])
        result["axe"] = page.evaluate(
            """async()=> (await axe.run()).violations.map(v=>({
          id:v.id,impact:v.impact,targets:v.nodes.map(n=>n.target)}))"""
        )
    page.keyboard.press("Tab")
    result["first_focus"] = page.evaluate("document.activeElement.tagName")
    context.close()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    url = urlsplit(args.url)
    if (
        url.scheme not in ("http", "https")
        or url.hostname not in ("localhost", "127.0.0.1", "::1")
        or url.username is not None
    ):
        parser.error("Use a trusted loopback preview URL without credentials")
    args.out.mkdir(parents=True, exist_ok=False, mode=0o700)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        results = [
            probe(browser, url, args.out, width, scheme)
            for width in (1440, 390)
            for scheme in ("light", "dark")
        ]
        browser.close()
    (args.out / "checks.json").write_text(json.dumps(results, indent=2) + "\n")
    lines = [
        "# Design review",
        "",
        "Review each capture alongside checks.json. Timings are single observations.",
        "",
        "| View | Overflow (px) | Unnamed buttons | Errors | Blocked requests | axe rules flagged | Load (ms) |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in results:
        count = "skipped" if row["axe"] is None else len(row["axe"])
        lines.append(
            "| [{view}]({view}.png) | {overflow_px} | {unnamed_buttons} | {page_errors} | {blocked_requests} | ".format(
                **row
            )
            + f"{count} | {row['load_ms']} |"
        )
    lines += [
        "",
        "## Manual checks",
        "",
        "| Criterion | Maximum | Score | Evidence |",
        "|---|---|---|---|",
    ]
    lines += [f"| {key} | {value} | Pending | |" for key, value in weights.items()]
    lines += ["", "Decision pending a task walkthrough and review of blockers.", ""]
    (args.out / "review.md").write_text("\n".join(lines))
    print(args.out / "review.md")


if __name__ == "__main__":
    main()
