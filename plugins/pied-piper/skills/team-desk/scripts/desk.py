"""Pied Piper · inline team and review context. Use --dashboard for the optional browser."""

import argparse
import json
import math
import os
import re
import runpy
import hashlib
import secrets
import sqlite3
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"
review = runpy.run_path(str(Path(__file__).with_name("review.py")))
memory = runpy.run_path(str(Path(__file__).with_name("memory.py")))
dots = runpy.run_path(str(Path(__file__).with_name("dots.py")))
team = runpy.run_path(str(Path(__file__).with_name("team.py")))
FIELDS = {
    "rejected": "text reason",
    "incident": "text ref evidence",
    "lesson": "text ref evidence",
    "practice": "topic status",
    "rating": "key text topic outcome reason",
    "miss": "text topic evidence",
    "proposal": "text reason",
    "verdict": "ref outcome reason",
    "checkpoint": "text nextStep",
    "preference": "mode",
    "feature": "text",
    "question": "text owner",
    "review": "text owner",
    "answer": "text ref",
    "decision": "text reason",
    "claim": "text",
    "release": "text",
    "check": "text status",
    "activity": "text",
    "chat": "text",
    "note": "text ref",
    "fork": "text ref",
    "trial": "text ref workload p95 tests complexity reuse",
    "choose": "ref reason",
    "usage": "tokens cost used window",
}
REPLAY = {
    "rejected", "incident", "lesson",
    "decision",
    "choose",
    "question",
    "answer",
    "review",
    "trial",
    "check",
    "activity",
    "fork",
}
NUMBERS = {"tokens", "cost", "used", "window", "p95"}


def clean(value, limit=1500):
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value) > limit
        or "\x00" in value
    ):
        raise ValueError(f"Provide 1–{limit} characters")
    return value.strip()


def validate(item):
    if (
        not isinstance(item, dict)
        or not isinstance(item.get("kind"), str)
        or item["kind"] not in FIELDS
    ):
        raise ValueError("Unknown event")
    if item["kind"] == "trial" and "samples" in item:
        samples = item["samples"]
        if (
            not isinstance(samples, list)
            or not 20 <= len(samples) <= 100000
            or not all(type(n) in (float, int) and 0 <= n <= 1e12 for n in samples)
        ):
            raise ValueError("Provide 20–100000 valid millisecond samples")
        item = {**item, "p95": sorted(samples)[math.ceil(0.95 * len(samples)) - 1]}
    keys = FIELDS[item["kind"]].split()
    data = {"kind": item["kind"], "feature": clean(item.get("feature"), 64)}
    for key in keys:
        raw = (
            clean(str(item.get(key, "")), 100 if key in {"owner", "ref"} else 1500)
            if isinstance(item.get(key), (int, float, str))
            else clean(None)
        )
        if key in NUMBERS:
            value = float(raw)
            if (
                not math.isfinite(value)
                or value < 0
                or value > 1e12
                or (key in {"used", "window", "tokens"} and not value.is_integer())
            ):
                raise ValueError(
                    "Use nonnegative finite measurements and whole token counts"
                )
            data[key] = value
        else:
            data[key] = raw
    options = {
        "rating": ("outcome", {"useful", "dismissed", "incorrect"}),
        "verdict": ("outcome", {"approved", "declined"}),
        "preference": ("mode", {"plain", "valley"}),
    }
    if data["kind"] in options:
        field, values = options[data["kind"]]
        if data[field] not in values:
            raise ValueError("Invalid selection")
    if data["kind"] == "usage" and (
        not data["window"] or data["used"] > data["window"]
    ):
        raise ValueError("Invalid context window")
    if "status" in data and data["status"] not in ("pass", "fail", "pending"):
        raise ValueError("Choose pass, fail or pending")
    if data["kind"] in ("claim", "release"):
        if not re.fullmatch(r"[^:\s]+:.{1,400}", data["text"]):
            raise ValueError("Use repo:path or contract:name")
    return data


class Journal:
    def __init__(self, path):
        self.path = path
        with self.connect() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS log (seq INTEGER PRIMARY KEY, body TEXT NOT NULL)"
            )

    def connect(self):
        return sqlite3.connect(self.path, timeout=5)

    def events(self, db=None):
        if db is None:
            with self.connect() as conn:
                return self.events(conn)
        return [
            json.loads(row[0])
            for row in db.execute("SELECT body FROM log ORDER BY seq")
        ]

    def add(self, item, actor, *, receipt=None):
        data = validate(item)
        if receipt is not None and data["kind"] == "check":
            data["receipt"] = receipt
        data.update(
            id=uuid.uuid4().hex,
            at=datetime.now(timezone.utc).isoformat(),
            actor=clean(actor, 100),
        )
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            rows = [r for r in self.events(db) if r["feature"] == data["feature"]]
            kind = data["kind"]
            if (kind == "feature") == bool(rows):
                raise ValueError(
                    "Feature already exists" if rows else "Create this feature first"
                )
            if "ref" in data:
                target = next((r for r in rows if r["id"] == data["ref"]), None)
                allowed = {
                    "incident": ["decision","choose","check"],
                    "lesson": ["incident"],
                    "fork": ["feature", "decision", "question", "review", "fork"],
                    "answer": ["question", "review"],
                    "verdict": ["proposal"],
                    "trial": ["fork"],
                    "note": ["fork"],
                    "choose": ["trial"],
                }[kind]
                if not target and kind == "incident":
                    _, history = memory["read_board"](self.path, data["feature"], True)
                    target = next((x for x in history if x["id"] == data["ref"] and x["cardKind"] in ("Action","Decision")), None)
                    allowed.append("card")
                if not target or target["kind"] not in allowed:
                    raise ValueError("Invalid parent for this feature")
                if kind in ("answer", "verdict", "lesson") and any(
                    r["kind"] == kind and r["ref"] == target["id"] for r in rows
                ):
                    raise ValueError("Already answered. Refresh the desk.")
                if kind == "choose":
                    data["text"] = target["text"]
            if kind == "checkpoint":
                snapshot = analyze(rows, actor, data["feature"], [], {})
                data["open"] = [r["text"] for r in snapshot["inbox"]][:20]
                data["progress"] = [
                    r["text"]
                    for r in rows
                    if r["kind"] in {"check", "decision", "choose", "activity"}
                ][-5:]
            db.execute("INSERT INTO log(body) VALUES(?)", (json.dumps(data),))
        return data


