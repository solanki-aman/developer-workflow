"""Opt-in offline brainstorming and first-action studies."""

import base64
import argparse, hashlib, html, json, os, re, runpy, shutil, sqlite3, statistics, subprocess, sys, webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "lab"
tools = runpy.run_path(str(ROOT / "scripts/handoff.py"))
require = tools["require"]
load = tools["load"]
digest = lambda s: hashlib.sha256(s).hexdigest()
lock = digest((LAB / "package-lock.json").read_bytes())[:16]
cache = (
    Path(os.environ.get("PIPER_LAB_CACHE", Path.home() / ".pied-piper" / "tools"))
    / lock
)
modules = cache / "node_modules"


def setup():
    cache.mkdir(parents=True, exist_ok=True)
    for name in ("package.json", "package-lock.json"):
        shutil.copyfile(LAB / name, cache / name)
    subprocess.run(
        ["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund", "--omit=dev"],
        cwd=cache,
        check=True,
    )
    print("Optional research tools ready.")


def script(name):
    source = (modules / name).read_text()
    return re.sub(r"(?m)^//# sourceMappingURL=.*$", "", source)


def libraries(kind):
    if kind == "canvas":
        return [script("konva/konva.min.js")], (modules / "konva/LICENSE").read_text()
    scripts = [
        script(name + "/dist/index.browser.min.js")
        for name in (
            "jspsych",
            "@jspsych/plugin-html-button-response",
            "@jspsych/plugin-survey-likert",
        )
    ]
    license = (modules / "auto-bind/license").read_text()
    notice = (
        "jsPsych and plugins · Copyright (c) 2014-2022 Joshua R. de Leeuw\nseedrandom · Copyright 2019 David Bau.\nCopyright (C) 2010 by Johannes Baagøe <baagoe@baagoe.org>\n"
        + license
        + "\n"
        + (modules / "random-words/LICENSE").read_text()
    )
    return scripts, notice


def study(path):
    raw = load(path)
    tools["fields"](raw, ["task", "variants"])
    tools["line"](raw["task"])
    variants = tools["items"](raw["variants"])
    require(2 <= len(variants) <= 5, "Use 2–5 variants")
    names = set()
    for v in variants:
        tools["fields"](v, ["id", "screen", "actions", "target"])
        for k in ("id", "screen"):
            tools["line"](v[k])
        require(
            re.fullmatch(r"[A-Za-z0-9_-]{1,36}", v["id"]) and v["id"] not in names,
            "Use distinct variant keys",
        )
        names.add(v["id"])
        actions = tools["items"](v["actions"])
        for label in actions:
            tools["line"](label)
        require(
            2 <= len(actions) <= 6
            and len(set(actions)) == len(actions)
            and v["target"] in actions,
            "Use unique actions including the target",
        )
    return raw, digest(json.dumps(raw, sort_keys=True).encode())[:24]


def results(args):
    spec, key = study(args.study)
    variants = spec["variants"]
    scores = [[] for _ in variants]
    sessions = set()
    for path in args.files:
        data = load(path)
        tools["fields"](data, ["study", "session", "answers"])
        require(data["study"] == key, "Study revision mismatch")
        sid = data["session"]
        require(
            isinstance(sid, str)
            and re.fullmatch("[a-f0-9]{32}", sid)
            and sid not in sessions,
            "Invalid or duplicate session",
        )
        sessions.add(sid)
        entries = tools["items"](data["answers"])
        seen = set()
        for row in entries:
            tools["fields"](row, ["index", "action", "ms", "confidence"])
            i, a, ms, c = (row[k] for k in ("index", "action", "ms", "confidence"))
            require(
                all(type(n) == int for n in (i, a, ms, c))
                and 0 <= i < len(variants)
                and i not in seen
                and 0 <= ms <= 86400000
                and 1 <= c <= 5,
                "Invalid response",
            )
            seen.add(i)
            v = variants[i]
            require(0 <= a <= len(v["actions"]), "Invalid action")
            scores[i].append(
                (
                    a < len(v["actions"]) and v["actions"][a] == v["target"],
                    ms,
                    c,
                    a == len(v["actions"]),
                )
            )
        require(len(seen) == len(variants), "Incomplete session")
    lines = [f"First action · {key} · {len(sessions)} sessions"]
    for v, rows in zip(variants, scores):
        hit, ms, confidence, skipped = zip(*rows)
        lines.append(
            f'{v["id"]} · {sum(hit)}/{len(rows)} target · {sum(skipped)} unsure · median {statistics.median(ms):g} ms · confidence {statistics.median(confidence):g}/5'
        )
    print("\n".join(lines))
    if args.room:
        require(re.fullmatch("[a-zA-Z0-9_-]{1,64}", args.room), "Invalid room")
        with sqlite3.connect(
            (args.home / "research.sqlite").resolve().as_uri() + "?mode=rw", uri=True
        ) as db:
            db.execute("BEGIN IMMEDIATE")
            require(
                db.execute(
                    "SELECT 1 FROM entries WHERE room=? AND kind='create'", (args.room,)
                ).fetchone(),
                "Unknown room",
            )
            summary = " | ".join(lines)
            require(
                not db.execute(
                    "SELECT 1 FROM entries WHERE room=? AND kind='study' AND body=?",
                    (args.room, summary),
                ).fetchone(),
                "Summary already recorded",
            )
            db.execute(
                "INSERT INTO entries VALUES (?,?,?,?)",
                (args.room, "study", "jsPsych", summary),
            )


