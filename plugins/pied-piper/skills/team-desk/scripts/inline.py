"""Compact, read-only views for coding agents. Network access requires a named channel."""

from pathlib import Path
import json
import re
import sqlite3
import subprocess
import tempfile
import time
import unicodedata


def text(value, limit=200):
    plain = " ".join(
        "".join(
            c if not unicodedata.category(c).startswith("C") else " "
            for c in str(value)
        ).split()
    )
    return plain if len(plain) <= limit else plain[: limit - 1] + "…"


def local_rows(path):
    if not path.exists():
        return []
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as conn:
        return [
            json.loads(row[0])
            for row in conn.execute("SELECT body FROM log ORDER BY seq")
        ]


def checkout(folder=None):
    """Default to the current repository and an available local base. Never fetch."""
    try:

        def git(*args):
            return subprocess.run(
                ["git", *args], cwd=folder, capture_output=True, text=True, timeout=3
            ).stdout.strip()

        top = git("rev-parse", "--show-toplevel")
        if not top:
            return []
        branch = git("symbolic-ref", "--short", "-q", "HEAD")
        upstream = git("symbolic-ref", "--short", "-q", "refs/remotes/origin/HEAD")
        candidates = [upstream, "main", "master"]
        base = next(
            (
                b
                for b in candidates
                if b
                and b != branch
                and git("rev-parse", "--verify", "--quiet", b + "^{commit}")
            ),
            "HEAD",
        )
        return [(Path(top).name, top, base)]
    except (OSError, subprocess.SubprocessError):
        return []


def discover(folder):
    """Only inspect the explicitly selected folder and its direct Git children."""
    root=folder.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Select a trusted workspace directory")
    candidates=[root] if (root/".git").exists() and not (root/".git").is_symlink() else []
    for entry in root.iterdir():
        if entry.name.startswith(".") or entry.is_symlink() or not entry.is_dir():
            continue
        marker=entry/".git"
        if marker.exists() and not marker.is_symlink():
            candidates.append(entry)
        if len(candidates)>32:
            raise ValueError("Choose a smaller workspace or specify --repo explicitly")
    found=[]
    for path in sorted(candidates):
        for alias,location,base in checkout(path):
            if Path(location).resolve()!=path.resolve():
                continue
            indicators=[key for key in ("package.json","pyproject.toml","pytest.ini","pom.xml","go.mod","Cargo.toml","Makefile","tests") if (Path(location)/key).exists()]
            found.append(dict(alias=alias,path=location,base=base,markers=indicators))
    return found


def read_channel(gateway, timeout=5):
    # Wait for the replay barrier before exposing a single coherent snapshot.
    try:
        with gateway.socket() as ws:
            gateway.request(ws, 1, "watch", actions=True, captions=True)
            end = time.monotonic() + timeout
            while time.monotonic() < end:
                frame = json.loads(ws.recv(timeout=max(0.01, end - time.monotonic())))
                gateway.receive(frame)
                if (
                    frame.get("id") == 1
                    and frame.get("event", {}).get("kind") == "live"
                ):
                    return gateway.snapshot()
    except Exception:
        pass
    gateway.reset()
    return gateway.snapshot()