def accept_cards(path,feature,entries):
    """Commit a reviewed local copy atomically. No linked canvas, chat or test status."""
    journal=Journal(path)
    with journal.connect() as db:
        db.execute("BEGIN IMMEDIATE")
        previous=[r for r in journal.events(db) if r["feature"]==feature]
        kinds={"Decision":dict(kind="decision",reason="Selected in Secure Space"),
            "Question":dict(kind="question",owner="Team"),"Action":dict(kind="check",status="pending")}
        def append(event):
            row=validate(dict(feature=feature,**event))
            row.update(actor="Secure Space",id=uuid.uuid4().hex,at=memory["now"]())
            db.execute("INSERT INTO log(body) VALUES(?)",(json.dumps(row),))
        if not previous:
            append(dict(kind="feature",text=feature))
        seen={(e["kind"],e.get("text")) for e in previous}
        count=0
        for entry in entries:
            item=dict(kinds[entry["kind"]],text=clean(entry["text"]))
            key=(item["kind"],item["text"])
            if key not in seen:
                append(item)
                seen.add(key)
                count+=1
        return dict(copied=count)


def git_snapshot(alias, folder, base):
    prefix = [
        "git",
        "--no-pager",
        "-C",
        str(folder),
        "-c",
        "core.fsmonitor=false",
        "-c",
        "color.ui=false",
    ]

    def read(*args):
        return subprocess.check_output(
            prefix + list(args), stderr=subprocess.DEVNULL, timeout=5
        )

    try:
        commit = (
            read("rev-parse", "--verify", "--end-of-options", base + "^{commit}")
            .decode()
            .strip()
        )
        anchor = read("merge-base", commit, "HEAD").decode().strip()
        args = ["diff", "--no-ext-diff", "--no-textconv", "--full-index"]
        files = (
            read(*args, "--name-only", "-z", anchor, "--")
            .decode(errors="replace")
            .split("\0")
        )
        # Cap patch output even when the checkout has huge generated files.
        with subprocess.Popen(
            prefix + args + ["--unified=2", anchor, "--"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        ) as proc:
            timer = threading.Timer(5, proc.kill)
            timer.start()
            try:
                patch = proc.stdout.read(96001)
            finally:
                timer.cancel()
            if len(patch) > 96000:
                proc.kill()
            elif proc.wait(timeout=5):
                raise ValueError()
        return {
            "repo": alias,
            "base": anchor[:10],
            "baseCommit": anchor,
            "targetCommit": commit,
            "head": read("rev-parse", "HEAD").decode().strip(),
            "files": [f for f in files if f],
            "diff": patch[:96000].decode(errors="replace"),
            "truncated": len(patch) > 96000,
        }
    except (ValueError, OSError, subprocess.SubprocessError):
        return {
            "repo": alias,
            "error": "Cannot compare this checkout with its base.",
            "files": [],
        }


def analyze(rows, actor, feature, repos, peer):
    inbox = []
    checks = {}
    claims = {}
    closed = {e["ref"] for e in rows if e["kind"] == "answer"}
    for e in rows:
        kind = e["kind"]
        if kind in ("question", "review") and e["id"] not in closed:
            inbox.append(e)
        if kind == "check":
            checks[e["feature"], e["text"]] = e
        if kind in ("claim", "release"):
            claims[e["feature"], e["actor"], e["text"]] = kind == "claim"
    inbox.extend(e for e in checks.values() if e["status"] != "pass")
    for msg in peer.get("messages", []):
        m = re.fullmatch(r"/(claim|release) ([^:\s]+:[^\n]{1,400})", msg["text"])
        if m:
            claims[feature, msg["actor"], m[2]] = m[1] == "claim"
    touched = {r["repo"] + ":" + f for r in repos for f in r["files"]}
    touched.update(
        path
        for (key, user, path), active in claims.items()
        if active and key == feature and user == actor
    )
    overlap = [
        {"feature": key, "actor": user, "text": path}
        for (key, user, path), active in claims.items()
        if active and path in touched and (key != feature or user != actor)
    ]
    mine = [
        e
        for e in inbox
        if e.get("owner", actor).casefold() in {actor.casefold(), "team"}
    ]
    here = [e for e in mine if e["feature"] == feature]
    if overlap:
        action = (
            "Coordinate with " + overlap[0]["actor"] + " on " + overlap[0]["text"],
            "Room",
        )
    elif any(r.get("error") for r in repos):
        action = ("Restore missing repository coverage", "Diff")
    elif here:
        action = ("Resolve " + here[0]["text"], "Brief")
    elif any(e["feature"] == feature and e not in mine for e in inbox):
        action = ("Follow up on the outstanding request", "Brief")
    elif any(r["files"] for r in repos):
        action = ("Inspect the working diff and run self-review", "Diff")
    elif not repos:
        action = ("Connect a checkout before reviewing", "Diff")
    else:
        action = ("Record the next design decision", "Memory")
    return {
        "inbox": inbox,
        "mine": [e["id"] for e in mine],
        "collisions": overlap,
        "next": action,
    }


def seed(j):
    def emit(kind, text, actor="Aman", feature="JIRA-203", **kw):
        return j.add(dict(feature=feature, kind=kind, text=text, **kw), actor)["id"]

    f = emit("feature", "Protect edits on retry")
    emit("feature", "Refresh changed dashboards", "Maya", "JIRA-205")
    emit(
        "decision",
        "Keep drafts after a version conflict",
        reason="An older edit must not replace a teammate’s saved title.",
    )
    emit(
        "decision",
        "Reuse the save event",
        "Maya",
        "JIRA-205",
        reason="Polling adds a network call to every open dashboard.",
    )
    emit("question", "Should the editor retry a rejected save?", "Maya", owner="Aman")
    emit("review", "Check the refresh subscriber", "Leo", "JIRA-205", owner="Aman")
    emit("check", "Two-tab regression", status="fail")
    emit("claim", "api:save.py")
    emit("claim", "api:save.py", "Maya", "JIRA-205")
    emit("chat", "Can you try the two-tab case?", "Maya")
    for name, p95, tests, complexity, reuse in [
        ("Ask before retry", 82, "12/12", "One dialog", "Conflict banner"),
        ("Automatic retry", 134, "11/12", "Two writes", "Retry helper"),
    ]:
        fork = emit("fork", name, ref=f)
        emit(
            "trial",
            name,
            ref=fork,
            workload="Two tabs · 100 saves",
            p95=p95,
            tests=tests,
            complexity=complexity,
            reuse=reuse,
        )
    emit("usage", "", tokens=14820, cost=0.23, used=11200, window=64000)
    emit("activity", "Compared two retry strategies against the same workload.")


class ChannelClient:
    """Connect only to the local team gateway. No ask, terminal or agent access operations."""

    def __init__(self, channel):
        self.channel = channel
        self.lock = threading.Lock()
        self.reset()

    def reset(self):
        with self.lock:
            self.data = {
                "status": "Offline" if self.channel else "Local",
                "channel": self.channel,
                "messages": [],
            }

    def socket(self):
        from websockets.sync.client import connect

        home = Path(os.environ.get("PIED_PIPER_GATEWAY_HOME", ""))
        if not home.is_absolute():
            raise ValueError("Set PIED_PIPER_GATEWAY_HOME to the absolute gateway state directory")
        token = (home / "host.token").read_text().strip()
        return connect(
            "ws://127.0.0.1:4140/ws",
            additional_headers={"Authorization": "Bearer " + token},
            open_timeout=4,
            close_timeout=1,
            proxy=None,
            max_size=8 * 1024 * 1024,
        )

    def request(self, ws, i, op, **fields):
        ws.send(
            json.dumps(
                {
                    "id": i,
                    "op": "channel",
                    "channel": self.channel,
                    "request": {"op": op, **fields},
                }
            )
        )

    def say(self, text):
        text = clean(text)
        if re.search(r"@[^\s@]", text):
            raise ValueError("Send plain text without @mentions")
        with self.socket() as ws:
            self.request(
                ws, 1, "say", author="", text=text, requestId=uuid.uuid4().hex
            )
            for _ in range(100):
                result = json.loads(ws.recv(timeout=5))
                if result.get("id") == 1 and "ok" in result:
                    if result["ok"]:
                        return
                    raise ValueError("Gateway rejected this message")
        raise ValueError("Missing receipt. Check the room before retrying.")

    def receive(self, frame):
        if frame.get("id") not in (1, 2):
            return
        if frame.get("ok") is False:
            raise ValueError("Gateway request failed")
        with self.lock:
            d = self.data
            if frame["id"] == 2 and frame.get("ok"):
                chats = frame["value"]["chats"]
                d["stats"] = [
                    {k: c[k] for k in ("usage", "context") if k in c} for c in chats
                ]
            event = frame.get("event", {})
            kind = event.get("kind")
            if kind == "live":
                d["status"] = "Live"
            if kind in ("caption", "recap"):
                d["caption"] = event["text"][:300]
            if (
                kind == "message"
                and not event.get("deleted")
                and not event.get("invoked")
            ):
                d["messages"].append(
                    {
                        "id": event["entry"],
                        "actor": event["author"],
                        "text": event["text"][:1500],
                    }
                )
                d["messages"] = d["messages"][-250:]
            if kind == "deleted":
                d["messages"] = [m for m in d["messages"] if m["id"] != event["entry"]]
            if kind == "edited":
                for m in d["messages"]:
                    if m["id"] == event["entry"]:
                        m["text"] = event["text"][:1500]

    def watch(self):
        while True:
            try:
                with self.socket() as ws:
                    self.request(ws, 1, "watch", actions=True, captions=True)
                    refresh = 0
                    while True:
                        if time.monotonic() >= refresh:
                            self.request(ws, 2, "info")
                            refresh = time.monotonic() + 15
                        try:
                            self.receive(json.loads(ws.recv(timeout=2)))
                        except TimeoutError:
                            continue
            except Exception:
                self.reset()
                time.sleep(5)

    def snapshot(self):
        with self.lock:
            return json.loads(json.dumps(self.data))


class Workspace:
    def __init__(self, journal, user, feature, repos, gateway, demo=False, profile=None):
        self.journal, self.user, self.feature = journal, user, feature
        self.team_lock = threading.Lock()
        self.locations, self.gateway, self.demo = repos, gateway, demo
        self.profile = ASSETS / "sample.json" if demo else profile
        self.board = self.contract = None
        self.previous = memory["lookup"](journal.path,feature,user,"baseline")
        self.visited = False
        self.last_change = None
        self.report = None
        self.pending = None
        self.cache = None
        self.lock = threading.Lock()

    def scan(self, repos):
        try:
            return review["inspect"](
                repos, self.locations, review["load_config"](self.profile), self.demo
            )
        except (OSError, ValueError, OverflowError, RecursionError):
            return {
                "error": "Invalid or unreadable review profile. Check the JSON and required fields."
            }

    def background(self, repos, key):
        result = self.scan(repos)
        with self.lock:
            if self.last_change == key:
                self.report = result
            self.pending = None

    def state(self, immediate=False):
        with self.lock:
            if immediate or not self.cache or time.monotonic() - self.cache[0] >= 3:
                repos = [git_snapshot(*r) for r in self.locations]
                if self.demo:
                    repos = [
                        dict(
                            repo="api",
                            base="example",
                            files=["save.py"],
                            diff="--- a/save.py\n+++ b/save.py\n@@ -11,1 +11,3 @@\n+if draft.version != current.version:\n+    return conflict(draft)\n save(draft)",
                        )
                    ]
                self.cache = time.monotonic(), repos
            repos = self.cache[1]
            try:
                revision = self.profile.stat().st_mtime_ns if self.profile else 0
            except OSError:
                revision = -1
            key = hashlib.sha256(json.dumps([repos, revision]).encode()).digest()
            if key != self.last_change:
                self.last_change = key
                self.report = None
                self.changed = time.monotonic()
            if immediate or (self.demo and self.report is None):
                self.report = self.scan(repos)
            elif (
                self.report is None
                and self.pending is None
                and time.monotonic() - self.changed >= 3
            ):
                self.pending = key
                threading.Thread(
                    target=self.background, args=(repos, key), daemon=True
                ).start()
            report = self.report
        rows = self.journal.events()
        board, history = memory["read_board"](self.journal.path,self.feature,True)
        release = release_context(self.feature, rows, report, self.board or board, self.contract)
        feedback = review["feedback"](rows,self.user)
        story = memory["context"](self.feature,self.user,rows,history,release,report,repos,feedback,self.previous)
        peer = self.gateway.snapshot()
        state = dict(
            user=self.user,
            feature=self.feature,
            rows=rows,
            repos=repos,
            peer=peer,
            demo=self.demo,
            report=report,
            release=release, feedback=feedback, story=story, linked=board if not self.board else None,
            **analyze(rows, self.user, self.feature, repos, peer),
        )
        state["team"] = team["load"](self.journal.path,self.user,self.feature,self.locations)
        state["dots"] = dots["operate"](self, state, {"action":"list"})
        step, reason, view = dots["recommend"](state)
        story.update(next=step, reason=reason, destination=view)
        state["next"]=(step, view)
        return state


def mark_visit(workspace,state):
    memory["remember"](workspace.journal.path,workspace.feature,workspace.user,"baseline",
                       dict(at=memory["now"](),repos=state["story"]["fingerprints"]))
    if not workspace.demo:
        memory["remember"](workspace.journal.path,"",workspace.user,"recent",workspace.feature)
    workspace.visited = True


def server(workspace):
    secret = secrets.token_urlsafe(32)

    class DeskServer(ThreadingHTTPServer):
        local_space = None

        def server_close(self):
            with workspace.team_lock:
                if self.local_space:
                    self.local_space[0].shutdown()
                    self.local_space[0].server_close()
            super().server_close()

        def open_space(self):
            if workspace.demo or not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,63}", workspace.feature):
                raise ValueError("Open a local feature with a valid feature ID first")
            with workspace.team_lock:
                if not self.local_space:
                    lab = runpy.run_path(str(Path(__file__).with_name("lab.py")))
                    if not lab["modules"].is_dir():
                        raise ValueError("Run python3 -I lab.py setup from the plugin scripts folder first.")
                    args = lab["arguments"](["canvas","--space","--home",str(workspace.journal.path.parent),"--feature",workspace.feature])
                    self.local_space = lab["build"](args,embedded=True)
                    threading.Thread(target=self.local_space[0].serve_forever,daemon=True).start()
                return {"url":self.local_space[1]}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, value, status=200, mime="application/json"):
            body = value if isinstance(value, bytes) else json.dumps(value).encode()
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
            )
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                return

        def allowed(self):
            host = f"127.0.0.1:{self.server.server_port}"
            return (
                self.headers.get("Host") == host
                and self.headers.get("Origin", "http://" + host) == "http://" + host
                and secrets.compare_digest(
                    self.headers.get("Authorization", "").encode(),
                    ("Bearer " + secret).encode(),
                )
            )

        def do_GET(self):
            public = {
                "/": ("desk.html", "text/html"),
                "/flow.js": ("flow.js", "text/javascript"),
                "/flow.css": ("flow.css", "text/css"),
                "/review.js": ("review.js", "text/javascript"),
                "/journey.js": ("journey.js", "text/javascript"),
                "/dots.js": ("dots.js", "text/javascript"),
                "/team.js": ("team.js","text/javascript"),
                "/desk.js": ("desk.js", "text/javascript"),
                "/desk.css": ("desk.css", "text/css"),
            }
            shared = {
                "/press.css": "text/css",
                "/motion.js":"text/javascript",
                "/press.js": "text/javascript",
                "/mono.woff2": "font/woff2",
                "/sans.woff2": "font/woff2",
            }
            if self.path in shared:
                resource = ASSETS.parent / "lab" / "press" / self.path[1:]
                return self.reply(resource.read_bytes(), mime=shared[self.path])
            if self.path == "/icon.png":
                return self.reply(
                    (ASSETS.parents[2] / ".claude-plugin/icon.png").read_bytes(),
                    mime="image/png",
                )
            if self.path in public:
                name, mime = public[self.path]
                return self.reply((ASSETS / name).read_bytes(), mime=mime)
            if self.path not in ("/state","/release") or not self.allowed():
                return self.reply({}, 403)
            state = workspace.state(immediate=self.path=="/release")
            if not workspace.visited:
                mark_visit(workspace,state)
            self.reply(state)

        def do_POST(self):
            if not self.allowed() or self.path not in ("/record", "/say", "/pin", "/dots", "/team", "/space"):
                return self.reply({}, 403)
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if not 0 < n <= 20000:
                    raise ValueError("Invalid request length")
                data = json.loads(self.rfile.read(n))
                if self.path == "/space":
                    return self.reply(self.server.open_space())
                if self.path == "/team":
                    with workspace.team_lock:
                        return self.reply(team["change"](workspace,data))
                if self.path == "/dots":
                    state=workspace.state(immediate=True)
                    return self.reply(dots["operate"](workspace,state,data))
                if self.path == "/pin":
                    self.reply(memory["pin"](workspace.journal.path, workspace.feature, workspace.feature, workspace.user, data))
                elif self.path == "/say":
                    if (
                        not workspace.gateway.channel
                        or not isinstance(data, dict)
                        or data.get("channel") != workspace.gateway.channel
                    ):
                        raise ValueError("Check the destination")
                    workspace.gateway.say(data.get("text"))
                    self.reply({"sent": True})
                else:
                    self.reply(workspace.journal.add(data, workspace.user))
            except ValueError as exc:
                self.reply({"error": str(exc)}, 400)
            except Exception:
                self.reply(
                    {
                        "error": "Could not confirm the action. Check the destination before retrying."
                    },
                    503,
                )

    http = DeskServer(("127.0.0.1", 0), Handler)
    return http, f"http://127.0.0.1:{http.server_port}/#{secret}"


