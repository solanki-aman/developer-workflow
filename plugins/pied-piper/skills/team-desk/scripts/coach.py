"""Read-only, per-checkout coaching evidence. Python 3.10+."""
import argparse
import hashlib
import sqlite3
import json
import os
from pathlib import Path
import re
import subprocess
import threading

# A match is a reason to inspect a decision, never a finding by itself.
LESSONS = {
    "retry": (
        r"\b(?:retry|retries|max_retries|backoff|retryDelay|maxRetries)\b",
        "What makes this operation safe to retry?",
        "The server commits, the response times out and another writer wins. Predict the state after your retry. Which assertion catches a duplicate or a lost update?",
        "Separate delivery from execution. Compare an idempotency key with version checking.",
    ),
    "suppression": (
        r"@ts-(?:ignore|expect-error)|eslint-disable|#\s*(?:noqa|type:\s*ignore)|@SuppressWarnings",
        "Which guarantee does this exception remove?",
        "Remove the suppression mentally. Give one input the checker correctly rejects and one false alarm. What narrower fix preserves the first warning?",
        "Compare a local guard with suppressing the whole rule.",
    ),
    "errors": (
        r"\bcatch\s*(?:\([^)]*\))?\s*\{\s*\}|\bexcept(?:\s+Exception)?\s*:\s*pass\b|\bexcept\s*(?:Exception)?\s*:\s*$",
        "Which failures can this handler safely absorb?",
        "A dependency times out after a partial write. What will the next caller believe succeeded? Show a failing test and the recovery signal.",
        "Separate expected absence from an unknown outcome. Check what the caller sees.",
    ),
    "tests": (
        r"\b(?:it|test|describe)\.(?:only|skip)\s*\(|@(?:pytest\.mark|unittest)\.skip\b|\bt\.Skip\(",
        "Which behavior will the suite stop checking?",
        "Introduce a one-line regression in the skipped path. Which remaining test fails, and how do you prove CI still discovers it?",
        "Compare test discovery with a targeted run and check the assertion actually fails.",
    ),
}
SOURCE = re.compile(r"\.(?:[cm]?[jt]sx?|py|java|kt|go|rs|rb|cs|cpp|swift|scala|php|vue|svelte)$")
EXCLUDE = re.compile(r"(^|/)(?:dist|build|vendor|node_modules|generated|third_party)/|\.(?:min|generated)\.")
TEST = re.compile(r"(^|[/_.-])(?:__tests__|tests?|specs?)(?:[/_.-]|$)|(?:Test|Spec)s?\.")


def git(root, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0")
    cmd = ["git", "-C", str(root), "-c", "core.fsmonitor=false", "-c", "log.showSignature=false", *args]
    with subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          stdin=subprocess.DEVNULL) as process:
        timer = threading.Timer(2, process.kill)
        timer.start()
        try:
            data = process.stdout.read(512 * 1024 + 1)
            if len(data) > 512 * 1024:
                process.kill()
                raise ValueError("oversized")
            if process.wait():
                raise ValueError("unavailable")
            return data.decode("utf-8", "replace")
        finally:
            timer.cancel()


QUOTED = re.compile(r"""(["'`])(?:\\.|(?!\1)[^\\])*\1""")


def signals(patch):
    topics = set()
    test = source = False
    active = False
    header = False
    for line in patch.split("\n"):
        if line.startswith("diff --git "):
            active = False
            header = True
        elif header and line.startswith("+++ b/"):
            header = False
            path = line[6:].split("\t")[0]
            active = SOURCE.search(path) and not EXCLUDE.search(path)
            if active:
                is_test = bool(TEST.search(path))
                test |= is_test
                source |= not is_test
        elif active and line.startswith("+"):
            code = QUOTED.sub("", line[1:])
            if code.lstrip().startswith(("//", "#", "/*", "*")):
                candidates = ["suppression"]
            else:
                candidates = LESSONS
            for name in candidates:
                pattern = LESSONS[name][0]
                if (name == "tests") == is_test and re.search(pattern, code, re.I):
                    topics.add(name)
    return topics, source, test


def scan(root, base, emails):
    identity = set(emails) or {git(root, "config", "--get", "user.email").strip().lower()}
    if not all(re.fullmatch(r"[^\s@]+@[^\s@]+", e) for e in identity):
        raise ValueError("identity")
    target = git(root, "rev-parse", "--verify", "--end-of-options", base + "^{commit}").strip()
    rev = git(root, "merge-base", "HEAD", target).strip()
    history = git(root, "log", "--no-notes", "--no-merges", "-200",
                  "--format=%H%x00%ae%x00%P", rev, "--")
    shallow = git(root, "rev-parse", "--is-shallow-repository").strip() == "true"
    matches = []
    for row in history.splitlines():
        sha, email, parents = row.split("\0")
        if shallow and not parents:
            continue
        if email.lower() in identity and re.fullmatch("[0-9a-f]{40,64}", sha):
            matches.append(sha)
    flags = ["--no-ext-diff", "--no-textconv", "--no-renames", "--no-color", "--unified=0", "--dst-prefix=b/"]
    counts = {k: [] for k in LESSONS}
    gaps = []
    source = paired = inspected = 0
    if shallow:
        gaps.append("Shallow checkout, root snapshots excluded")
    for sha in matches[:24]:
        try:
            patch = git(root, "diff-tree", "--root", "--no-commit-id", "-r", "-p", *flags, sha, "--")
        except ValueError:
            gaps.append("Skipped unavailable or large patch " + sha[:12])
            continue
        topics, code, tests = signals(patch)
        inspected += 1
        source += code
        paired += code and tests
        for name in topics:
            counts[name].append(sha[:12])
    check_coverage = False
    try:
        current, editing_source, editing_tests = signals(git(root, "diff", *flags, rev, "--"))
        if source >= 4 and not paired and editing_source and not editing_tests:
            check_coverage = True
    except ValueError:
        current = set()
        gaps.append("Current tracked diff unavailable or too large")
    if not matches:
        gaps.append("No matching author in sample")
    return dict(check_coverage=check_coverage, inspected=inspected, source_changes=source, with_test_changes=paired,
                evidence={k: v for k, v in counts.items() if v}, current=sorted(current), gaps=gaps)


