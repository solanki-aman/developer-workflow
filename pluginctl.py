#!/usr/bin/env python3
"""Build a local plugin marketplace for several clients. Python 3.9+, standard library."""

import argparse, hashlib, json, os, re, shlex, shutil, subprocess, sys, tempfile
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def spec(root):
    cfg = json.loads((root / "plugin-spec.json").read_text(encoding="utf8"))
    require(
        isinstance(cfg, dict)
        and set(cfg) == {"name", "owner", "description", "version", "marketplace"},
        "Expected name, owner, description, version and marketplace",
    )
    require(
        all(isinstance(v, str) and v.strip() for v in cfg.values()),
        "Expected nonempty strings",
    )
    for k in ("name", "marketplace"):
        require(
            re.fullmatch(r"[a-z][a-z0-9]*(-[a-z0-9]+)*", cfg[k]) and len(cfg[k]) <= 64,
            "Invalid " + k,
        )
    require(
        re.fullmatch(r"(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*)){2}", cfg["version"]),
        "Use major.minor.patch",
    )
    return cfg


def catalogs(cfg):
    name, market = cfg["name"], cfg["marketplace"]
    folder = "plugins/" + name
    meta = {k: cfg[k] for k in ("name", "version", "description")}
    shared = {"name": market, "owner": {"name": cfg["owner"]}}
    return {
        ".claude-plugin/marketplace.json": {
            **shared,
            "plugins": [{**meta, "source": "./" + folder}],
        },
        ".cursor-plugin/marketplace.json": {
            **shared,
            "plugins": [{**meta, "source": folder}],
        },
        ".agents/plugins/marketplace.json": {
            "name": market,
            "interface": {"displayName": market.replace("-", " ").title()},
            "plugins": [
                {
                    "name": name,
                    "source": {"source": "local", "path": "./" + folder},
                    "policy": {
                        "installation": "AVAILABLE",
                        "authentication": "ON_INSTALL",
                    },
                    "category": "Productivity",
                }
            ],
        },
        folder
        + "/plugin.json": {
            "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
            **meta,
        },
        folder
        + "/.claude-plugin/plugin.json": {
            **meta,
            "author": {"name": cfg["owner"]},
            "hooks": "./claude/hooks.json",
        },
        folder + "/.cursor-plugin/plugin.json": meta,
        folder + "/.codex-plugin/plugin.json": {**meta, "skills": "./skills/"},
    }


def payload(root, cfg):
    src = root / "plugins" / cfg["name"] / "skills"
    require(
        src.is_dir() and not src.is_symlink(), "Provide skills/<name>/SKILL.md first"
    )
    entries = sorted(src.iterdir())
    require(entries, "No skills found")
    for p in sorted(src.rglob("*")):
        require(
            not p.is_symlink() and (p.is_dir() or p.is_file()),
            "No symlinks or special files: " + str(p),
        )
        require(
            not p.name.startswith(".")
            and p.name not in {"node_modules", "__pycache__"}
            and p.suffix.lower() not in {".key", ".pem", ".pyc"},
            "Remove non-release file: " + str(p),
        )
    for d in entries:
        f = d / "SKILL.md"
        require(
            f.is_file()
            and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", d.name)
            and len(d.name) <= 64,
            "Expected skills/<lowercase-name>/SKILL.md: " + str(d),
        )
        parts = re.split(r"(?m)^---[ \t]*$", f.read_text(encoding="utf8"), maxsplit=2)
        require(
            len(parts) == 3 and not parts[0].strip() and parts[2].strip(),
            "Invalid skill header or empty body: " + str(f),
        )
        fields = dict(re.findall(r"(?m)^(name|description):[ \t]*(.+)$", parts[1]))
        require(
            fields.get("name", "").strip().strip("\"'") == d.name
            and fields.get("description", "").strip(),
            "Skill name must match folder. Include a description: " + str(f),
        )
    data = {
        p: ((json.dumps(v, indent=2, ensure_ascii=False) + "\n").encode(), False)
        for p, v in catalogs(cfg).items()
    }
    for p in sorted(src.rglob("*")):
        if p.is_file():
            data[
                "plugins/" + cfg["name"] + "/" + p.relative_to(src.parent).as_posix()
            ] = (p.read_bytes(), bool(p.stat().st_mode & 0o111))
    # Explicit Claude-only config avoids other hosts auto-loading Claude modules.
    native = src.parent / "claude"
    for filename in ("hooks.json", "register.js"):
        file = native / filename
        require(
            file.is_file() and not file.is_symlink() and not native.is_symlink(),
            "Missing or unsafe Claude module: " + filename,
        )
        data[file.relative_to(root).as_posix()] = (file.read_bytes(), False)
    icon = src.parent / ".claude-plugin" / "icon.png"
    if icon.exists():
        require(icon.is_file() and not icon.is_symlink(), "Check plugin icon")
        data[icon.relative_to(root).as_posix()] = (icon.read_bytes(), False)
    return data