def retry_probe():
    """Exercise the unsafe client policy with isolated state and no external I/O."""
    for rebase in (False, True):
        version, title = 8, "Maya"
        for match in (7, 8 if rebase else 7):
            code = 412
            if match == version:
                version, title, code = version + 1, "Leo", 200
            print(f"If-Match {match} → {code} · stored title {title}")
        print("Lost update" if title != "Maya" else "Preserved")
    return int(title != "Maya")


def release_context(feature, rows, report, board=None, contract=None):
    items = [r for r in rows if r["feature"] == feature]
    decisions = [r["text"] + " — " + r["reason"] for r in items if r["kind"] in ("choose", "decision")]
    answered = {r["ref"] for r in items if r["kind"] == "answer"}
    questions = [r["text"] for r in items if r["kind"] in ("question", "review") and r["id"] not in answered]
    evidence = {k: list(v) for k, v in (report or {}).get("evidence", {
        "Verified": [], "Failed": [], "Untested": [(report or {}).get("error", "Waiting for review")]
    }).items()}
    labels = {"pass": "Untested", "fail": "Failed", "pending": "Untested"}
    snapshot = (report or {}).get("snapshot") if (report or {}).get("complete") else None
    latest = {r["text"]: r for r in items if r["kind"] == "check"}
    stale = []
    for text, item in latest.items():
        receipt = item.get("receipt")
        if receipt and snapshot and receipt.get("snapshot") == snapshot:
            group = "Verified" if item["status"] == "pass" else "Failed"
            evidence[group].append(f"Local run · {text} · exit {receipt['exit']} · {snapshot[:12]}")
        elif receipt:
            stale.append(text)
            evidence["Untested"].insert(0, "Re-run on current code · " + text)
        elif item["status"] == "pass":
            evidence["Untested"].append("Reported pass · " + text + " · needs a current run")
        else:
            evidence[labels[item["status"]]].append("Journal · " + text)
    if board:
        seen = {}
        for card in board["cards"]:
            text = ("AI suggestion · " if card["ai"] else "") + card["text"]
            seen[card["id"]] = text
            if card["kind"] == "Decision":
                decisions.append(text)
            elif card["kind"] == "Question":
                questions.append(text)
            elif card["kind"] == "Action":
                proof = " — " + card["proof"] if card.get("proof") else ""
                parent = " · For " + seen[card["parent"]] if card["parent"] else ""
                label = "Reported pass · " if card.get("result") == "pass" else ""
                evidence[labels[card.get("result","pending")]].append(label + "Canvas · " + text + proof + parent)
    if contract:
        if contract.get("feature") != feature:
            raise ValueError("Use a contract report from the same feature")
        if not isinstance(contract.get("evidence"), dict):
            raise ValueError("Expected grouped contract evidence")
        for key, values in evidence.items():
            checks = contract.get("evidence", {}).get(key)
            if not isinstance(checks, list) or not all(isinstance(c, str) for c in checks):
                raise ValueError("Use a current devflow review report")
            if key == "Verified":
                evidence["Untested"].extend("Reported contract · " + check + " · verify against this revision" for check in checks)
            else:
                values.extend("Mapped contract · " + check for check in checks)
    return dict(feature=feature, stale=stale, canvas=board["title"] if board else None,
                decisions=decisions, questions=questions, evidence=evidence)


