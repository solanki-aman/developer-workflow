#!/usr/bin/env python3
"""Agent lifecycle adapters and one read-only development check. Python 3.10+."""

from pathlib import Path
import runpy
import argparse, hashlib, json, os, re, shlex, subprocess, sys
from datetime import datetime, timezone

MAX_BYTES = 1024 * 1024


def load(path):
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("Missing or oversized file")
    with path.open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Oversized file")
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def profile(path):
    cfg, _ = load(path)
    if cfg.get("coaching") is True:
        cfg.setdefault("contracts", [])
    if (not isinstance(cfg.get("contracts"), list)
            or (not cfg["contracts"] and cfg.get("coaching") is not True)
            or not cfg["repos"] or not cfg["acceptance"]):
        raise ValueError("Missing contracts, repos or acceptance criteria")
    roots = {k: (path.parent / v).resolve() for k, v in cfg["repos"].items()}
    if len(set(roots.values())) != len(roots):
        raise ValueError("Repo paths overlap")
    return cfg, roots


def ref(side):
    return side[0] + "/" + side[1] + "#" + side[2]


def read_field(side, roots):
    repo, rel, ptr = side
    root = roots[repo]
    path = (root / rel).resolve()
    if (
        not path.is_relative_to(root)
        or path.suffix != ".json"
        or not ptr.startswith("/")
    ):
        raise ValueError("Invalid mapping")
    doc, digest = load(path)
    for k in ptr[1:].split("/"):
        k = k.replace("~1", "/").replace("~0", "~")
        doc = doc[int(k)] if isinstance(doc, list) and k.isdigit() else doc[k]
    if not isinstance(doc, str) or not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,100}", doc):
        raise ValueError("Expected a short identifier")
    return doc, digest


def inspect(cfg, roots):
    rows = []
    for c in cfg["contracts"]:
        row = {
            "name": c["name"],
            "producer": ref(c["producer"]),
            "consumer": ref(c["consumer"]),
        }
        rows.append(row)
        for end in ["producer", "consumer"]:
            try:
                val, digest = read_field(c[end], roots)
                row[end + "_id"] = val
                row[end + "_sha256"] = digest
            except (KeyError, ValueError, OSError, IndexError, TypeError):
                row["status"] = "incomplete"
                row.setdefault("unreadable", []).append(end)
        if "status" not in row:
            row["status"] = (
                "match" if row["producer_id"] == row["consumer_id"] else "mismatch"
            )
    return rows


def message(rows):
    issues = []
    for r in rows:
        if r["status"] == "match":
            continue
        a, b = r["producer"], r["consumer"]
        if r["status"] == "mismatch":
            issues.append(
                f"{r['name']} differs. {a} = {r['producer_id']}, {b} = {r['consumer_id']}. Check the intended contract before changing either side."
            )
        else:
            issues.append(
                f"{r['name']} unverified. Inspect "
                + ", ".join(r[k] for k in r["unreadable"])
                + "."
            )
    return " ".join(issues)[:1200]


def brief(cfg):
    return (
        f"Feature {cfg['id']}. {cfg['goal']} Repos: "
        + ", ".join(cfg["repos"])
        + ". Verify: "
        + " ".join(cfg["acceptance"])
    )


def coaching_hint(roots, payload):
    inp = payload.get("tool_input")
    if not isinstance(inp, dict):
        return ""
    file = inp.get("file_path") or inp.get("path")
    paths = [file] if isinstance(file, str) and file else []
    patch = inp.get("patch") or inp.get("input")
    if not paths and isinstance(patch, str) and payload.get("tool_name") == "apply_patch":
        paths = re.findall(r"^\*\*\* (?:Update|Add|Delete) File: (.+)$", patch[:MAX_BYTES], re.M)
    scoped = []
    for name in paths:
        path = (Path(payload.get("cwd") or os.getcwd()) / name).resolve()
        for root in roots.values():
            if path.is_relative_to(root):
                scoped.append(path.relative_to(root).as_posix())
    if not scoped:
        return ""
    guide = Path(__file__).resolve().parents[1] / "plugins/pied-piper/skills/coach/scripts/guide.py"
    advice = runpy.run_path(str(guide))["route"]("build", scoped)
    if not advice["guidance"]:
        return ""
    return ("Piper · " + advice["level"] + " · " + advice["guidance"] +
            " Check the diff first. Skip routine edits and already answered questions.")


