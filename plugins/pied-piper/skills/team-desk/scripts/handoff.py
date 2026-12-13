"""Prepare or inspect a portable developer-to-design brief without network access."""

import argparse
import html
import json
import os
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
LIMIT = 750000
CONTEXT = {
    "feature": "Feature",
    "title": "Title",
    "revision": "Source revisions",
    "contact": "Who can clarify",
    "audience": "Who",
    "task": "User task",
    "current": "Today",
    "success": "Success looks like",
    "scope": "Scope and exclusions",
    "rollout": "Release and permissions",
}
LISTS = {
    "constraints": "Constraints",
    "decisions": "Decisions and overrides",
    "questions": "Open questions for design",
    "checks": "Acceptance scenarios",
    "references": "Supporting material",
}
API = (
    "operation",
    "method",
    "route",
    "evidence",
    "source",
    "access",
    "fields",
    "examples",
    "blocks",
    "recovery",
)
SECRET = re.compile(
    r"(?i)bearer\s+\S+|-----BEGIN [A-Z ]*PRIVATE KEY|(?:sk-|ghp_|github_pat_)[a-z0-9_-]{12,}|(?:password|api[_-]?key|secret|token)\s*[:=]\s*\S+|https?://[^\s]*[?@]|[\w.+-]+@[\w.-]+\.[a-z]{2,}"
)
SENSITIVE = re.compile(
    r"authorization|cookie|password|passwd|secret|token|apikey|privatekey|rawbody|rawheaders|sessionid|email|phone",
    re.I,
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def line(s):
    require(
        isinstance(s, str) and 0 < len(s) <= 800 and s.strip() and s.isprintable(),
        "Expected a short single line",
    )
    require(
        not SECRET.search(s),
        "Remove potential credentials, contact data or private URL parameters",
    )


def scan(value, depth=0):
    require(depth < 14, "Structure too deep")
    if isinstance(value, dict):
        for k, v in value.items():
            line(k)
            require(
                not SENSITIVE.search(re.sub("[^A-Za-z]", "", k)),
                "Remove potentially sensitive keys",
            )
            scan(v, depth + 1)
    elif isinstance(value, list):
        for v in value:
            scan(v, depth + 1)
    elif isinstance(value, str):
        if value:
            line(value)
    elif isinstance(value, float):
        require(abs(value) < float("inf"), "Non-finite value")


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "Duplicate JSON key")
    return dict(pairs)


def load(path):
    with Path(path).open("rb") as f:
        raw = f.read(LIMIT + 1)
    require(len(raw) <= LIMIT, "File exceeds 750 KB")
    return json.loads(raw, object_pairs_hook=unique)


def dump(data):
    return json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def fields(item, keys):
    require(
        isinstance(item, dict) and set(item) == set(keys),
        "Expected exactly " + ", ".join(keys),
    )


def items(xs):
    require(
        isinstance(xs, list) and len(xs) <= 100, "Expected an array of up to 100 items"
    )
    return xs


def order_issues(order):
    return runpy.run_path(str(HERE / "quality.py"))["check_order"](order["trace"])