def verify(args, journal, user, feature):
    name, *command = args.verify
    if command and command[0] == "--":
        command = command[1:]
    name = clean(name, 160)
    if not command:
        raise ValueError("Use --verify NAME -- PROGRAM [ARG ...] as the last option")

    def current():
        rows = [git_snapshot(*r) for r in args.repo]
        if not review["complete"](rows):
            raise ValueError("Verification requires a complete tracked Git diff. Check the repositories and comparison bases.")
        return review["fingerprint"](rows)

    before = current()
    # Commands are provided only by the local CLI. Never read them from dots or imported data.
    result = subprocess.run(command, shell=False, stdout=sys.stderr)
    stable = before == current()
    status = ("pass" if result.returncode == 0 else "fail") if stable else "pending"
    row = journal.add(dict(kind="check", feature=feature, text=name, status=status),
                      user, receipt=dict(snapshot=before, exit=result.returncode) if stable else None)
    print(json.dumps(dict(check=row, scope="Tracked changes only", changedDuringRun=not stable)))
    return 2 if not stable else int(result.returncode != 0)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--user", default=os.getenv("USER", "Developer"))
    p.add_argument("--feature", default="LOCAL")
    p.add_argument("--title", default="Local development")
    p.add_argument(
        "--repo",
        nargs=3,
        action="append",
        default=[],
        metavar=("ALIAS", "CHECKOUT", "BASE"),
    )
    p.add_argument(
        "--review-config", type=Path, help="Explicit sanitized JSON evidence profile"
    )
    p.add_argument("--from-canvas", type=Path, help="Include selected Space decisions, questions and actions in review")
    p.add_argument("--contract-report", type=Path, help="Include a devflow review JSON for this feature")
    p.add_argument("--channel", metavar="CHANNEL_ID")
    p.add_argument("--demo", action="store_true")
    p.add_argument("--no-browser", action="store_true")
    p.add_argument("--home", type=Path, default=Path.home() / ".pied-piper")
    p.add_argument("--model",help="With --challenge only, ask a local Ollama model or claude-cli to review the evidence")
    p.add_argument("--remember",action="store_true",help="Reuse these explicit local repo paths and profile for this user and feature")
    p.add_argument("--forget-scope",action="store_true",help="Clear stored checkout and profile paths")
    actions = p.add_mutually_exclusive_group()
    actions.add_argument("--pin",action="store_true",help="Share one approved card from stdin with this feature's Space")
    actions.add_argument("--challenge",action="store_true",help="Return four perspectives with evidence for the current coding agent")
    actions.add_argument("--watch",action="store_true",help="Review after a quiet interval until interrupted")
    actions.add_argument("--timeline",action="store_true",help="Show saved events and card revisions")
    actions.add_argument("--resume",action="store_true",help="Catch up and save a local baseline")
    actions.add_argument(
        "--record", action="store_true", help="Read one local JSON event from stdin"
    )
    actions.add_argument(
        "--brief", action="store_true", help="Print local attention items as JSON"
    )
    actions.add_argument(
        "--search", metavar="TERM", help="Search local decision history across features"
    )
    actions.add_argument(
        "--replay",
        action="store_true",
        help="Read this feature's decisions and evidence",
    )
    actions.add_argument(
        "--scan", action="store_true", help="Print a read-only review report"
    )
    actions.add_argument(
        "--coach",
        action="store_true",
        help="Summarize personal review feedback and the latest feature checkpoint",
    )
    actions.add_argument(
        "--view",
        choices=("pulse", "review", "room", "board","resume"),
        help="Inline snapshot, defaults to pulse",
    )
    actions.add_argument(
        "--say", action="store_true", help="Send one confirmed human message from stdin"
    )
    actions.add_argument(
        "--dashboard", action="store_true", help="Start the optional browser dashboard"
    )
    p.add_argument(
        "--confirm-channel", help="Repeat the approved channel ID with --say"
    )
    p.add_argument("--json", action="store_true", help="Return an inline view as JSON")
    actions.add_argument("--ship", action="store_true", help="Return local release evidence as JSON without posting")
    actions.add_argument("--probe", action="store_true", help="Run the isolated demo retry counterexample")
    actions.add_argument("--verify", nargs=argparse.REMAINDER, help="NAME -- PROGRAM [ARG ...] · run a trusted local command on this tracked revision")
    actions.add_argument("--discover", type=Path, metavar="WORKSPACE", help="Preview immediate Git checkouts. Add --remember with a feature to save the set")
    actions.add_argument("--next", action="store_true", help="Show one personal priority and a compact feature handoff")
    actions.add_argument("--watch-rule","--dot",dest="dot", nargs="+", metavar="ACTION", help="Local rule · list, preview, create, edit, run, pause, resume, acknowledge or remove")
    actions.add_argument("--init-team", type=Path, help="Create a starter piper.json in an existing directory, without committing it")
    actions.add_argument("--setup", type=Path, help="Preview committed piper.json in a trusted local team checkout")
    p.add_argument("--project",type=Path,help="Preview a committed .piper.json alongside the team settings")
    p.add_argument("--approve",help="Apply the exact reviewed setup digest")
    actions.add_argument("--incubator",choices=["list","save","remove","note","use","export","preferences","outcome","disconnect"],help="Local profile action. Read JSON input except list and disconnect")
    argv = sys.argv[1:]
    if "--verify" in argv:
        index = argv.index("--verify") + 2
        if argv[index:index+1] == ["--"]:
            del argv[index]
    args = p.parse_args(argv)
    if args.init_team:
        if args.demo or args.channel or args.approve or args.project:
            p.error("Create a local team starter separately")
        with (args.init_team/"piper.json").open("xb") as dest:
            dest.write((ASSETS/"team.example.json").read_bytes())
        print("Review piper.json and submit it through your normal team PR process.")
        return
    if args.setup or args.incubator:
        if args.demo or args.channel or args.remember or args.forget_scope or (not args.setup and (args.project or args.approve)):
            p.error("Team setup and Incubator are local operations")
        os.umask(0o077)
        user=clean(args.user,100)
        path=args.home/"desk.sqlite"
        if args.setup:
            try:
                result=team["setup"](path,user,args.setup,args.project,args.approve)
            except (subprocess.SubprocessError,RecursionError):
                p.error("Check the requested checkout and committed JSON file")
        else:
            op=args.incubator
            req={} if op in ("list","disconnect") else json.loads(sys.stdin.read(16000))
            if not isinstance(req,dict): p.error("Expected a JSON object")
            scope=memory["lookup"](path,args.feature,user,"scope") or {}
            repos=args.repo or scope.get("repos",[])
            data=team["load"](path,user,args.feature,repos)
            if op=="list":
                result=data
            elif op in ("use","export"):
                person=team["select"](data,req.get("name"))
                result=person
                if op=="use":
                    result=dict(profile=person,feature=args.feature,privateNote=data["notes"].get(person["name"]),context=data["context"])
            else:
                args.home.mkdir(mode=0o700,parents=True,exist_ok=True)
                w=Workspace(Journal(path),user,args.feature,repos,ChannelClient(None))
                result=team["change"](w,dict(req,action=op))
        print(json.dumps(result,indent=2,ensure_ascii=False))
        return
    if args.approve or args.project: p.error("Use --approve or --project with --setup")
    if args.verify is not None and (len(args.verify)<2 or args.demo or args.channel or args.feature=="LOCAL"):
        p.error("Use --feature ID --verify NAME -- PROGRAM [ARG ...] in a local checkout")
    if args.view=="resume":
        args.resume=True
    if (args.resume or args.next) and args.feature=="LOCAL" and not args.demo:
        args.feature = memory["lookup"](args.home/"desk.sqlite","",args.user,"recent") or "LOCAL"
    if args.model is not None and (not args.challenge or not re.fullmatch(r"[a-zA-Z0-9_./:-]{1,100}",args.model) or "cloud" in args.model.lower()):
        p.error("Use --model only with --challenge and an approved model")
    if args.dot:
        op=args.dot[0]
        if (op not in dots["ACTIONS"] or len(args.dot)!=(1 if op in ("list","create","preview") else 2) or args.channel or (not args.demo and args.feature=="LOCAL")):
            p.error("Use --feature ID --dot list|create|preview, or --dot run|edit|remove|pause|resume|acknowledge NAME")
    if args.discover:
        if args.repo or args.channel or args.demo or args.forget_scope:
            p.error("Use --discover with a local workspace only")
        found=runpy.run_path(str(Path(__file__).with_name("inline.py")))["discover"](args.discover)
        args.repo=[(r["alias"],r["path"],r["base"]) for r in found]
        if not args.remember:
            print(json.dumps(dict(repositories=found,remembered=False),indent=2))
            return
    if args.remember or args.forget_scope or args.pin:
        if args.demo or args.feature=="LOCAL" or not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,63}",args.feature):
            p.error("Choose a specific non-demo feature ID")
    if args.forget_scope and (args.dashboard or args.record or args.ship or args.pin or args.challenge or args.resume or args.watch or args.timeline or args.say or args.view):
        p.error("Use --forget-scope separately")
    if args.remember and (args.forget_scope or not args.repo):
        p.error("Supply at least one --repo to remember, or clear the scope separately")
    if args.channel and (args.next or args.resume or args.watch or args.pin or args.challenge or args.timeline):
        p.error("Use these local commands without --channel")
    if args.probe:
        if not args.demo or args.channel or args.repo or args.review_config:
            p.error("Use --demo --probe without real sources")
        return retry_probe()
    if (args.from_canvas or args.contract_report) and not (args.ship or args.dashboard):
        p.error("Use --from-canvas or --contract-report with --ship or --dashboard")
    if args.demo and (args.contract_report or args.from_canvas):
        p.error("Use a separate local feature for imported evidence")
    if args.no_browser and not args.dashboard:
        p.error("Use --dashboard --no-browser to serve the optional dashboard")
    if args.confirm_channel and not args.say:
        p.error("Use --confirm-channel with --say")
    if args.channel and not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.:-]{0,127}", args.channel):
        p.error("Expected a channel ID")
    if args.channel and args.view in ("board", "review"):
        p.error("Only pulse and room read channels")
    extended = args.next or args.dot or args.resume or args.watch or args.challenge or args.pin or args.timeline
    inline = not (args.verify or
        extended or
        args.ship or
        args.dashboard
        or args.brief
        or args.record
        or args.search is not None
        or args.replay
        or args.scan
        or args.coach
    )
    if args.json and not inline and not (args.resume or args.next or args.dot):
        p.error("Use --json with an inline view")
    if args.demo and (args.channel or args.repo or args.review_config):
        p.error("Demo data is isolated from real sources")
    if args.channel and (
        args.ship or args.record or args.brief or args.scan or args.replay or args.search is not None
    ):
        p.error("Use --channel with pulse, room, say or dashboard")
    if args.channel and args.coach:
        p.error("Coaching stays local")
    if args.channel and (args.dashboard or args.say):
        try:
            from websockets.sync.client import connect
            from importlib.metadata import version

            if version("websockets").split(".")[0] != "16":
                raise ImportError
        except ImportError:
            p.error(
                "Live collaboration requires websockets 16. Install with python3 -m pip install 'websockets>=16,<17'"
            )
    if len(set(r[0] for r in args.repo)) != len(args.repo):
        p.error("Each repo needs a distinct alias")
    if not args.demo and (args.remember or args.forget_scope):
        os.umask(0o077)
        args.home.mkdir(mode=0o700,parents=True,exist_ok=True)
        Journal(args.home/"desk.sqlite")
        config = dict(repos=[[a,str(Path(r).resolve()),b] for a,r,b in args.repo],
                      profile=str(args.review_config.resolve()) if args.review_config else None)
        memory["remember"](args.home/"desk.sqlite",args.feature,args.user,"scope",config if args.remember else None)
        if args.remember:
            memory["remember"](args.home/"desk.sqlite","",args.user,"recent",args.feature)
        if args.forget_scope:
            return
        if args.discover:
            print(json.dumps(dict(repositories=found,remembered=True),indent=2))
            return
    if not args.demo and not args.repo and not args.channel and not args.record and not args.probe:
        scope = memory["lookup"](args.home/"desk.sqlite",args.feature,args.user,"scope")
        if scope:
            args.repo=scope["repos"]
            if not args.review_config and scope["profile"]:
                args.review_config=Path(scope["profile"])
    if not args.repo and not args.demo and (args.dot or args.next or args.resume or args.watch or args.challenge or args.dashboard or args.scan or args.ship or args.verify):
        args.repo = runpy.run_path(str(Path(__file__).with_name("inline.py")))["checkout"]()
    if inline:
        return runpy.run_path(str(Path(__file__).with_name("inline.py")))["run"](
            args, globals()
        )
    if args.scan:
        repos = [git_snapshot(*r) for r in args.repo]
        if args.demo:
            repos = [dict(repo="api", base="example", files=["save.py"], diff="")]
        report = review["inspect"](
            repos,
            args.repo,
            review["load_config"](
                ASSETS / "sample.json" if args.demo else args.review_config
            ),
            args.demo,
        )
        print(json.dumps(report, indent=2))
        return 2 if report["gaps"] else 1 if report["findings"] else 0
    os.umask(0o077)
    args.home.mkdir(parents=True, exist_ok=True, mode=0o700)
    j = Journal(args.home / ("demo.sqlite" if args.demo else "desk.sqlite"))
    if args.demo:
        args.user, args.feature = "Aman", "JIRA-203"
        if not j.events():
            seed(j)
    user, feature = clean(args.user, 100), clean(args.feature, 64)
    if args.coach:
        rows = j.events()
        report = review["feedback"](rows, user)
        report.pop("rated")
        report["checkpoint"] = next(
            (
                e
                for e in reversed(rows)
                if e["kind"] == "checkpoint"
                and e["actor"] == user
                and e["feature"] == feature
            ),
            None,
        )
        print(json.dumps(report, indent=2))
        return
    if args.search is not None or args.replay:
        rows = [e for e in j.events() if e["kind"] in REPLAY]
        if args.replay:
            rows = [e for e in rows if e["feature"] == feature]
        else:
            rows = [
                e
                for e in rows
                if clean(args.search).casefold()
                in " ".join(map(str, e.values())).casefold()
            ]
        print(json.dumps(rows, indent=2))
        return
    if args.record:
        item = json.load(sys.stdin)
        if not isinstance(item, dict):
            p.error("Expected an event object")
        event = j.add({**item, "feature":feature},user)
        if not args.demo and feature!="LOCAL" and event["kind"] in ("feature","checkpoint","decision","choose"):
            memory["remember"](j.path,"",user,"recent",feature)
        print(json.dumps(event))
        return
    if not any(e["feature"] == feature for e in j.events()) and not args.brief:
        j.add(dict(kind="feature", feature=feature, text=args.title), user)
    if args.pin:
        print(json.dumps(memory["pin"](j.path,feature,feature,user,json.load(sys.stdin))))
        return
    if args.verify:
        return verify(args, j, user, feature)
    gateway = ChannelClient(args.channel)
    w = Workspace(j, user, feature, args.repo, gateway, args.demo, args.review_config)
    if args.dot:
        req=dict(action=op,name=args.dot[1] if len(args.dot)>1 else "")
        if op in ("preview","create","edit"):
            req["rule"]=json.loads(sys.stdin.read(4096))
        if op=="acknowledge":
            req["revision"]=sys.stdin.read(80).strip()
        print(json.dumps(dots["operate"](w,w.state(immediate=True),req),indent=2,ensure_ascii=False))
        return
    if extended:
        return memory["run"](args,w,mark_visit)
    if args.from_canvas:
        board = review["load_config"](args.from_canvas)
        if board.get("version") != 1 or not isinstance(board.get("title"), str):
            p.error("Expected a saved canvas")
        try:
            runpy.run_path(str(Path(__file__).with_name("space.py")))["validate"](board.get("cards"))
        except (ValueError, TypeError, KeyError):
            p.error("Expected a saved canvas with valid cards and evidence")
        w.board = board
    if args.contract_report:
        w.contract = review["load_config"](args.contract_report)
        release_context(feature, [], None, contract=w.contract)
    if args.ship:
        state = w.state(immediate=True)
        result = state["release"]
        result["scope"] = "Simulation" if args.demo else "Local journal, imported evidence and configured comparisons only"
        result["snapshot"] = state["report"].get("snapshot")
        result["next"] = next(iter(result["evidence"]["Failed"] + result["evidence"]["Untested"] + result["questions"]), "Confirm rollout with the feature owner")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    if args.brief:
        state = w.state()
        print(
            json.dumps(
                {
                    k: state[k]
                    for k in ("feature", "inbox", "mine", "collisions", "next")
                },
                indent=2,
            )
        )
        return
    if args.channel:
        threading.Thread(target=gateway.watch, daemon=True).start()
    http, url = server(w)
    print("Private desk URL (keep local)", url, flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    with http:
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, sqlite3.Error) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)
