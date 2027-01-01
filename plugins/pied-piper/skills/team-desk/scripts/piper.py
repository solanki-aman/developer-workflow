#!/usr/bin/env python3
"""Pied Piper onboarding. Local operations unless GitHub access is explicitly selected."""

import argparse
import collections
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import sqlite3
import subprocess
import sys

HERE = Path(__file__).resolve().parent
team = runpy.run_path(str(HERE / "team.py"))
discover = runpy.run_path(str(HERE / "inline.py"))["discover"]
require = team["require"]
text = team["text"]

TOPICS = {
    "regression": (r"regression test|add (?:a |unit |a unit )?tests?|missing tests?",
                   "Check that a regression test fails on the previous behavior."),
    "reuse": (r"re-?use|duplicat(?:e|ed|ion)|already (?:have|exists)",
              "Look for a shared implementation before adding a helper."),
    "compatibility": (r"backward.?compatib|breaking change|older clients?",
                      "Verify unchanged consumers against the new contract."),
    "latency": (r"latency|extra round.?trip|n\+1",
                "Measure the affected request path before and after the change."),
}


def reviews(args):
    if args.github:
        require(re.fullmatch(r"[\w.-]+/[\w.-]+", args.github, re.ASCII)
                and all(s not in (".", "..") for s in args.github.split("/")),
                "Use owner/repository")
        raw = subprocess.check_output(
            ["gh", "api", "repos/" + args.github + "/pulls/comments?sort=created&direction=desc&per_page=100"],
            timeout=30, stderr=subprocess.DEVNULL)
    elif args.reviews:
        require(args.reviews.stat().st_size <= 4000000, "Use a smaller review sample")
        raw = args.reviews.read_bytes()
    else:
        return []
    rows = json.loads(raw)
    require(isinstance(rows, list) and len(rows) <= 1000, "Expected a review comment array")
    hits = collections.defaultdict(set)
    for row in rows:
        require(isinstance(row, dict), "Invalid comment")
        author = row.get("user") or {}
        if not isinstance(author, dict) or author.get("type") != "User":
            continue
        pr = re.search(r"/pulls/([1-9][0-9]{0,9})$", str(row.get("pull_request_url", "")))
        if not pr or not isinstance(row.get("body"), str):
            continue
        for label, (pattern, _) in TOPICS.items():
            if re.search(pattern, row["body"][:8000], re.I):
                hits[label].add(int(pr[1]))
    return [dict(topic=k, proposal=TOPICS[k][1], pull_requests=sorted(v))
            for k, v in sorted(hits.items()) if len(v) >= 2]


def inventory(folder):
    repos = discover(folder) if folder else []
    names = {}
    dependencies = {}
    for repo in repos:
        alias = text(repo["alias"], 80)
        root = repo["path"]
        files = subprocess.check_output(
            ["git", "-C", root, "ls-tree", "--name-only", "HEAD"],
            timeout=8, stderr=subprocess.DEVNULL).decode().splitlines()
        repo["references"] = sorted(set(files) & {
            "AGENTS.md", "CLAUDE.md", ".cursor", "CONTRIBUTING.md", "ARCHITECTURE.md"})
        if "package.json" not in files:
            continue
        manifest = team["committed"](root, "package.json")
        require(isinstance(manifest, dict), "Invalid package.json")
        name = manifest.get("name")
        if name:
            text(name, 180)
            require(name not in names, "Ambiguous npm package " + name)
            names[name] = alias
        deps = set()
        for section in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
            value = manifest.get(section, {})
            require(isinstance(value, dict), "Expected a dependency map")
            deps.update(value)
        dependencies[alias] = deps
    edges = [f"{alias} depends on {names[pkg]} via {pkg}"
             for alias, deps in dependencies.items()
             for pkg in sorted(deps & names.keys()) if alias != names[pkg]]
    return repos, edges


