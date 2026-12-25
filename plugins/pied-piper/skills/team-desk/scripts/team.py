"""Reviewed Git snapshots, local teammates and voluntary outcome records."""

import hashlib, json, re, runpy, subprocess
from pathlib import Path
from datetime import datetime, timezone

mdm = runpy.run_path(str(Path(__file__).with_name("managed.py")))
memory = runpy.run_path(str(Path(__file__).with_name("memory.py")))


def require(ok, msg="Invalid team configuration"):
    if not ok:
        raise ValueError(msg)


def text(s, n=400):
    require(
        isinstance(s, str) and 0 < len(s.strip()) <= n and s.strip().isprintable(),
        f"Use one line of 1–{n} characters",
    )
    return s.strip()


def member(d):
    require(
        isinstance(d, dict) and set(d) == {"name", "instructions"},
        "Supply a name and instructions only",
    )
    name = text(d["name"], 28)
    require(
        re.fullmatch("[A-Za-z][A-Za-z0-9_]*", name)
        and name.lower() not in {"space", "piper"},
        "Use a unique handle starting with a letter. Letters, numbers and underscores only.",
    )
    return dict(name=name, instructions=text(d["instructions"], 1000))


def committed(root, filename):
    path = "HEAD:" + filename

    def read(*args):
        return subprocess.check_output(
            ["git", "--no-replace-objects", "-C", str(root), "cat-file", *args, path],
            timeout=6,
            stderr=subprocess.DEVNULL,
        )

    require(
        read("-t").strip() == b"blob" and int(read("-s")) <= 65536,
        "Expected a committed JSON file under 64 KiB",
    )
    return json.loads(read("blob"))


def organization(root):
    return validate_org(committed(root, "enterprise.json"))


def validate_org(config):
    require(isinstance(config, dict) and set(config) - {"design", "agent_access"} == {
        "organization", "required", "challenge", "recommend", "assistants"
    }, "Check enterprise.json fields")
    if "design" in config:
        runpy.run_path(str(Path(__file__).with_name("design.py")))["validate"](config["design"])
    access = config.get("agent_access", {})
    require(isinstance(access,dict) and set(access) <= {"claude","codex","cursor","acp"},
            "Check standalone agent names")
    for modes in access.values():
        require(isinstance(modes,list) and 0 < len(modes) <= 6 and
                all(isinstance(m,str) and m in ("discuss","research","prototype","implement","review","ship")
                    for m in modes), "Check standalone agent modes")
    text(config["organization"], 80)
    for key in ("required", "challenge", "recommend", "assistants"):
        values = config[key]
        require(isinstance(values, list) and len(values) <= 32)
        for value in values:
            text(value)
    require(config["assistants"] and set(config["assistants"]) <= {"claude", "cursor", "codex"},
            "Select at least one supported assistant")
    require(set(access) - {"acp"} <= set(config["assistants"]), "Agent excluded from assistant list")
    return config


def snapshot(root, project=False):
    return validate_config(committed(root, ".piper.json" if project else "piper.json"), project)


def validate_config(config, project=False):
    allowed = (
        {"defaults", "guidance"}
        if project
        else {"team", "design", "enterprise", "required", "defaults", "guidance", "repositories", "incubator"}
    )
    require(
        isinstance(config, dict) and not set(config) - allowed,
        "Unsupported field. Only declarative configuration is accepted.",
    )
    if not project:
        if "design" in config:
            runpy.run_path(str(Path(__file__).with_name("design.py")))["validate"](config["design"])
        text(config.get("team"), 80)
        if "enterprise" in config:
            text(config["enterprise"], 80)
        members = config.get("incubator", [])
        require(isinstance(members, list) and len(members) <= 32)
        config["incubator"] = [member(m) for m in members]
        require(
            len({x["name"].lower() for x in config["incubator"]}) == len(members),
            "Duplicate teammate",
        )
    for key in ("guidance", "required", "repositories"):
        lines = config.get(key, [])
        require(isinstance(lines, list) and len(lines) <= 32)
        for line in lines:
            text(line)
    defaults = config.get("defaults", {})
    require(isinstance(defaults, dict) and set(defaults) <= {"style", "coaching"})
    for v in defaults.values():
        text(v, 160)
    return config


def combine(team, policy):
    if policy:
        require(team.get("enterprise") == policy["organization"],
                "Team and enterprise names do not match")
        team["policy"] = policy
        team["required"] = policy["required"] + team.get("required", [])
        team["guidance"] = policy["recommend"] + team.get("guidance", [])
    return team


def managed_team():
    assignment = mdm["assignment"]()
    if assignment is None:
        return None
    team = validate_config(assignment["team"])
    team["managed"] = True
    return combine(team, validate_org(assignment["organization"]))