def build(args, core):
    view = args.view or "pulse"
    feature = core["clean"](args.feature, 64)
    user = core["clean"](args.user, 100)
    peer = {"messages": [], "status": "Local"}
    repos = []
    locations = []
    if args.demo:
        feature, user = "JIRA-203", "Aman"
        with tempfile.TemporaryDirectory() as home:
            j = core["Journal"](Path(home) / "example.sqlite")
            core["seed"](j)
            rows = j.events()
        repos = [{"repo": "api", "base": "sample", "files": ["save.py"], "diff": ""}]
        peer = {
            "status": "Example",
            "messages": [
                {"actor": "Maya", "text": "Can you check the retry from two tabs?"},
                {"actor": "Leo", "text": "I’ll verify the unchanged client."},
            ],
        }
    else:
        rows = local_rows(args.home / "desk.sqlite")
        if view in ("pulse", "review"):
            locations = args.repo or checkout()
            repos = [core["git_snapshot"](*r) for r in locations]
        if args.channel and view in ("pulse", "room"):
            peer = read_channel(core["ChannelClient"](args.channel))
    other_claims = [
        e for e in rows if e["feature"] != feature and e["kind"] in ("claim", "release")
    ]
    rows = [e for e in rows if e["feature"] == feature]
    title = next(
        (e["text"] for e in rows if e["kind"] == "feature"), "No recorded feature yet"
    )
    info = core["analyze"](rows + other_claims, user, feature, repos, peer)
    lines = []

    def append(value):
        lines.append(text(value, 320))

    def latest(kind):
        return next(
            (e for e in reversed(rows) if e["kind"] == kind and e["actor"] == user),
            None,
        )

    if not args.demo and view in ("pulse","board","review"):
        board, _ = core["memory"]["read_board"](args.home/"desk.sqlite",feature)
        if board:
            append("Space · "+board["title"]+" · revision "+str(board["revision"]))
            for card in [c for c in board["cards"] if c["kind"] in ("Decision","Question","Action")][-4:]:
                append(("AI suggestion · " if card["ai"] else "")+card["kind"]+" · "+card["text"]+
                       (" · "+card["result"]+" · "+card["proof"] if card.get("result") else ""))
    if view == "pulse":
        if not rows:
            append("Start a feature to track decisions and requests.")
        check = latest("checkpoint")
        if check:
            append("Resume · " + check["nextStep"])
            changes = [
                e
                for e in rows[rows.index(check) + 1 :]
                if e["kind"]
                in (
                    "decision",
                    "answer",
                    "check",
                    "choose",
                    "review",
                    "claim",
                    "release",
                    "question",
                    "activity",
                )
            ]
            append(f"Since your checkpoint · {len(changes)} recorded events")
            for e in changes[-4:]:
                append(
                    e["actor"] + " · " + e.get("status", e["kind"]) + " · " + e["text"]
                )
        for c in info["collisions"][:4]:
            append("Overlap · " + c["actor"] + " · " + c["text"])
        for item in info["inbox"][:6]:
            append(
                item.get("status", item["kind"]).title()
                + " · "
                + item.get("owner", item["actor"])
                + " · "
                + item["text"]
            )
        for item in [e for e in rows if not check and e["kind"] == "activity"][-2:]:
            append(item["actor"] + " · " + item["text"])
        if args.channel or args.demo:
            append(
                "Room · " + peer["status"] + " · " + (args.channel or "sample channel")
            )
            if peer["status"] == "Live" or args.demo:
                people = list(
                    dict.fromkeys(m["actor"] for m in reversed(peer["messages"]))
                )
                append("Recent speakers · " + (", ".join(people[:6]) or "none"))
                if peer.get("caption"):
                    append("Activity · " + peer["caption"])
        for repo in repos:
            append(
                repo["repo"]
                + " · "
                + (
                    repo.get("error")
                    or str(len(repo["files"]))
                    + (
                        " tracked path changed"
                        if len(repo["files"]) == 1
                        else " tracked paths changed"
                    )
                )
            )
        append("Next · " + info["next"][0])
    elif view == "review":
        cfg = core["review"]["load_config"](
            core["ASSETS"] / "sample.json" if args.demo else args.review_config
        )
        report = core["review"]["inspect"](repos, locations, cfg, args.demo)
        for i, r in enumerate(repos):
            if r.get("error"):
                continue
            base = locations[i][2] if locations else "fixture"
            append(
                f'{r["repo"]} · {base} @ {r["base"]} · {len(r["files"])} tracked path{"s" if len(r["files"]) != 1 else ""}'
            )
            for f in r["files"][:3]:
                append("Changed · " + f)
        for e in [e for e in rows if e["kind"] in ("decision", "choose")][-2:]:
            append("Decision · " + e["text"] + " — " + e["reason"])
        for item in (e for e in info["inbox"] if e["kind"] == "check"):
            append("Check · " + item["status"] + " · " + item["text"])
        if report["rollout"]:
            append(
                "Rollout · "
                + report["rollout"]["action"]
                + " · "
                + report["rollout"]["scope"]
            )
        for candidate in report["candidates"][:3]:
            append(
                "Verify consumer · "
                + candidate["consumer"]
                + " · "
                + candidate["symbol"]
            )
        for label, checks in report["evidence"].items():
            append(label + " (" + str(len(checks)) + ") · " + (" · ".join(checks[:3]) or "None recorded"))
        if args.demo:
            append("Reproduce · desk.py --demo --probe · isolated retry simulation")
        for f in report["findings"][:5]:
            append(f["topic"].title() + " · " + f["text"] + " · " + f["source"])
        for a, b in report["routes"][:3]:
            append("Impact · " + a + " → " + b)
        for h in report["similar"][:2]:
            append("Possible reuse · " + h["name"] + " · " + h["source"])
        for gap in report["gaps"][:5]:
            append("Gap · " + gap)
        if not report["findings"]:
            append("No configured finding. Verify remaining scope.")
    elif view == "room":
        if not args.channel and not args.demo:
            append(
                "No channel selected. Supply --channel CHANNEL_ID to read a shared conversation."
            )
        elif peer["status"] == "Offline":
            append(
                "Gateway unavailable. Check PIED_PIPER_GATEWAY_HOME, channel access and websockets 16."
            )
        else:
            append(
                "Room · "
                + (args.channel or "sample channel")
                + " · human messages only"
            )
            for m in peer["messages"][-8:]:
                append(m["actor"] + " › " + m["text"])
            if not peer["messages"]:
                append("No recent human messages.")
    elif view == "board":
        claims = {}
        for e in rows:
            if e["kind"] in ("claim", "release"):
                claims[e["actor"], e["text"]] = e["kind"] == "claim"
        for (actor, path), held in claims.items():
            if held:
                append("In progress · " + actor + " · " + path)
        for e in info["inbox"]:
            append("Waiting · " + e.get("owner", e["actor"]) + " · " + e["text"])
        for e in [e for e in rows if e["kind"] in ("choose", "decision", "answer")][
            -4:
        ]:
            append("Resolved · " + e["actor"] + " · " + e["text"])
        if not lines:
            append("No recorded claims, requests or decisions.")
    return dict(
        view=view,
        feature=feature,
        title=text(title, 80),
        sample=args.demo,
        channel=args.channel,
        connection=peer["status"],
        lines=(
            lines
            if len(lines) <= 24
            else lines[:23]
            + [f"Showing 23 of {len(lines)} lines. Narrow the scope for more detail."]
        ),
    )


def run(args, core):
    if args.say:
        if not args.channel or args.demo or args.confirm_channel != args.channel:
            raise ValueError(
                "Specify --channel CHANNEL_ID and the matching --confirm-channel ID for one reviewed message."
            )
        message = core["clean"](core["sys"].stdin.read(1501))
        if re.search(r"@[^\s@]", message):
            raise ValueError("Use human conversation without @mentions.")
        try:
            core["ChannelClient"](args.channel).say(message)
        except Exception as exc:
            raise ValueError(
                "Delivery unconfirmed. Check the channel before retrying."
            ) from exc
        print(json.dumps({"sent": True, "channel": args.channel}))
        return
    card = build(args, core)
    if args.json:
        print(json.dumps(card, ensure_ascii=False))
    else:
        print(
            ("Sample · " if card["sample"] else "")
            + text(card["feature"])
            + " · "
            + card["title"]
        )
        print("\n".join(card["lines"]))