def init(args):
    name = text(args.name, 80)
    if args.enterprise:
        require(not any((args.workspace, args.enterprise_config, args.github, args.reviews)),
                "Discovery is for team setup")
        filename = "enterprise.json"
        draft = dict(organization=name, agent_access={}, assistants=["claude", "cursor", "codex"],
                     required=["Keep personal history out of shared artifacts.",
                               "Use approved services and sanitized demo data."],
                     challenge=["Explain new dependencies and irreversible operations."],
                     recommend=["Prefer existing libraries and designs."])
        evidence = {}
    else:
        filename = "piper.json"
        repos, edges = inventory(args.workspace)
        signals = reviews(args)
        evidence = dict(repositories=repos, dependencies=edges, review_suggestions=signals)
        draft = dict(team=name, required=[], guidance=[],
                     repositories=[r["alias"] for r in repos],
                     defaults=dict(coaching="Ask for a failure case when a decision changes behavior."),
                     incubator=[])
        if args.enterprise_config:
            draft["enterprise"] = team["organization"](args.enterprise_config)["organization"]
        if args.include_proposals:
            draft["guidance"] = [s["proposal"] for s in signals]
            require(len(edges) + len(repos) <= 32, "Select a smaller scope or curate dependency links manually")
            draft["repositories"].extend(edges)
    if args.design_system:
        draft["design"] = runpy.run_path(str(HERE / "design.py"))["bundle"](args.design_system)
        require(len((json.dumps(draft, indent=2)+"\n").encode()) <= 65536,
                "Reduce the design bundle to fit the 64 KiB settings file")
    if args.media_tokens:
        pack = draft.setdefault("design", {})
        values = dict(zip(("background","text","accent","font"),args.media_tokens))
        pack["tokens.css"] = pack.get("tokens.css","")+"\n:root {\n"+ "".join(
            f"  --media-{k}: {v};\n" for k,v in values.items())+"}\n"
        runpy.run_path(str(HERE / "design.py"))["validate"](pack)
        require(len((json.dumps(draft, indent=2)+"\n").encode()) <= 65536,"Reduce the design bundle")
    output = args.directory / filename
    if args.write:
        with output.open("x", encoding="utf8") as f:
            json.dump(draft, f, indent=2)
            f.write("\n")
    return dict(path=str(output), written=args.write, draft=draft, evidence=evidence)


def hook_status(path):
    if path.is_symlink():
        return "symlink skipped"
    if not path.exists():
        return "missing file"
    try:
        if not path.is_file() or path.stat().st_size > 512000:
            return "check file"
        data = json.loads(path.read_bytes())
        if not isinstance(data, dict) or not isinstance(data.get("hooks"), dict):
            return "missing hooks"
        return ("Piper reference found" if "devflow.py" in json.dumps(data["hooks"])
                else "no devflow.py reference")
    except (OSError, ValueError, RecursionError):
        return "unreadable settings"


def doctor(args, db):
    tools = {name: bool(shutil.which(name)) for name in
             ("git", "gh", "claude", "cursor", "cursor-agent", "codex", "node", "ffmpeg", "ffprobe")}
    state = team["load"](db, args.user)
    report = dict(installed=tools, team=state["context"]["team"],
                  snapshot="uncompared" if state["digest"] else "not joined",
                  github_auth="unchecked", slack="unchecked", conduit="Check MCP tools in the active assistant")
    if "management" in state["context"]:
        report["management"] = state["context"]["management"]
        report["assigned_team"] = state["context"].get("assigned_team")
        report["snapshot"] = report["management"]
    if args.project:
        report["project_hooks"] = {
            client: hook_status(args.project / filename)
            for client, filename in {"claude": ".claude/settings.local.json",
                                     "cursor": ".cursor/hooks.json",
                                     "codex": ".codex/hooks.json"}.items()
        }
        if tools["git"]:
            identity = subprocess.run(["git", "-C", args.project, "config", "--get", "user.email"],
                                      timeout=5, capture_output=True)
            report["git_email_configured"] = bool(identity.stdout.strip())
    if args.check_auth and tools["gh"]:
        report["github_auth"] = ("authenticated" if subprocess.run(
            ["gh", "auth", "status"], timeout=12, capture_output=True).returncode == 0
            else "check credentials or connectivity")
    report["media_modules"] = subprocess.run(
        [sys.executable, "-I", "-c", "from PIL import Image, ImageOps, ImageFont; from pptx import Presentation; assert hasattr(ImageOps, 'contain')"],
        capture_output=True, timeout=6).returncode == 0
    if args.config:
        plan = team["setup"](db, args.user, args.config, args.project, None, args.enterprise_config)
        active = team["memory"]["lookup"](db, "", args.user, "team") or {}
        report["snapshot"] = "current" if active.get("team") == plan["team"] else "join required"
        if args.project:
            project = team["memory"]["lookup"](db, "", args.user, "project:" + plan["root"]) or {}
            if project != dict(config=plan["project"], digest=state["digest"]):
                report["snapshot"] = "join required"
    return report