assistant = runpy.run_path(str(ROOT / "scripts/assistant.py"))


def seed(args):
    names = set()
    title = args.title
    cards = []
    if args.handoff:
        data = tools["validate"](load(args.handoff))
        names.update(Path(c["path"]).stem for c in data["components"])
        title = data["feature"] + " · " + data["title"]
        cards = (
            [["Question", data["task"]]]
            + [["Question", q] for q in data["questions"][:3]]
            + [["API", a["operation"] + " · " + a["route"]] for a in data["api"][:4]]
        )
    if args.room:
        with sqlite3.connect(
            (args.home / "research.sqlite").resolve().as_uri() + "?mode=ro", uri=True
        ) as db:
            rows = db.execute(
                "SELECT kind,body FROM entries WHERE room=? AND kind IN ('create','option') ORDER BY rowid LIMIT 41",
                (args.room,),
            ).fetchall()
            require(rows and len(rows) <= 40, "Unknown room or too many options")
            cards.extend(
                [["Question" if k == "create" else "Idea", v] for k, v in rows]
            )
    if args.components:
        root = args.components.resolve(strict=True)
        require(
            root.is_dir() and root.name == "components",
            "Select the components directory",
        )
        names.update(
            f.stem if f.stem != "index" else f.parent.name
            for f in root.rglob("*")
            if f.suffix in (".tsx", ".jsx", ".svelte", ".vue")
            and f.is_file()
            and not f.is_symlink()
        )
    components = sorted(
        n for n in names if re.fullmatch("[A-Za-z][A-Za-z0-9_-]{1,70}", n)
    )[:1000]
    ideas = (
        assistant["suggestions"](load(args.suggestions), components)
        if args.suggestions
        else assistant["suggestions"](load(LAB / "starters.json"), components)
    )
    return {
        "title": title[:160],
        "cards": cards,
        "components": components,
        "suggestions": ideas,
    }


def audit(path, count):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise ValueError(
            "Install Python Playwright and Chromium to use --audit"
        ) from exc
    problems = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        for width in (375, 1280):
            tab = browser.new_page(
                viewport={"width": width, "height": 810}, offline=True
            )
            tab.set_default_timeout(6000)
            tab.goto(path.resolve().as_uri())
            tab.add_script_tag(path=str(modules / "axe-core/axe.min.js"))

            def check(step):
                found = tab.evaluate(
                    "async()=> (await axe.run()).violations.map(v=>[v.id,v.impact,v.nodes.map(n=>n.target)])"
                )
                problems.extend((width, step, f) for f in found)

            check("start")
            if count:
                tab.click("#start")
                for i in range(count):
                    first = tab.locator("button.jspsych-btn").first
                    first.wait_for()
                    check("choice " + str(i + 1))
                    first.click()
                    tab.locator("input[value='3']").check()
                    check("confidence")
                    tab.click("input[type=submit]")
                tab.wait_for_selector("#download")
                check("finish")
            else:
                tab.wait_for_selector("canvas")
            tab.close()
        browser.close()
    print(json.dumps({"axe": problems, "widths": [375, 1280]}))
    if problems:
        sys.exit(1)


def add_agent_panel(page):
    assets = ROOT / "assets"
    page = page.replace('<button type="button" id="askPiper"',
                        '<button type="button" id="privateAgent">My agent</button><button hidden type="button" id="askPiper"')
    page = page.replace("</head>", "<style>" + (assets/"agent.css").read_text() + "</style></head>", 1)
    panel = (assets/"agent.html").read_text()
    code = (assets/"agent.js").read_text()
    return page.replace("</body>", panel + "<script>" + code + "</script></body>")