def validate(data):
    fields(data, ["version", *CONTEXT, *LISTS, "components", "api", "capture", "order"])
    require(
        type(data["version"]) is int and data["version"] == 1,
        "Unsupported handoff version",
    )
    scan(data)
    for k in CONTEXT:
        line(data[k])
    require(
        len(data["task"]) <= 600, "Task must fit one room question (600 characters)"
    )
    require(
        re.fullmatch(r"[\w-]{1,64}", data["feature"], re.ASCII), "Invalid feature key"
    )
    for k in LISTS:
        for value in items(data[k]):
            line(value)
    for c in items(data["components"]):
        fields(c, ["path", "use", "states"])
        for value in c.values():
            line(value)
        path = Path(c["path"])
        require(
            not path.is_absolute()
            and ".." not in path.parts
            and "\\" not in c["path"]
            and "components" in path.parts[:-1],
            "Use a relative components/ source path",
        )
    names = set()
    for api in items(data["api"]):
        fields(api, API)
        for k in (
            "operation",
            "method",
            "route",
            "evidence",
            "source",
            "access",
            "recovery",
        ):
            line(api[k])
        op = api["operation"]
        require(
            re.fullmatch(r"[A-Za-z]\w{0,47}", op, re.ASCII) and op not in names,
            "Use distinct operation names",
        )
        names.add(op)
        require(
            api["method"]
            in ("POST", "GET", "PUT", "PATCH", "DELETE", "SSE", "WS", "RPC", "UNKNOWN"),
            "Invalid method",
        )
        require(
            re.fullmatch(r"/(?!/)[a-zA-Z0-9_.:{}\/-]*|unknown", api["route"]),
            "Use a route template without host or query",
        )
        require(
            api["evidence"]
            in ("observed", "documented", "proposed", "unknown", "synthetic"),
            "Label API provenance",
        )
        for field in items(api["fields"]):
            line(field)
        for case in items(api["examples"]):
            fields(case, ["state", "request", "status", "response", "ux"])
            line(case["state"])
            line(case["ux"])
            code = case["status"]
            require(
                code is None or type(code) is int and 100 <= code <= 599,
                "Invalid response status",
            )
        for block in items(api["blocks"]):
            fields(block, ["block", "event", "experience"])
            for value in block.values():
                line(value)
    order = data["order"]
    if order is not None:
        fields(order, ["operation", "source", "trace"])
        line(order["operation"])
        line(order["source"])
        require(order["operation"] in names, "Unknown ordered operation")
        order_issues(order)
    capture = data["capture"]
    if capture is not None:
        fields(capture, ["schema", "events", "source"])
        line(capture["source"])
        require(
            isinstance(capture["schema"], dict) and set(capture["schema"]) <= names,
            "Trace operation outside the brief",
        )
        require(
            all(
                isinstance(v, list) and all(isinstance(x, str) for x in v)
                for v in capture["schema"].values()
            ),
            "Invalid capture schema",
        )
        runpy.run_path(str(HERE / "ux.py"))["validate"](
            capture["events"], capture["schema"]
        )
    require(len(dump(data).encode()) <= LIMIT, "Export exceeds 750 KB")
    return data


def plain(s):
    return re.sub(
        r"([\\\x60*_[\]{}()#+!|~])", r"\\\1", html.escape(str(s), quote=False)
    )


