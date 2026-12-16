"""Read-only local review checks. Only an explicitly supplied profile provides external evidence."""

from collections import Counter, deque
from pathlib import Path
import hashlib
import json
import math
import re
import runpy
import subprocess

quality = runpy.run_path(str(Path(__file__).with_name("quality.py")))

METRICS = {
    "p95_ms": "p95 latency (ms)",
    "db_calls": "DB calls / request",
    "peak_mb": "Peak memory (MB)",
    "tokens": "Tokens / request",
}
PATTERNS = {
    "retry": "Check idempotency before retrying. Keep the original version precondition on a retry.",
    "cache": "Look for an existing cache-aside helper and confirm its invalidation policy.",
    "batch": "Check the existing batching layer and its per-request limits.",
    "lock": "Compare optimistic concurrency with the existing locking strategy.",
    "poll": "Check whether an existing event subscription can replace polling.",
}
DEF = r"(?:async\s+)?(?:def|function|class|func|fn|const|let|type|interface)\s+([a-zA-Z_]\w{3,80})"
DECL = re.compile(
    r"^\+\s*(?:(?:export|public|private|static|default|pub)\s+)*" + DEF, re.M
)


def load_config(path):
    if not path:
        return {}
    if not path.is_file() or path.stat().st_size > 1_000_000:
        raise ValueError("Expected a JSON profile under 1 MB")
    data = json.loads(path.read_text(encoding="utf-8"), parse_constant=lambda _: None)
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")
    for key in ("dependencies", "history", "cases"):
        if not isinstance(data.get(key, []), list):
            raise ValueError("Expected a list for " + key)
    for pair in data.get("dependencies", []):
        if (
            not isinstance(pair, list)
            or len(pair) != 2
            or not all(isinstance(x, str) and ":" in x for x in pair)
        ):
            raise ValueError("Expected pairs of repo:path names")
    for item in data.get("history", []):
        if not isinstance(item, dict) or not all(
            isinstance(item.get(k), str) for k in ("path", "source", "text")
        ):
            raise ValueError("History needs path, source and text")
    for item in data.get("cases", []):
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("name"), str)
            or not all(k in item for k in ("request", "expected", "observed"))
        ):
            raise ValueError("Cases need name, request, expected and observed")
    if not isinstance(data.get("performance", {}), dict):
        raise ValueError("Expected a performance object")
    return data


def impact(files, edges):
    graph = {}
    for src, dst in edges:
        graph.setdefault(src, []).append(dst)
    queue = deque(sorted(files))
    seen = set(files)
    routes = []
    while queue:
        node = queue.popleft()
        for child in graph.get(node, []):
            if child in seen:
                continue
            seen.add(child)
            routes.append([node, child])
            queue.append(child)
    return routes


def number(x):
    return type(x) in (int, float) and 0 <= x <= 1e15 and math.isfinite(x)


def budgets(perf):
    base, head, limits = (perf.get(k, {}) for k in ("base", "head", "max_increase"))
    if not all(isinstance(s, dict) for s in (base, head, limits)):
        raise ValueError("Invalid performance profile")
    same = (
        isinstance(base.get("workload"), str)
        and bool(base["workload"].strip())
        and base["workload"] == head.get("workload")
    )
    result = []
    for key, label in METRICS.items():
        a, b, limit = base.get(key), head.get(key), limits.get(key)
        status = "unknown"
        if same and all(number(v) for v in (a, b, limit)):
            status = (
                "fail"
                if b > a + limit
                and not math.isclose(b, a + limit, rel_tol=0, abs_tol=1e-9)
                else "pass"
            )
        result.append(
            dict(
                key=key,
                label=label,
                base=a if number(a) else None,
                head=b if number(b) else None,
                limit=limit if number(limit) else None,
                status=status,
            )
        )
    return result


def git_lines(root, *args):
    cp = subprocess.run(
        [
            "git",
            "--no-pager",
            "--literal-pathspecs",
            "-C",
            str(root),
            "-c",
            "core.fsmonitor=false",
            *args,
        ],
        capture_output=True,
        timeout=4,
    )
    if cp.returncode and not (args[0] == "grep" and cp.returncode == 1):
        raise ValueError("Git lookup failed")
    return cp.stdout.decode(errors="replace").splitlines()


