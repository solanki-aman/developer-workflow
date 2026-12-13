"""Local, named research sessions. No network or repository writes."""

import argparse, json, os, re, sqlite3, sys, runpy, hashlib
from pathlib import Path

states = "loading partial success empty conflict denied error cancelled".split()
types = "absent null string boolean number object array empty-array".split()


def validate(events, schema):
    if (
        not isinstance(events, list)
        or not 1 <= len(events) <= 100
        or not isinstance(schema, dict)
    ):
        raise ValueError("Expected 1–100 events and an approved schema")
    for event in events:
        if not isinstance(event, dict) or set(event) != {
            "operation",
            "state",
            "status",
            "fields",
            "timing",
        }:
            raise ValueError("Unexpected event data")
        op = event["operation"]
        fields = event["fields"]
        if (
            not isinstance(op, str)
            or not isinstance(schema.get(op), list)
            or not isinstance(fields, dict)
            or set(schema[op]) != set(fields)
            or len(fields) > 60
        ):
            raise ValueError("Unknown operation or field")
        if not all(
            re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,47}", label)
            for label in [op, *fields]
        ):
            raise ValueError("Use schema labels only")
        if (
            event["state"] not in states
            or event["timing"] not in ["unknown", "fast", "moderate", "slow"]
            or any(t not in types for t in fields.values())
        ):
            raise ValueError("Expected only states, timing buckets and types")
        code = event["status"]
        if code is not None and (type(code) != int or not 100 <= code <= 599):
            raise ValueError("Invalid HTTP status")
    return events


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "action",
        choices=["create", "attach", "capture", "option", "observe", "choose", "show"],
    )
    p.add_argument("room")
    p.add_argument("--home", type=Path, default=Path.home() / ".pied-piper")
    p.add_argument("--user", default=os.getenv("USER", "Researcher"))
    p.add_argument("--text")
    p.add_argument("--option", type=int)
    p.add_argument("--schema", type=Path)
    p.add_argument(
        "--handoff",
        type=Path,
        help="Optional reviewed handoff.json for create or attach",
    )
    args = p.parse_args()
    brief = None
    if args.action == "attach" and not args.handoff:
        p.error("Specify --handoff FILE")
    if args.handoff:
        if args.action not in ("create", "attach"):
            p.error("Only create or attach accepts a handoff")
        helpers = runpy.run_path(str(Path(__file__).with_name("handoff.py")))
        data = helpers["validate"](helpers["load"](args.handoff))
        digest = hashlib.sha256(helpers["dump"](data).encode()).hexdigest()[:12]
        brief = "Developer input · " + digest + "\n" + helpers["render"](data)
        if not args.text:
            args.text = data["task"]
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", args.room):
        p.error("Use a short room key")
    if not args.user.strip() or not args.user.isprintable() or len(args.user) > 80:
        p.error("Provide a short display name")
    os.umask(0o077)
    args.home.mkdir(mode=0o700, parents=True, exist_ok=True)
    with sqlite3.connect(args.home / "research.sqlite") as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS entries(room TEXT,kind TEXT,actor TEXT,body TEXT)"
        )
        db.execute("BEGIN IMMEDIATE")
        rows = db.execute(
            "SELECT kind,actor,body FROM entries WHERE room=? ORDER BY rowid",
            (args.room,),
        ).fetchall()
        if bool(rows) == (args.action == "create"):
            p.error("Create a new room or select an existing room")
        options = [text for kind, _, text in rows if kind == "option"]
        if brief and any(kind == "handoff" and body == brief for kind, _, body in rows):
            p.error("This handoff is already attached")
        if args.action == "attach":
            db.execute(
                "INSERT INTO entries VALUES (?,?,?,?)",
                (args.room, "handoff", args.user, brief),
            )
            print(args.room, "attached", digest)
            return
        if args.action == "show":
            print("#", args.room)
            observed = {}
            n = 0
            for kind, user, text in rows:
                if kind == "handoff":
                    print(text)
                elif kind == "capture":
                    for event in json.loads(text):
                        observed.setdefault(event["operation"], set()).add(
                            event["state"]
                        )
                        fields = ", ".join(
                            k + "=" + v for k, v in event["fields"].items()
                        )
                        print(
                            "-",
                            event["operation"],
                            event["state"],
                            event["status"] or "–",
                            event["timing"],
                            fields,
                        )
                else:
                    if kind == "option":
                        n += 1
                    print(
                        "-",
                        user,
                        kind + (" " + str(n) if kind == "option" else ""),
                        "·",
                        text,
                    )
            if not observed:
                print("No independent room capture yet.")
            for op, seen in observed.items():
                print(
                    "Unobserved for",
                    op,
                    "·",
                    ", ".join(sorted(set(states) - seen)) or "none",
                )
            return
        if args.action == "capture":
            if not args.schema or args.schema.stat().st_size > 64000:
                p.error("Supply a small approved schema")
            raw = sys.stdin.buffer.read(256001)
            if len(raw) > 256000:
                p.error("Trace exceeds 256 KB")
            text = json.dumps(
                validate(json.loads(raw), json.loads(args.schema.read_text()))
            )
        else:
            text = (args.text or "").strip()
            if not text or len(text) > 600 or not text.isprintable():
                p.error("Use a short, sanitized single line")
            if args.action == "option" and text in options:
                p.error("Use a distinct option")
            if args.action == "choose":
                if (
                    len(options) < 2
                    or not args.option
                    or not 1 <= args.option <= len(options)
                ):
                    p.error("Compare at least two options and choose by number")
                if not all(
                    any(row[0] == k for row in rows) for k in ("capture", "observe")
                ):
                    p.error("Capture evidence and record a research observation first")
                text = f"Option {args.option} · {text}"
        db.execute(
            "INSERT INTO entries VALUES (?,?,?,?)",
            (args.room, args.action, args.user, text),
        )
        if brief:
            db.execute(
                "INSERT INTO entries VALUES (?,?,?,?)",
                (args.room, "handoff", args.user, brief),
            )
        print(args.room, args.action, "recorded")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, OSError, sqlite3.Error, RecursionError) as e:
        print("Unable to record research:", e, file=sys.stderr)
        sys.exit(2)