def render(data):
    validate(data)
    lines = [
        "# " + plain(data["feature"]) + " · " + plain(data["title"]),
        "",
        "Developer brief · Design and research decisions remain open.",
        "",
    ]
    for key, label in CONTEXT.items():
        if key not in ("title", "feature"):
            lines.extend(["**" + label + "** — " + plain(data[key]), ""])

    def section(label):
        lines.extend(["## " + label, ""])

    def bullets(label, values):
        section(label)
        lines.extend(["- " + plain(v) for v in values] or ["No entries supplied."])
        lines.append("")

    for k in ("questions", "constraints", "decisions"):
        bullets(LISTS[k], data[k])
    section("Components to consider")
    for c in data["components"]:
        lines.append(
            "- "
            + plain(c["path"])
            + " — "
            + plain(c["use"])
            + " · "
            + plain(c["states"])
        )
    if not data["components"]:
        lines.append("Component mapping still needed.")
    lines.append("")
    section("API capabilities")
    if not data["api"]:
        lines.extend(["No contract supplied. Verify actions before prototyping.", ""])
    for a in data["api"]:
        lines.extend(
            [
                "### " + plain(a["operation"]) + " · " + plain(a["evidence"]),
                "",
                plain(a["method"] + " " + a["route"]) + " · " + plain(a["source"]),
                "",
                "**Access** — " + plain(a["access"]),
                "",
                "**Failure and recovery** — " + plain(a["recovery"]),
                "",
            ]
        )
        lines.extend(
            ["- " + plain(f) for f in a["fields"]] or ["Field definitions missing."]
        )
        lines.append("")
        if a["blocks"]:
            lines.extend(
                [
                    "**Expected sequence** · Keep updates in their original slots. Verify actual delivery and perception separately.",
                    "",
                ]
            )
            for n, b in enumerate(a["blocks"], 1):
                lines.append(
                    f"{n}. "
                    + plain(b["block"] + " · " + b["event"] + " — " + b["experience"])
                )
            lines.append("")
        if not a["examples"]:
            lines.extend(["No synthetic scenarios supplied.", ""])
        for case in a["examples"]:
            lines.extend(
                [
                    "**"
                    + plain(case["state"])
                    + "** · "
                    + str(case["status"] or "No HTTP status")
                    + " — "
                    + plain(case["ux"]),
                    "",
                    "Synthetic request and response",
                    "",
                    "~~~json",
                    dump({k: case[k] for k in ("request", "response")}).rstrip(),
                    "~~~",
                    "",
                ]
            )
    section("Development evidence")
    if data["capture"]:
        c = data["capture"]
        lines.extend(
            [
                plain(c["source"])
                + " · Field types only. State labels are supplied by the application.",
                "",
            ]
        )
        for n, e in enumerate(c["events"], 1):
            shape = ", ".join(k + "=" + v for k, v in e["fields"].items())
            lines.append(
                f"{n}. "
                + plain(
                    f'{e["operation"]} · {e["state"]} · {e["status"] or "–"} · {e["timing"]} · {shape}'
                )
            )
    else:
        lines.append(
            "No observed trace attached. Examples and expected sequences are illustrative."
        )
    lines.append("")
    section("Delivery and reading order")
    order = data["order"]
    if order:
        issues = order_issues(order)
        lines.extend([plain(order["operation"] + " · " + order["source"]), ""])
        lines.extend(
            ["- " + plain(i) for i in issues]
            or [
                "Event order, visible layout and reading order match the submitted trace. Human comprehension still needs testing."
            ]
        )
        lines.append("")
    else:
        lines.extend(
            [
                "No order audit supplied. Verify what users see and hear, including late updates and failures.",
                "",
            ]
        )
    for k in ("checks", "references"):
        bullets(LISTS[k], data[k])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("export", "read"):
        p = sub.add_parser(name)
        p.add_argument("file", type=Path)
        if name == "export":
            p.add_argument("--out", type=Path, required=True)
            p.add_argument("--events", type=Path)
            p.add_argument("--schema", type=Path)
            p.add_argument("--source")
            p.add_argument("--ui", type=Path)
            p.add_argument("--order", type=Path)
    args = parser.parse_args()
    data = validate(load(args.file))
    if args.action == "read":
        print(render(data))
        return
    if args.events or args.schema or args.source:
        require(
            args.events and args.schema and args.source and data["capture"] is None,
            "Supply events, schema and source together on a brief without a trace",
        )
        data["capture"] = dict(
            events=load(args.events), schema=load(args.schema), source=args.source
        )
    if args.order:
        require(data["order"] is None, "This brief already includes an order audit")
        data["order"] = load(args.order)
    if args.ui:
        root = args.ui.resolve(strict=True)
        for c in data["components"]:
            location = (root / c["path"]).resolve(strict=True)
            require(
                location.is_file() and location.is_relative_to(root),
                "Component outside UI checkout",
            )
    summary = render(data)
    os.umask(0o077)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "handoff.json").write_text(dump(data), encoding="utf-8")
    (args.out / "README.md").write_text(summary, encoding="utf-8")
    print("Review both files before sharing:", args.out)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RecursionError, TypeError) as e:
        print("Cannot prepare brief:", e, file=sys.stderr)
        sys.exit(2)