def research(repos, locations):
    """Read base history and find names already defined in a base checkout."""
    names = sorted(set(n for r in repos for n in DECL.findall(r.get("diff", ""))))
    history, similar, gaps = [], [], []
    if len(names) > 24:
        gaps.append("Only the first 24 new declaration names were searched.")
    for alias, folder, _ in locations:
        repo = next((r for r in repos if r["repo"] == alias), None)
        if not repo or repo.get("error"):
            continue
        try:
            files = repo["files"][:32]
            if len(repo["files"]) > 32:
                gaps.append(alias + " · history limited to 32 files")
            if files:
                lines = git_lines(
                    folder,
                    "log",
                    "--no-show-signature",
                    "-n",
                    "6",
                    "--format=%h %as %s",
                    "HEAD",
                    "--",
                    *files,
                )
                history.extend({"source": alias, "text": line[:300]} for line in lines)
            if names:
                expr = (
                    r"(def|function|class|func|fn|const|let|type|interface)[[:space:]]+("
                    + "|".join(names[:24])
                    + r")([^[:alnum:]_]|$)"
                )
                hits = git_lines(
                    folder,
                    "grep",
                    "-n",
                    "-I",
                    "-E",
                    "--no-color",
                    "-e",
                    expr,
                    repo["base"],
                    "--",
                )
                if len(hits) > 40:
                    gaps.append(alias + " · showing the first 40 declaration matches")
                for hit in hits[:40]:
                    _, path, lineno, code = hit.split(":", 3)
                    m = re.search(DEF, code)
                    if m and m[1] in names[:24]:
                        similar.append(
                            {
                                "name": m[1],
                                "source": f"{alias}:{path}:{lineno} @ {repo['base']}",
                            }
                        )
        except (ValueError, OSError, subprocess.SubprocessError):
            gaps.append(alias + " · Git history or reuse lookup incomplete")
    return history, similar, gaps


def fingerprint(repos):
    return hashlib.sha256(
        json.dumps(sorted(repos, key=lambda r: r["repo"]), sort_keys=True).encode()
    ).hexdigest()


def complete(repos):
    return bool(repos) and all(r.get("head") and not r.get("error") and not r.get("truncated")
        and "Binary files " not in r.get("diff", "") and "\ufffd" not in r.get("diff","") for r in repos)


