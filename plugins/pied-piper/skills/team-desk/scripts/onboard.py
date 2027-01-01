"""Short-lived local onboarding. Only the CLI can supply paths."""
import json
import runpy
import secrets
import sqlite3
import subprocess
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
coach = runpy.run_path(str(ROOT / "scripts/coach.py"))
ERRORS = (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError, RecursionError)


def resolve_team(folder, name, team):
    if not folder:
        raise ValueError("Supply a trusted team checkout or try --demo")
    if not name:
        return folder.resolve(strict=True)
    candidates = [p for p in folder.iterdir() if not p.is_symlink() and (p / ".git").is_dir()]
    if len(candidates) > 32:
        raise ValueError("Select a smaller trusted directory or specify the team checkout directly")
    matches = []
    for path in candidates:
        try:
            if team["snapshot"](path)["team"].strip().casefold() == name.strip().casefold():
                matches.append(path.resolve())
        except ERRORS:
            continue
    if len(matches) != 1:
        raise ValueError("Expected one matching team. Supply its checkout directly without --team.")
    return matches[0]


def sample():
    policy = dict(organization="Example Engineering", assistants=["claude", "cursor", "codex"],
                  required=["Keep personal coaching out of team reports."],
                  challenge=["Explain any new dependency before adding it."],
                  recommend=["Reuse shared components when possible."])
    return dict(demo=True, source="Sample configuration", project="editor-web", coaching=True,
                plan=dict(team=dict(team="Editor Platform", enterprise=policy["organization"],
                                    policy=policy, required=policy["required"] + ["Test older API clients."],
                                    guidance=policy["recommend"], repositories=["editor-web", "editor-api", "editor-sdk"]),
                          project=dict(guidance=["Preserve the order of streaming events."]),
                          approval="demo"))


class Session:
    def __init__(self, args, team):
        self.demo = args.demo
        self.used = False
        self.lock = threading.Lock()
        if self.demo:
            if args.config or args.team or args.project or args.enterprise_config:
                raise ValueError("Use --demo without real configuration paths")
            self.preview = sample()
            return
        self.home = args.home
        self.db = args.home / "desk.sqlite"
        self.user = args.user
        self.setup = team["setup"]
        assigned = team["managed_team"]()
        if assigned:
            if args.team and args.team.strip().casefold() != assigned["team"].strip().casefold():
                raise ValueError("Requested team differs from your device assignment. Contact IT.")
            if args.config or args.enterprise_config:
                raise ValueError("Use onboard without configuration paths on this managed Mac.")
            self.root = None
        else:
            self.root = resolve_team(args.config, args.team, team)
        self.enterprise = args.enterprise_config
        self.project = None
        self.checkout = None
        self.email = None
        if args.project:
            try:
                self.checkout = Path(coach["git"](args.project, "rev-parse", "--show-toplevel").strip()).resolve()
                entry = coach["git"](self.checkout, "ls-tree", "HEAD", "--", ".piper.json")
            except ERRORS as exc:
                raise ValueError("Choose a Git project with a commit or omit --project") from exc
            if entry:
                self.project = self.checkout
            try:
                self.email = coach["git"](self.checkout, "config", "--get", "user.email").strip().lower()
            except ERRORS:
                pass
        try:
            plan = self.read(None)
        except subprocess.SubprocessError as exc:
            raise ValueError("Check committed piper.json, enterprise.json and project settings") from exc
        previous = team["load"](self.db, self.user)["context"]["team"]
        self.preview = dict(plan=plan, previous=previous, source="Managed by your organization" if assigned else str(self.root),
                            policySource=str(self.enterprise or self.root) if not assigned and "policy" in plan["team"] else None,
                            project=str(self.checkout) if self.checkout else None,
                            coaching=bool(self.email and "@" in self.email))

    def read(self, approval):
        return self.setup(self.db, self.user, self.root, self.project, approval, self.enterprise)

    def apply(self, data):
        with self.lock:
            if (self.used or not isinstance(data, dict) or type(data.get("coach")) is not bool
                    or data.get("approval") != self.preview["plan"]["approval"]
                    or (data["coach"] and not self.preview["coaching"])):
                raise ValueError("Invalid or expired review")
            if self.demo:
                self.used = True
                return dict(demo=True, enabled=False)
            if self.checkout:
                entry = coach["git"](self.checkout, "ls-tree", "HEAD", "--", ".piper.json")
                if bool(entry) != bool(self.project):
                    raise ValueError("Project settings changed")
            self.read(data["approval"])
            self.used = True
            if data["coach"]:
                try:
                    current = coach["git"](self.checkout, "config", "--get", "user.email").strip().lower()
                    if current != self.email:
                        raise ValueError("Identity changed")
                    coach["personal"]("enable", self.checkout, self.home)
                except ERRORS:
                    return dict(enabled=False, warning="Team saved. Check your Git identity and enable coaching separately.")
            return dict(enabled=data["coach"])


def server(session):
    token = secrets.token_urlsafe(32)
    assets = {"/press.css": ("lab/press/press.css", "text/css"),
              "/press.js": ("lab/press/press.js", "application/javascript"),
              "/sans.woff2": ("lab/press/sans.woff2", "font/woff2"),
              "/mono.woff2": ("lab/press/mono.woff2", "font/woff2"),
              "/": ("assets/onboard.html", "text/html; charset=utf-8"),
              "/style.css": ("assets/onboard.css", "text/css"),
              "/app.js": ("assets/onboard.js", "application/javascript"),
              "/font": ("lab/press/sans.woff2", "font/woff2"),
              "/icon": ("../../.claude-plugin/icon.png", "image/png")}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, status, body=b"", mime="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.headers.get("Host") != host or self.path not in assets:
                return self.reply(404)
            path, mime = assets[self.path]
            try:
                body = (ROOT / path).read_bytes()
            except OSError:
                return self.reply(404)
            self.reply(200, body, mime)

        def do_POST(self):
            if (self.headers.get("Host") != host or self.headers.get("Origin") != origin
                    or not secrets.compare_digest(self.headers.get("X-Piper", "").encode(), token.encode())):
                return self.reply(403)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 <= size <= 1024:
                    return self.reply(400)
                if self.path == "/preview" and not session.used:
                    result = session.preview
                elif self.path == "/apply":
                    result = session.apply(json.loads(self.rfile.read(size)))
                else:
                    return self.reply(404)
            except ERRORS:
                return self.reply(409)
            self.reply(200, json.dumps(result).encode())

    http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    http.daemon_threads = False
    host = "127.0.0.1:" + str(http.server_port)
    origin = "http://" + host
    return http, origin + "/#" + token


def launch(args, team):
    session = Session(args, team)
    http, link = server(session)
    with http:
        print("Private setup link (expires in 10 minutes)\n" + link, flush=True)
        if args.open:
            webbrowser.open(link)
        http.timeout = 0.5
        deadline = time.monotonic() + 600
        while not session.used and time.monotonic() < deadline:
            http.handle_request()
        if session.used:
            with session.lock:
                pass
            print("Preview finished." if args.demo else "Team settings saved locally.")
