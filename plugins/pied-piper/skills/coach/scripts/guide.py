"""Select one coaching intervention. No network, subprocesses, edits or model calls."""
import argparse
import json
from pathlib import Path
import re
import sqlite3
import sys

# Paths are hints. Only an explicit action can request a confirmation.
TOPICS = {
    "migration": ("challenge", "Check old and new readers during rollout. What restores data if rollback fails?"),
    "access": ("challenge", "Trace one denied request. Which test proves a different user cannot access this resource?"),
    "contract": ("challenge", "Trace the first unchanged consumer. What happens if an older client retries after failure?"),
    "dependency": ("suggest", "Look for an existing implementation before introducing a dependency. Check the actual manifest diff."),
    "agent": ("suggest", "Count added model and tool calls on the critical path. Measure latency on comparable workloads."),
    "ui": ("suggest", "Reuse an existing component. Check keyboard access, failure recovery and event order when updates arrive late."),
}
PATTERNS = {
    "migration": r"(^|/)(migrations?|alembic)(/|$)",
    "access": r"(^|/)(auth|authorization|permissions?|rbac|acl)([./_-]|$)",
    "contract": r"(^|/)(api|routes?|contracts?|openapi|graphql|schemas?)([./_-]|$)|\.(proto|graphqls?)$",
    "dependency": r"(^|/)(package\.json|pyproject\.toml|requirements[^/]*\.txt|cargo\.toml|go\.mod|pom\.xml)$",
    "agent": r"(^|/)(agents?|prompts?|llm|orchestrator|langgraph)([./_-]|$)",
    "ui": r"\.(tsx|jsx|svelte|vue|css)$",
}
STAGES = {"plan": "start-feature", "build": "coach", "review": "self-review",
          "reviewer": "review-pr", "ship": "prepare-pr"}


def route(stage, paths=(), *, topic=None, routine=False, consequential=False):
    skills = [] if stage == "build" else [STAGES[stage]]
    if consequential:
        return dict(level="confirm", skills=skills,
                    guidance="Before acting, check existing authorization for the exact target and effect. Pause only if missing.")
    if routine:
        return dict(level="observe", skills=[], guidance="")
    if not topic:
        files = [p.lower().replace("\\", "/") for p in paths
                 if not p.lower().endswith((".md", ".rst", ".mdx", ".png", ".svg"))]
        topic = next((key for key, pattern in PATTERNS.items()
                      if any(re.search(pattern, f) for f in files)), None)
    level, hint = TOPICS[topic] if topic else ("observe", "")
    return dict(level=level, skills=skills, topic=topic, guidance=hint)


def context(home, feature):
    path = home.resolve() / "desk.sqlite"
    if not path.is_file():
        return None
    with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as db:
        rows = [json.loads(body) for body, in db.execute(
            "SELECT body FROM log WHERE json_extract(body, '$.feature') = ? ORDER BY seq", (feature,))]
    if not rows:
        return None
    answered = {r["ref"] for r in rows if r["kind"] == "answer"}
    checkpoints = [r for r in rows if r["kind"] == "checkpoint"]
    return dict(feature=feature, intent=rows[0]["text"],
                decisions=[dict(choice=r["text"], reason=r["reason"]) for r in rows
                           if r["kind"] in ("decision", "choose")],
                open=[dict(id=r["id"], question=r["text"]) for r in rows
                      if r["kind"] in ("question", "review") and r["id"] not in answered],
                next=checkpoints[-1]["nextStep"] if checkpoints else None)


PROOF = ("evidence", "command", "output", "expected")


def batch(items):
    if not isinstance(items, list):
        raise ValueError("Expected an array of findings")
    def priority(row):
        return ("high", "medium", "low").index(row["impact"])

    groups = {"confirmed": [], "concerns": [], "untested": []}
    seen = {}
    for item in items:
        if not isinstance(item, dict) or item.get("kind") not in ("confirmed", "concerns", "untested"):
            raise ValueError("Expected confirmed, concerns or untested")
        row = {}
        for key in ("impact", "claim", "check", "question", *PROOF):
            value = item.get(key, "")
            if not isinstance(value, str) or len(value) > 1500:
                raise ValueError("Invalid " + key)
            row[key] = value.strip()
        if row["impact"] not in ("high", "medium", "low") or not row["claim"] or not row["check"]:
            raise ValueError("Each finding needs impact, claim and check")
        kind = item["kind"]
        if kind == "confirmed":
            missing = [key for key in PROOF if not row[key]]
            if not missing and row["output"] == row["expected"]:
                missing = ["output that differs from expected"]
            if missing:
                kind = "concerns"
                row["unproven"] = "Needs " + ", ".join(missing)
        identity = (kind, row["claim"], row["check"], *(row[key] for key in PROOF))
        previous = seen.get(identity)
        if previous:
            if priority(row) < priority(previous):
                previous.update(row)
            elif row["impact"] == previous["impact"] and not previous["question"]:
                previous["question"] = row["question"]
        else:
            groups[kind].append(row)
            seen[identity] = row
    for group in groups.values():
        group.sort(key=priority)
    ranked = sorted((r for group in groups.values() for r in group), key=priority)
    question = next((r["question"] for r in ranked if r["impact"] == "high" and r["question"]), None)
    for row in ranked:
        del row["question"]
        for key in PROOF[1:]:
            if not row[key]:
                del row[key]
    return dict(findings=groups, ask_once=question, mode="read-only")


def main():
    parser = argparse.ArgumentParser()
    actions = parser.add_subparsers(dest="action", required=True)
    select = actions.add_parser("route")
    select.add_argument("stage", choices=STAGES)
    select.add_argument("paths", nargs="*")
    select.add_argument("--topic", choices=TOPICS)
    select.add_argument("--routine", action="store_true")
    select.add_argument("--consequential", action="store_true")
    resume = actions.add_parser("context")
    resume.add_argument("feature")
    resume.add_argument("--home", type=Path, default=Path.home() / ".pied-piper")
    actions.add_parser("batch")
    args = parser.parse_args()
    if args.action == "context":
        result = context(args.home, args.feature)
    elif args.action == "batch":
        result = batch(json.load(sys.stdin))
    else:
        result = route(args.stage, args.paths, topic=args.topic, routine=args.routine,
                       consequential=args.consequential)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sqlite3.Error, KeyError) as error:
        sys.exit(str(error))