def report(roots, base="HEAD", emails=(), topic=None, muted=()):
    rows = []
    for root in dict.fromkeys(Path(p).resolve() for p in roots):
        try:
            rows.append(scan(root, base, emails))
        except (OSError, ValueError):
            rows.append({"gaps": ["Missing Git identity, checkout, comparison base or history"]})
    evidence = {k: set() for k in LESSONS}
    active = set()
    for row in rows:
        active.update(row.get("current", []))
        for key, commits in row.get("evidence", {}).items():
            evidence[key].update(commits)
    result = {"repos": rows, "challenge": None}
    active.difference_update(muted)
    if topic in muted:
        return result
    if "coverage" not in muted and not active and not topic and any(
        row.get("check_coverage") for row in rows
    ):
        result["challenge"] = dict(
            topic="coverage",
            question="Which existing or separate test protects this change? Predict the failure if you reverse the new behavior.",
            follow_up="What input would expose the regression even if the happy path still passes?",
            teaching_hint="Check the assertion against a deliberately broken example before trusting a passing test.",
        )
    if active or topic:
        key = topic or max(sorted(active), key=lambda k: len(evidence[k]))
        count = len(evidence[key])
        _, first, hard, hint = LESSONS[key]
        result["challenge"] = dict(topic=key, matching_commits=count,
                                   question=hard if count >= 2 else first,
                                   follow_up=hard if count < 2 else "What simpler alternative survives that counterexample?",
                                   teaching_hint=hint)
    return result


def personal(action, root, home, base="HEAD", topic=None):
    """Store preferences only. Recompute observations from the current checkout."""
    root = Path(git(root, "rev-parse", "--show-toplevel").strip()).resolve()
    email = git(root, "config", "--get", "user.email").strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+", email):
        raise ValueError("Confirm a local Git author identity")
    key = hashlib.sha256(os.fsencode(root) + b"\0" + email.encode()).hexdigest()
    directory = home / "private-coaching"
    path = directory / "preferences.sqlite"
    if not path.exists() and action != "enable":
        return {"enabled": False}
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with sqlite3.connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS prefs (scope TEXT PRIMARY KEY, muted TEXT)")
        record = db.execute("SELECT muted FROM prefs WHERE scope=?", (key,)).fetchone()
        if action == "forget":
            db.execute("DELETE FROM prefs WHERE scope=?", (key,))
            return {"enabled": False}
        if not record and action != "enable":
            return {"enabled": False}
        muted = set(json.loads(record[0])) if record else set()
        if action in ("mute", "restore"):
            if not topic:
                raise ValueError("Choose a topic")
            if action == "mute":
                muted.add(topic)
            else:
                muted.discard(topic)
        if action in ("enable", "mute", "restore"):
            db.execute("INSERT OR REPLACE INTO prefs VALUES (?, ?)", (key, json.dumps(sorted(muted))))
    result = {"enabled": True, "muted": sorted(muted)}
    if action in ("run", "show"):
        data = report([root], base, muted=muted)
        row = data["repos"][0]
        result.update(inspected=row.get("inspected", 0), gaps=row["gaps"],
                      source_changes=row.get("source_changes", 0),
                      with_test_changes=row.get("with_test_changes", 0),
                      topics={k: len(v) for k, v in row.get("evidence", {}).items()},
                      challenge=data["challenge"])
        if action == "show":
            result["evidence"] = row.get("evidence", {})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", action="append", help="Trusted checkout, repeat in scope order")
    parser.add_argument("--email", action="append", default=[], help="Override identity with your own exact email(s)")
    parser.add_argument("--base", default="HEAD")
    parser.add_argument("--topic", choices=[*LESSONS, "coverage"])
    parser.add_argument("--brief", action="store_true")
    parser.add_argument("--personal", choices=["enable","run","show","forget","mute","restore"])
    parser.add_argument("--home", type=Path, default=Path.home() / ".pied-piper")
    args = parser.parse_args()
    if args.topic == "coverage" and args.personal not in ("mute", "restore"):
        parser.error("Coverage is inferred from the diff")
    if args.personal:
        if args.topic and args.personal not in ("mute", "restore"):
            parser.error("Use --topic with personal mute or restore")
        if args.email or args.brief or len(args.repo or []) > 1:
            parser.error("Use one trusted checkout and its configured identity")
        try:
            print(json.dumps(personal(args.personal, (args.repo or ["."])[0], args.home,
                                      args.base, args.topic), indent=2))
        except (OSError, ValueError, sqlite3.Error):
            parser.error("Check Git identity, checkout, coaching directory and topic")
        return
    result = report(args.repo or ["."], args.base, [e.lower() for e in args.email], args.topic)
    if args.brief:
        repeated = [k for k in LESSONS if len({sha for row in result["repos"]
                    for sha in row.get("evidence", {}).get(k, [])}) >= 2]
        if repeated:
            print("Private coaching. Repeated Git signals (" + ", ".join(repeated) +
                  ") are hypotheses. Only on a relevant decision, ask once for a concrete failure, "
                  "a prediction and a test. Wait, teach, respect skip. Never publish personal history.")
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