def hook(cfg, roots, host, event, payload):
    where = payload.get("workspace_roots") or [payload.get("cwd") or os.getcwd()]
    if not any(
        Path(p).resolve().is_relative_to(r) for p in where for r in roots.values()
    ):
        return {}
    if event == "start":
        msg = brief(cfg)
        if cfg.get("coaching") is True:
            msg += " Use the coach skill for consequential choices. Group review findings before editing."
        if cfg.get("git_coaching") is True:
            coach = Path(__file__).resolve().parents[1] / "plugins/pied-piper/skills/team-desk/scripts/coach.py"
            cmd = [sys.executable, "-I", str(coach), "--brief"]
            for root in roots.values():
                cmd.extend(["--repo", str(root)])
            try:
                extra = subprocess.run(cmd, capture_output=True, text=True, timeout=2, check=True)
                if extra.stdout.strip():
                    msg += "\n" + extra.stdout.strip()
            except (OSError, subprocess.SubprocessError):
                pass
    else:
        if event == "edited":
            if payload.get("tool_name") not in (
                "Edit",
                "Write",
                "MultiEdit",
                "apply_patch",
                "StrReplace",
                "Delete",
                "EditNotebook",
            ):
                return {}
        rows = inspect(cfg, roots)
        if event == "edited":
            inp = payload.get("tool_input") or {}
            if isinstance(inp, dict):
                file = inp.get("file_path") or inp.get("path")
                if file:
                    touched = (Path(payload.get("cwd") or where[0]) / file).resolve()
                    rows = [
                        row
                        for row, c in zip(rows, cfg["contracts"])
                        if any(
                            c[k][0] in roots
                            and (roots[c[k][0]] / c[k][1]).resolve() == touched
                            for k in ("producer", "consumer")
                        )
                    ]
        msg = message(rows)
        if not msg and event == "edited" and cfg.get("coaching") is True:
            msg = coaching_hint(roots, payload)
        if not msg:
            return {}
    if event == "stop":
        if payload.get("stop_hook_active") or payload.get("loop_count", 0) != 0:
            return {}
        if host == "cursor" and payload.get("status") != "completed":
            return {}
        if not any(x["status"] == "mismatch" for x in rows):
            return {}
        msg = (
            "One verification follow-up. "
            + msg
            + " Report the gap if unresolved. Do not change files without authorization."
        )
        if host == "cursor":
            return {"followup_message": msg}
        return {"decision": "block", "reason": msg}
    if host == "cursor":
        return {"additional_context": msg}
    return {
        "hookSpecificOutput": {
            "hookEventName": {"start": "SessionStart", "edited": "PostToolUse"}[event],
            "additionalContext": msg,
        }
    }


def config(path, host, retry):
    cursor = host == "cursor"
    out = {"hooks": {}}
    if cursor:
        out["version"] = 1
    for name, event in [
        ("SessionStart", "start"),
        ("PostToolUse", "edited"),
        ("Stop", "stop"),
    ]:
        if name == "Stop" and not retry:
            continue
        cmd = shlex.join(
            [
                sys.executable,
                "-I",
                str(Path(__file__).resolve()),
                "--profile",
                str(path),
                "hook",
                host,
                event,
            ]
        )
        if cursor:
            entry = {"command": cmd}
            if name == "Stop":
                entry["loop_limit"] = 1
            if name == "PostToolUse":
                entry["matcher"] = (
                    "^(Edit|Write|MultiEdit|apply_patch|StrReplace|Delete|EditNotebook)$"
                )
            out["hooks"][name[0].lower() + name[1:]] = [entry]
        else:
            entry = {"hooks": [{"type": "command", "command": cmd, "timeout": 5}]}
            if name == "PostToolUse":
                entry["matcher"] = "^(Edit|Write|MultiEdit|apply_patch)$"
            out["hooks"][name] = [entry]
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "--profile",
        type=Path,
        default=Path(__file__).resolve().with_name("feature.json"),
    )
    actions = p.add_subparsers(dest="action", required=True)
    for a in ["start", "verify", "review"]:
        actions.add_parser(a)
    for a in ["config", "hook"]:
        sub = actions.add_parser(a)
        sub.add_argument("host", choices=["cursor", "codex", "claude"])
        if a == "config":
            sub.add_argument("--retry", action="store_true")
        else:
            sub.add_argument("event", choices=["start", "edited", "stop"])
    args = p.parse_args()
    path = args.profile.resolve()
    try:
        cfg, roots = profile(path)
        if args.action == "config":
            print(json.dumps(config(path, args.host, args.retry), indent=2))
            return 0
        if args.action == "hook":
            print(
                json.dumps(
                    hook(cfg, roots, args.host, args.event, json.load(sys.stdin))
                )
            )
            return 0
        if args.action == "start":
            print(brief(cfg))
            return 0
        if not cfg["contracts"]:
            raise ValueError("No contracts configured. Coaching alone cannot verify behavior.")
        rows = inspect(cfg, roots)
        codes = {"match": 0, "mismatch": 1, "incomplete": 2}
        code = max(codes[r["status"]] for r in rows)
        if args.action == "review":
            print(
                json.dumps(
                    {
                        "feature": cfg["id"],
                        "generated_at": datetime.now(timezone.utc).isoformat(),
                        "goal": cfg["goal"],
                        "contracts": rows,
                        "evidence": {
                            "Verified": [r["name"] + " · identifiers only" for r in rows if r["status"] == "match"],
                            "Failed": [r["name"] + " · identifier mismatch" for r in rows if r["status"] == "mismatch"],
                            "Untested": [r["name"] for r in rows if r["status"] == "incomplete"] + cfg["acceptance"],
                        },
                        "acceptance_not_executed": cfg["acceptance"],
                        "scope": "Only configured local JSON identifiers. No runtime or UI tests.",
                    },
                    indent=2,
                )
            )
        else:
            print(message(rows) or "All configured identifiers match. Runtime behavior unverified.")
            for label, result in (("Verified identifiers", "match"), ("Failed", "mismatch"), ("Untested", "incomplete")):
                names = [r["name"] for r in rows if r["status"] == result]
                if result == "incomplete":
                    names.extend(cfg["acceptance"])
                print(label + " · " + (" · ".join(names) or "None recorded"))
        return code
    except (
        ValueError,
        TypeError,
        OSError,
        KeyError,
        IndexError,
        AttributeError,
    ) as err:
        print("DevFlow input unavailable: " + str(err), file=sys.stderr)
        if args.action == "hook":
            print("{}")
            return 0
        return 2


if __name__ == "__main__":
    sys.exit(main())