def main():
    if sys.argv[1:2] == ["mcp"]:
        return runpy.run_path(str(HERE / "conduit.py"))["main"](sys.argv[2:])
    if sys.argv[1:2] == ["verdict"]:
        return runpy.run_path(str(HERE / "verdict.py"))["main"](sys.argv[2:])
    if sys.argv[1:2] == ["showcase"]:
        media = HERE.parents[1] / "prepare-pr/showcase/media.py"
        return runpy.run_path(str(media))["main"](sys.argv[2:])
    if sys.argv[1:2] == ["agents"]:
        return runpy.run_path(str(HERE / "agents.py"))["main"](sys.argv[2:])
    if sys.argv[1:2] == ["design"]:
        return runpy.run_path(str(HERE / "design.py"))["main"](sys.argv[2:])
    parser = argparse.ArgumentParser(prog="piper", description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("mcp", help="Manage local Jira and Slack references for host Conduit tools")
    sub.add_parser("verdict", help="Sign a review for the exact patch or verify it in CI")
    sub.add_parser("showcase", help="Check branding, preview a slide or render a demo")
    sub.add_parser("agents", help="Detect approved local coding agents or open a private panel")
    sub.add_parser("design", help="Discover, prototype, compare or import a design system")
    create = sub.add_parser("init", help="Preview a starter. Add --write to create it")
    kind = create.add_mutually_exclusive_group(required=True)
    kind.add_argument("--enterprise", action="store_true")
    kind.add_argument("--team", action="store_true")
    create.add_argument("--name", required=True)
    create.add_argument("--directory", type=Path, default=Path.cwd())
    create.add_argument("--workspace", type=Path)
    create.add_argument("--design-system", type=Path)
    create.add_argument("--media-tokens",nargs=4,metavar=("BACKGROUND","TEXT","ACCENT","FONT"))
    source = create.add_mutually_exclusive_group()
    source.add_argument("--github", metavar="OWNER/REPO")
    source.add_argument("--reviews", type=Path)
    create.add_argument("--include-proposals", action="store_true")
    create.add_argument("--write", action="store_true")
    join = sub.add_parser("join", help="Preview or approve committed guidance")
    export = sub.add_parser("mdm", help="Export a macOS team assignment for IT review")
    export.add_argument("config", type=Path)
    export.add_argument("--enterprise-config", type=Path, required=True)
    export.add_argument("--output", type=Path, required=True)
    join.add_argument("config", type=Path, nargs="?")
    join.add_argument("--approve")
    wizard = sub.add_parser("onboard", help="Review a team in your local browser")
    wizard.add_argument("config", type=Path, nargs="?", help="Trusted team checkout or parent with --team")
    wizard.add_argument("--team", help="Match the team name in a trusted directory of checkouts")
    wizard.add_argument("--demo", action="store_true", help="Try sample settings without saving")
    wizard.add_argument("--open", action="store_true", help="Open the private link in a browser")
    health = sub.add_parser("doctor", help="Check local dependencies and compare committed settings")
    health.add_argument("--config", type=Path)
    health.add_argument("--check-auth", action="store_true")
    context = sub.add_parser("context", help="Read approved local guidance in any assistant")
    context.add_argument("--assistant", choices=["claude", "cursor", "codex"])
    for p in (create, join, health, wizard):
        p.add_argument("--enterprise-config", type=Path)
    for p in (join, health, context, wizard):
        p.add_argument("--project", type=Path)
        p.add_argument("--home", type=Path, default=Path.home()/".pied-piper")
        p.add_argument("--user", default=os.getenv("USER", "Developer"))
    args = parser.parse_args()
    os.umask(0o077)
    try:
        if args.action == "mdm":
            config = team["snapshot"](args.config)
            policy = team["organization"](args.enterprise_config)
            body = team["mdm"]["profile"](policy, config)
            require(args.output.suffix == ".mobileconfig", "Choose a .mobileconfig output")
            with args.output.open("xb") as out:
                out.write(body)
            result = dict(team=config["team"], output=str(args.output), signed=False, installed=False)
        elif args.action == "init":
            result = init(args)
        else:
            args.user = text(args.user, 100)
            db = args.home / "desk.sqlite"
            if args.action == "onboard":
                runpy.run_path(str(HERE / "onboard.py"))["launch"](args, team)
                return
            if args.action == "context":
                repos = [("current", args.project, "HEAD")] if args.project else []
                result = team["load"](db, args.user, repos=repos)["context"]
                if args.assistant and "assistants" in result:
                    if args.assistant not in result["assistants"]:
                        parser.error("Assistant outside approved enterprise list. Contact the team owner.")
            elif args.action == "join":
                result = team["setup"](db, args.user, args.config, args.project,
                                       args.approve, args.enterprise_config)
            else:
                require(args.config or not args.enterprise_config,
                        "Provide --config to compare enterprise or project settings")
                result = doctor(args, db)
        print(json.dumps(result, indent=2))
    except FileExistsError:
        parser.error("Starter already exists. Review the existing file.")
    except subprocess.SubprocessError:
        parser.error("Check local Git commits, config files and any requested GitHub access.")
    except (OSError, sqlite3.Error, ValueError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