def inspect(repos, locations, config, demo=False):
    files = {r["repo"] + ":" + f for r in repos for f in r["files"]}
    routes = impact(files, config.get("dependencies", []))
    history, similar, gaps = research(repos, locations)
    candidates = []
    symbols = config.get("symbols", {})
    if (
        not isinstance(symbols, dict)
        or len(symbols) > 12
        or any(
            not isinstance(v, str)
            or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.:/-]{3,79}", v)
            for v in symbols.values()
        )
    ):
        raise ValueError("Use up to 12 repo:path to contract identifier mappings")
    affected = files | {dst for _, dst in routes}
    for source, token in symbols.items():
        if source not in affected:
            continue
        for alias, root, _ in locations:
            try:
                hits = git_lines(root, "grep", "-I", "-l", "-F", "-e", token, "--")
            except (ValueError, OSError, subprocess.SubprocessError):
                gaps.append(alias + " · contract lookup incomplete")
                continue
            if len(hits) > 30:
                gaps.append(alias + " · contract matches limited to 30")
            for hit in hits[:30]:
                path = alias + ":" + hit
                if path != source and path not in affected:
                    candidates.append(dict(source=source, consumer=path, symbol=token))

    if not repos:
        gaps.append("No Git checkouts connected.")
    for r in repos:
        if r.get("error"):
            gaps.append(r["repo"] + " · checkout unavailable")
        if r.get("truncated"):
            gaps.append(r["repo"] + " · partial diff")
    if not config.get("dependencies"):
        gaps.append("No dependency map. Transitive impact is unknown.")
    elif not demo:
        mapped = {node for pair in config["dependencies"] for node in pair}
        if files - mapped:
            gaps.append(
                f"{len(files-mapped)} changed paths are outside the dependency map."
            )
        connected = {r["repo"] for r in repos if not r.get("error")}
        for name in sorted({dst.split(":", 1)[0] for _, dst in routes} - connected):
            gaps.append(f"{name} · downstream checkout missing")
    affected = files | {dst for _, dst in routes}
    history.extend(
        {"source": h["source"], "text": h["text"]}
        for h in config.get("history", [])
        if h["path"] in affected
    )
    if demo:
        similar.append(
            {"name": "retry_save", "source": "client:conflicts.py:18 · example"}
        )
    text = " ".join(
        line
        for r in repos
        for line in r.get("diff", "").splitlines()
        if line.startswith("+") and not line.startswith("+++")
    ).lower()
    patterns = [v for k, v in PATTERNS.items() if k in text or (demo and k == "retry")]
    snapshot = fingerprint(repos)
    valid_scope = complete(repos)
    if not demo and repos and not valid_scope:
        gaps.append("Incomplete tracked diff. Check unavailable, binary or truncated files.")
    expected = config.get("snapshot")
    if not demo and expected and expected != snapshot:
        gaps.append(
            "Profile snapshot is stale. Refresh the measurements and cases for this diff."
        )
        config = {}
    elif (
        not demo and not expected and (config.get("performance") or config.get("cases"))
    ):
        gaps.append(
            "Supplied measurements or cases are not tied to this diff. Verify the snapshot."
        )
    if not config.get("cases"):
        gaps.append("No request and response cases supplied.")
    perf = config.get("performance", {})
    metrics = budgets(perf)
    findings = []

    def add(topic, text, source):
        key = hashlib.sha256(
            json.dumps([topic, text, source, snapshot], ensure_ascii=True).encode()
        ).hexdigest()[:24]
        findings.append(dict(key=key, topic=topic, text=text, source=source))

    if "order" in config:
        for issue in quality["check_order"](config["order"]):
            add("order", issue, "stream")
    rollout = None
    if "rollout" in config:
        rollout = quality["rollout"](config["rollout"])
        for issue in rollout["issues"]:
            add("rollout", issue, rollout["scope"])
    for repo in repos:
        for finding in quality["conventions"](repo):
            add(*finding)
    for m in metrics:
        if m["status"] == "fail":
            add(
                "performance",
                f"{m['label']} rose from {m['base']} to {m['head']}. Allowed increase {m['limit']}.",
                perf["head"]["workload"],
            )
    if any(m["status"] == "unknown" for m in metrics):
        gaps.append(
            "Supply the same workload, both measurements and a limit for each metric."
        )
    for r in repos:
        for line in r.get("diff", "").splitlines():
            if line.startswith("+") and re.search(
                r"^\+\s*(?:it|test|describe)\.only\s*\(", line
            ):
                add(
                    "tests",
                    "A focused test may skip the rest of the suite.",
                    r["repo"] + " · " + line[1:].strip()[:100],
                )
                break
    cases = []
    for index, case in enumerate(config.get("cases", [])):
        status = (
            "pass"
            if json.dumps(case["expected"], sort_keys=True)
            == json.dumps(case["observed"], sort_keys=True)
            else "fail"
        )
        cases.append(
            {k: case[k] for k in ("name", "request", "expected", "observed")}
            | {"status": status}
        )
        if status == "fail":
            add(
                "contract",
                "Expected " + json.dumps(case["expected"], ensure_ascii=False)[:180]
                + " · observed " + json.dumps(case["observed"], ensure_ascii=False)[:180],
                case["name"],
            )
            findings[-1]["case_index"] = index
    evidence = {"Verified": [], "Failed": [], "Untested": list(gaps)}
    bound = demo or (valid_scope and expected == snapshot)
    for entry in metrics + cases:
        name = entry.get("label") or entry.get("name")
        if entry["status"] == "pass" and bound:
            evidence["Verified"].append(name + " · supplied comparison")
        elif entry["status"] != "fail":
            evidence["Untested"].append(name + " · missing or unbound evidence")
    for f in findings:
        evidence["Failed"].append(f["source"] + " · " + f["text"])
    if routes:
        evidence["Untested"].append("Runtime behavior of mapped callers, including automatic retries")
    if demo:
        evidence["Untested"].append("Concurrent writes and persistence in a real database")
    return dict(
        evidence=evidence,
        snapshot=snapshot,
        complete=valid_scope,
        history=history,
        similar=similar,
        gaps=gaps,
        patterns=patterns,
        files=sorted(files),
        routes=routes,
        edges=[pair for pair in config.get("dependencies",[]) if pair[0] in affected],
        candidates=candidates,
        rollout=rollout,
        metrics=metrics,
        cases=cases,
        findings=findings,
    )


def feedback(rows, user):
    """One latest rating per finding and feature. A dismissal is not a false positive."""
    personal = [e for e in rows if e["actor"] == user]
    rated = {(e["feature"], e["key"]): e for e in personal if e["kind"] == "rating"}
    counts = Counter(e["outcome"] for e in rated.values())
    misses = [e for e in personal if e["kind"] == "miss"]
    topics = Counter(
        e["topic"].casefold()
        for e in [*rated.values(), *misses]
        if e.get("outcome", "useful") == "useful"
    )
    return dict(
        counts=dict(counts),
        misses=len(misses),
        rated=list(rated.values()),
        recurring=[{"topic": k, "count": n} for k, n in topics.most_common() if n >= 2],
    )
