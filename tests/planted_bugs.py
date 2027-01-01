"""Plant known bugs one at a time and fail unless a test notices each one.

Run from a checkout: python3 tests/planted_bugs.py
Add a row when a bug escapes. Each row names the tests that must fail.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DESK = "plugins/pied-piper/skills/team-desk/scripts/"
GUIDE = "plugins/pied-piper/skills/coach/scripts/guide.py"
# Name, file, original, planted, test folder, test module.
BUGS = [
    ("Agent ignores the team's task policy", DESK + "agents.py",
     "key in allowed and mode in allowed[key]", "key in allowed", "tests", "test_agents"),
    ("Agent panel skips the pairing code", DESK + "agents.py",
     "or not hmac.compare_digest(", "or False and not hmac.compare_digest(", "tests", "test_agents"),
    ("Agent panel accepts a foreign page", DESK + "agents.py",
     'or handler.headers.get("Origin") != "http://"+host', "or False", "tests", "test_agents"),
    ("Gate passes an incomplete scan", DESK + "gate.py",
     "        2\n        if gaps", "        0\n        if gaps", ".", "test_workflow"),
    ("Gate ignores findings", DESK + "gate.py",
     'int(bool(decision["issues"] or any(v[0] != "comments" for v in checks)))', "0", ".", "test_workflow"),
    ("Flag survives its review date", DESK + "quality.py", "<= today:", "< today:", ".", "test_workflow"),
    ("Outdated managed team stays active", DESK + "team.py",
     'if status != "current":\n            cache, team = {}, {}', 'if status != "current":\n            pass',
     "tests", "test_piper_mdm"),
    ("Slack link may name another channel", DESK + "conduit.py",
     'query.get("cid",[match[1]])==[match[1]]', "True", "tests", "test_conduit"),
    ("Saved link is replaced without asking", DESK + "conduit.py",
     "args.replace or all(", "True or all(", "tests", "test_conduit"),
    ("Finding is confirmed without a run", GUIDE,
     "missing = [key for key in PROOF if not row[key]]", "missing = []", "tests", "test_piper_coaching"),
    ("Verdict ignores the signature", DESK + "verdict.py",
     "return p.returncode == 0", "return True", "tests", "test_verdict"),
    ("PR can approve its own signer", DESK + "verdict.py",
     'base + ":" + SIGNERS', 'head + ":" + SIGNERS', "tests", "test_verdict"),
    ("Code hides beside verdicts", DESK + "verdict.py",
     'if not NAME.fullmatch(name.removeprefix(FOLDER + "/")) or', "if", "tests", "test_verdict"),
    ("Verdict ignores indentation changes", DESK + "verdict.py",
     "else line) +", 'else b"".join(line.split())) +', "tests", "test_verdict"),
]


def run(root, folder, module):
    return subprocess.run([sys.executable, "-W", "ignore", "-m", "unittest", "-q", module],
                          cwd=root / folder, capture_output=True, text=True, timeout=180)


def plant(bug):
    name, file, original, planted, folder, module = bug
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp, "repo")
        shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns(".git", "node_modules", "__pycache__", "release", "dist"))
        source = (root / file).read_text()
        if source.count(original) != 1:
            return name, "outdated row, update " + file
        changed = source.replace(original, planted)
        compile(changed, file, "exec")
        (root / file).write_text(changed)
        result = run(root, folder, module)
    # A crash before the tests run must not count as a catch.
    return name, "caught" if result.returncode and "\nFAILED (" in result.stderr else "MISSED"


def main():
    for folder, module in sorted({bug[4:] for bug in BUGS}):
        result = run(ROOT, folder, module)
        if result.returncode:
            sys.exit(f"{module} fails before any bug is planted\n{result.stderr[-2000:]}")
    with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        results = list(pool.map(plant, BUGS))
    for name, outcome in results:
        print(f"{outcome:8} {name}")
    caught = sum(outcome == "caught" for _, outcome in results)
    print(f"{caught} of {len(BUGS)} planted bugs caught")
    return int(caught != len(BUGS))


if __name__ == "__main__":
    sys.exit(main())