def verify(out, data):
    require(out.is_dir() and not out.is_symlink(), "Build the marketplace first")
    seen = set()
    for f in out.rglob("*"):
        require(
            not f.is_symlink() and (f.is_dir() or f.is_file()),
            "Unsafe release entry: " + str(f),
        )
        if f.is_file():
            key = f.relative_to(out).as_posix()
            require(
                key in data and f.read_bytes() == data[key][0],
                "Unexpected or changed: " + key,
            )
            if os.name == "posix":
                require(
                    bool(f.stat().st_mode & 0o111) == data[key][1],
                    "Executable bit mismatch: " + key,
                )
            seen.add(key)
    require(seen == set(data), "Missing files: " + str(sorted(set(data) - seen)))
    digest = hashlib.sha256()
    for k, (raw, ex) in sorted(data.items()):
        digest.update(k.encode() + b"\0" + bytes([ex]) + hashlib.sha256(raw).digest())
    return digest.hexdigest()


def build(out, data):
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            stage = Path(tmp) / "marketplace"
            for name, (raw, ex) in data.items():
                f = stage / name
                f.parent.mkdir(exist_ok=True, parents=True)
                f.write_bytes(raw)
                f.chmod(0o755 if ex else 0o644)
            verify(stage, data)
            stage.rename(out)
    return verify(out, data)


def install_steps(cfg, out, target):
    name, market = cfg["name"], cfg["marketplace"]
    if target == "claude":
        return [
            [
                "claude",
                "plugin",
                "install",
                name,
                "--marketplace",
                str(out),
                "--scope",
                "user",
                "--json",
            ]
        ]
    if target == "codex":
        return [
            ["codex", "plugin", "marketplace", "add", str(out)],
            ["codex", "plugin", "add", name + "@" + market, "--json"],
        ]
    raise ValueError("Use a team marketplace for " + target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["plan", "build", "check", "install"])
    parser.add_argument(
        "--root", default=".", help="Directory containing plugin-spec.json and plugins/"
    )
    parser.add_argument(
        "--out", default="release", help="Dedicated output directory relative to root"
    )
    parser.add_argument(
        "--target", choices=["claude", "codex"], help="One local client to install into"
    )
    parser.add_argument(
        "--apply", action="store_true", help="Actually run local installation commands"
    )
    args = parser.parse_args()
    root = Path(args.root).resolve()
    cfg = spec(root)
    out = root / args.out
    require(not out.is_symlink(), "Refusing a symlink output")
    out = out.resolve()
    require(
        out != root and not out.is_relative_to(root / "plugins"),
        "Choose a dedicated output directory",
    )
    require(
        not (args.apply or args.target) or args.action == "install",
        "Use --apply or --target with install only",
    )
    if args.action == "plan":
        print("Plugin", cfg["name"], cfg["version"], "in", cfg["marketplace"])
        for p in catalogs(cfg):
            print("  " + p)
        for target in ["claude", "codex"]:
            for cmd in install_steps(cfg, out, target):
                print(shlex.join(cmd))
        print(
            "Cursor: connect published catalog in Team Marketplace and choose install policy."
        )
        return
    data = payload(root, cfg)
    sha = (build if args.action == "build" else verify)(out, data)
    print(f"Verified {len(data)} files in {out}  SHA256 {sha}", flush=True)
    if args.action == "install":
        require(args.target, "Specify --target claude or --target codex")
        steps = install_steps(cfg, out, args.target)
        for cmd in steps:
            print(shlex.join(cmd), flush=True)
        if not args.apply:
            print("Preview only. Pass --apply to run the commands.")
            return
        require(shutil.which(steps[0][0]), "Client CLI missing from PATH")
        for cmd in steps:
            subprocess.run(cmd, check=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        sys.exit("pluginctl: " + str(e))