def build(args, *, embedded=False):
    if args.action == "study":
        spec, key = study(args.study)
        data = {
            "task": spec["task"],
            "key": key,
            "variants": [
                {"screen": v["screen"], "actions": v["actions"]}
                for v in spec["variants"]
            ],
        }
    else:
        secure = getattr(args,"secure",False)
        if getattr(args, "agents", False):
            require(args.space and not any((embedded, secure, args.origin, args.claude, args.model)),
                    "Private agents require an ordinary local people-only Space. For remote work use piper agents serve.")
        require(not getattr(args, "acp", None) or getattr(args, "agents", False),
                "Use --acp with --agents")
        if getattr(args,"teammate",[]):
            require(not secure and args.space and args.feature and (args.model or args.claude), "Invite teammates only to an ordinary feature Space with an approved model")
        if secure:
            require(args.space and args.feature and args.name and re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,63}",args.feature),
                    "Use --secure with --space, --feature ID and --name NAME")
            require(not any((args.origin,args.claude,args.model,args.room,args.handoff,args.from_canvas,args.components,args.suggestions)),
                    "Secure Spaces disable AI, proxies, external previews and external seeds")
        else:
            require(not getattr(args,"direct",None),"Direct mode requires a secure Space")
        data = seed(args)
        if secure:
            data.update(secure=True,device=args.name,feature=args.feature,title=args.feature,suggestions=[])
        require(args.model != "claude-cli", "Choose --space --claude explicitly for Claude")
        if args.from_canvas:
            require(args.space and not (args.room or args.handoff), "Use --from-canvas in a space without other seeds")
            saved = load(args.from_canvas)
            require(saved["version"] == 1 and isinstance(saved["title"], str), "Expected a saved canvas")
            data["title"] = saved["title"][:160]
            data["saved"] = saved["cards"]
        if args.feature is not None and not secure:
            require(args.space and re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,63}",args.feature), "Use --space with a feature ID")
            os.umask(0o077)
            args.home.mkdir(mode=0o700,parents=True,exist_ok=True)
            desk = runpy.run_path(str(ROOT / "scripts/desk.py"))
            journal = desk["Journal"](args.home / "desk.sqlite")
            if getattr(args,"teammate",[]):
                local=desk["team"]["load"](journal.path,args.user,args.feature)
                data["profiles"]=[desk["team"]["select"](local,n) for n in args.teammate]
                data["handles"]=[m["name"] for m in data["profiles"]]
            prior, _ = desk["memory"]["read_board"](journal.path,args.feature)
            if prior:
                require(not (args.from_canvas or args.handoff or args.room), "Feature already has a canvas. Reopen without a seed.")
                data["title"] = prior["title"]
            feature = next((e for e in journal.events() if e["feature"]==args.feature and e["kind"]=="feature"),None)
            if not feature:
                journal.add(dict(kind="feature",feature=args.feature,text=data["title"]), "Space")
            elif not prior and data["title"]=="Untitled brainstorm":
                data["title"]=args.feature
            data["feature"]=args.feature
        if args.space:
            require(not args.out and not args.audit, "For Spaces, omit --out and --audit.")
            require(not (args.claude and args.model), "Choose one model")
            data["space"] = "Claude" if args.claude else ("Ollama" if args.model else "People only")
        else:
            require(args.out and not (args.origin or args.claude or args.port), "Supply --out for solo mode. Hosting options require --space.")
    libs, notice = libraries(args.action)
    public_data = {k:v for k,v in data.items() if k not in ("saved","profiles")}
    config = json.dumps(public_data, ensure_ascii=True).replace("<", "\\u003c")
    source = (LAB / (args.action + ".html")).read_text()
    for lib in libs:
        require("</script" not in lib.lower(), "Unexpected script delimiter")
    scripts = "\n".join("<script>" + s + "\n</script>" for s in libs)
    if args.action == "canvas":
        for ext in ("js", "css"):
            source = source.replace("<!--flow-" + ext + "-->", (ROOT / "assets" / ("flow." + ext)).read_text())
        for ext in ("js", "css"):
            source = source.replace("<!--studio-" + ext + "-->", (LAB / ("studio." + ext)).read_text())
        for name in ("html", "js", "css"):
            section = (LAB / ("space." + name)).read_text()
            if secure and name in ("js", "css"):
                section += "\n" + (LAB / ("devices." + name)).read_text()
            source = source.replace("<!--space-" + name + "-->", section)
        if getattr(args, "agents", False):
            source = add_agent_panel(source)
        if args.space and not secure:
            source = source.replace("connect-src 'self';", "connect-src 'self'; frame-src http://localhost:* http://127.0.0.1:*;")
        press = LAB / "press"
        scripts += "<script>"+(press/"motion.js").read_text()+"</script>"
        notice += "\n" + (press/"motion-MIT.txt").read_text()
        css = (press / "press.css").read_text()
        for family in ("sans","mono"):
            name = family + ".woff2"
            css = css.replace(name, "data:font/woff2;base64," + base64.b64encode((press / name).read_bytes()).decode("ascii"))
            notice += "\n" + (press / (family + "-OFL.txt")).read_text()
        source = source.replace("<!--press-->", "<style>" + css + "</style><script>" + (press / "press.js").read_text() + "</script>")
        icon = ROOT.parents[1] / ".claude-plugin/icon.png"
        source = source.replace("<!--piper-->", base64.b64encode(icon.read_bytes()).decode("ascii"))
    if args.action=="study":
        press=LAB/"press"
        font=base64.b64encode((press/"sans.woff2").read_bytes()).decode()
        source=source.replace("<!--study-font-->",'@font-face{font-family:Geist;font-weight:100 900;src:url(data:font/woff2;base64,'+font+')}')
        notice+="\n"+(press/"sans-OFL.txt").read_text()
    page = (
        source.replace(
            "<!--styles-->", "<style>" + (LAB / "base.css").read_text() + "</style>"
        )
        .replace("<!--libraries-->", scripts)
        .replace("<!--notices-->", html.escape(notice))
        .replace("<!--config-->", "<script>const config=" + config + "</script>")
    )
    if args.action == "canvas" and args.space:
        require(0 <= args.port <= 65535, "Invalid port")
        if embedded:
            require(not secure and not args.model and not args.claude and not args.origin and args.feature, "Local feature only")
            return runpy.run_path(str(ROOT / "scripts/space.py"))["server"](page,data,shared=(args.home/"desk.sqlite",args.feature))
        return runpy.run_path(str(ROOT / "scripts/space.py"))["serve"](
            page, data, "claude-cli" if args.claude else args.model, args)
    with args.out.open("x", encoding="utf8") as f:
        f.write(page)
    print(args.out)
    if args.audit:
        audit(args.out, len(data.get("variants", [])))
    if args.action == "canvas" and args.model:
        return assistant["serve"](page, args.model, data["components"], args.open)
    if args.open:
        webbrowser.open(args.out.resolve().as_uri())


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("setup")
    for action in ("canvas", "study", "results"):
        p = sub.add_parser(action)
        if action != "canvas":
            p.add_argument("--study", type=Path, required=True)
        if action != "study":
            p.add_argument("--room")
            p.add_argument("--home", type=Path, default=Path.home() / ".pied-piper")
        if action == "canvas":
            p.add_argument("--teammate",action="append",default=[],help="Invite an approved Incubator profile to this ordinary model-backed Space")
            p.add_argument("--user",default=os.getenv("USER","Developer"))
            p.add_argument("--from-canvas", type=Path, help="Start a space from saved canvas JSON")
            p.add_argument("--secure",action="store_true", help="Isolate this encrypted Space from the ordinary journal")
            p.add_argument("--name",help="Local display name for this device")
            p.add_argument("--unlock",choices=("keychain","passphrase"),default="keychain")
            p.add_argument("--direct",nargs=4,metavar=("ROLE","LOCAL_IP","PEER_IP","PORT"),help="Allow a single approved private route after pairing")
            p.add_argument("--feature", help="Sync this Space with a local Team Desk feature ID")
            p.add_argument("--space", action="store_true", help="Host an invite-only shared canvas")
            p.add_argument("--agents",action="store_true",help="Enable the paired private panel in a local people-only Space")
            p.add_argument("--acp",type=Path,help="Absolute approved ACP stdio executable for --agents")
            p.add_argument("--claude", action="store_true", help="Let everyone invoke Claude Code in bare print mode")
            p.add_argument("--origin", help="Private HTTPS reverse proxy origin")
            p.add_argument("--port", type=int, default=0)
            p.add_argument("--components", type=Path)
            p.add_argument("--suggestions", type=Path)
            p.add_argument("--model", help="Optional locally served model via Ollama")
            p.add_argument("--title", default="Untitled brainstorm")
            p.add_argument("--handoff", type=Path)
        if action == "results":
            p.add_argument("files", nargs="+", type=Path)
        else:
            p.add_argument("--out", type=Path, required=action != "canvas")
            p.add_argument("--open", action="store_true")
            p.add_argument("--audit", action="store_true")
    return parser.parse_args(argv)


def main():
    os.umask(0o077)
    args = arguments(None)
    if args.action == "setup":
        setup()
    elif args.action == "results":
        results(args)
    else:
        require(modules.is_dir(), "Run lab.py setup once for the optional tools.")
        build(args)


if __name__ == "__main__":
    try:
        main()
    except (
        ValueError,
        TypeError,
        OSError,
        RecursionError,
        sqlite3.Error,
        subprocess.CalledProcessError,
    ) as e:
        print("Research lab:", e, file=sys.stderr)
        sys.exit(2)