def setup(db, user, root, project, approval, enterprise=None):
    team = managed_team()
    if team is not None:
        require(root is None and enterprise is None,
                "This Mac has an assigned team. Omit team and enterprise paths.")
    else:
        require(root is not None, "No managed team found. Supply a trusted team checkout.")
        team = snapshot(root)
        if enterprise or "enterprise" in team:
            combine(team, organization(enterprise or root))
    plan = dict(
        team=team,
        project=snapshot(project, True) if project else {},
        root=str(Path(project).resolve()) if project else None,
    )
    team_id = hashlib.sha256(json.dumps(team, sort_keys=True).encode()).hexdigest()
    digest = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
    if approval:
        require(
            digest == approval,
            "Configuration changed or approval is invalid. Preview again.",
        )
        current = load(db, user)
        require(
            not (
                {x["name"].lower() for x in team["incubator"]}
                & {x["name"].lower() for x in current["personal"]}
            ),
            "A personal handle conflicts with this team. Rename or remove it before applying.",
        )
        key = "team"
        db.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        memory["remember"](db, "", user, key, dict(team=team, digest=team_id))
        if project:
            memory["remember"](
                db,
                "",
                user,
                "project:" + str(Path(project).resolve()),
                dict(digest=team_id, config=plan["project"]),
            )
    return dict(**plan, approval=digest, applied=bool(approval))


def load(db, user, feature="", repos=(), include_design=False):
    get = lambda k, f="": memory["lookup"](db, f, user, k)
    cache = get("team") or {}
    team = cache.get("team", {})
    assigned = managed_team()
    status = None
    if assigned is not None:
        status = "current" if team == assigned else "review required"
        if status != "current":
            cache, team = {}, {}
    elif team.get("managed"):
        status = "assignment removed"
        cache, team = {}, {}
    projects = {}
    for alias, root, _ in repos:
        record = get("project:" + str(Path(root).resolve()))
        if team and record and record["digest"] == cache.get("digest"):
            projects[alias] = record["config"]
    personal = get("members") or []
    prefs = get("preferences") or {}
    defaults = team.get("defaults", {})
    context = dict(
        team=team.get("team"),
        required=team.get("required", []),
        guidance=team.get("guidance", []),
        repositories=team.get("repositories", []),
        preferences={**defaults, **prefs},
        projects={
            k: dict(
                guidance=v.get("guidance", []),
                preferences={**defaults, **v.get("defaults", {}), **prefs},
            )
            for k, v in projects.items()
        },
    )
    if status:
        context["management"] = status
        if assigned:
            context["assigned_team"] = assigned["team"]
            context["assistants"] = assigned["policy"]["assistants"]
    if "policy" in team:
        policy = team["policy"]
        context["agent_access"] = policy.get("agent_access", {})
        context.update(enterprise=policy["organization"], challenge=policy["challenge"],
                       assistants=policy["assistants"])
    if include_design:
        context["design"] = {k: v["design"] for k, v in
                             (("Enterprise", team.get("policy", {})), ("Team", team)) if "design" in v}
    shared = team.get("incubator", [])
    saved = get("notebook", feature) or {}
    notes = {
        m["name"]: saved[identity(m, team, shared)]
        for m in personal + shared
        if identity(m, team, shared) in saved
    }
    return dict(
        context=context,
        prefs=prefs,
        digest=cache.get("digest"),
        personal=personal,
        shared=team.get("incubator", []),
        notes=notes,
        outcomes=get("outcomes", feature) or [],
    )


def identity(m, team, shared):
    return (
        ("team:" + team["team"] if m in shared else "private") + ":" + m["name"].lower()
    )


def select(data, handle):
    key = text(handle, 28).lower()
    choices = [m for m in data["personal"] + data["shared"] if m["name"].lower() == key]
    require(len(choices) == 1, "Unknown or ambiguous teammate")
    return choices[0]


def change(w, req):
    require(isinstance(req, dict))
    db, user, f = w.journal.path, w.user, w.feature
    data = load(db, user, f, w.locations)
    action = req.get("action")

    def put(k, v, feature=""):
        memory["remember"](db, feature, user, k, v)

    if action == "save":
        m = member(req.get("member"))
        key = m["name"].lower()
        require(
            key not in [p["name"].lower() for p in data["shared"]],
            "Team handles are managed in Git",
        )
        rows = data["personal"]
        exists = any(p["name"].lower() == key for p in rows)
        require(
            exists == bool(req.get("edit")), "Handle already taken or profile missing"
        )
        require(exists or len(rows) < 32, "Up to 32 personal teammates")
        put("members", [p for p in rows if p["name"].lower() != key] + [m])
    elif action == "remove":
        m = select(data, req.get("name"))
        require(m in data["personal"], "Team profiles are read only")
        put("members", [p for p in data["personal"] if p != m])
    elif action == "note":
        m = select(data, req.get("name"))
        note = req.get("note")
        notes = memory["lookup"](db, f, user, "notebook") or {}
        key = identity(m, data["context"], data["shared"])
        if note:
            notes[key] = text(note, 1000)
        else:
            notes.pop(key, None)
        put("notebook", notes, f)
    elif action == "preferences":
        put(
            "preferences",
            {k: text(req[k], 160) for k in ["style", "coaching"] if req.get(k)},
        )
    elif action == "outcome":
        metric = req.get("metric")
        require(metric in ("review", "onboarding", "defects", "resumes"))
        value = req.get("value")
        require(
            type(value) == int and 0 < value <= 100000, "Enter a positive whole number"
        )
        records = data["outcomes"]
        records.append(
            dict(
                metric=metric,
                value=value,
                evidence=text(req.get("evidence")),
                date=datetime.now(timezone.utc).date().isoformat(),
            )
        )
        put("outcomes", records, f)
    elif action == "undo":
        put("outcomes", data["outcomes"][:-1], f)
    elif action == "disconnect":
        put("team", None)
    else:
        raise ValueError("Unknown local action")
    return {"saved": True}
