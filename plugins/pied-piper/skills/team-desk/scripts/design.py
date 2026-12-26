"""Local design exploration from a validated Piper handoff."""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
FILES = ("DESIGN.md", "tokens.css", "components.json")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(path, limit=65536):
    check(path.is_file() and not path.is_symlink() and path.stat().st_size <= limit,
          "Check file size, type and location: " + path.name)
    return path.read_text(encoding="utf8")


def bundle(folder):
    folder = folder.resolve(strict=True)
    check(folder.is_dir(), "Choose a design system folder")
    result = {}
    for name in FILES:
        path = folder / name
        if path.exists():
            result[name] = read(path)
    check(result, "Expected DESIGN.md, tokens.css or components.json")
    return validate(result)


# Narrow, portable subset of CSS for presentation and video authoring.
MEDIA = ("background", "text", "accent", "font")


def media_tokens(layers, complete=True):
    result = {}
    for label, pack in layers:
        css = re.sub(r"/\*.*?\*/", "", pack.get("tokens.css", ""), flags=re.S)
        seen = set()
        for key, value in re.findall(r"--media-([\w-]+)\s*:\s*([^;{}]*)", css):
            value = value.strip()
            check(key in MEDIA and key not in seen, "Unknown or duplicate media token in " + label)
            seen.add(key)
            pattern = r"[A-Za-z][A-Za-z0-9 .-]{0,63}" if key == "font" else r"#[a-fA-F0-9]{6}"
            check(re.fullmatch(pattern, value), "Invalid --media-" + key)
            result.setdefault(key, value)
    if complete:
        missing = sorted(set(MEDIA) - result.keys())
        check(not missing, "Set organization or team --media- tokens for " + ", ".join(missing))
    if "background" in result and "text" in result:
        def luminance(color):
            channels = [int(color[i:i+2], 16)/255 for i in (1,3,5)]
            linear = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in channels]
            return sum(a*b for a,b in zip(linear, (.2126,.7152,.0722)))
        low, high = sorted(luminance(result[k]) for k in ("text","background"))
        check((high+.05)/(low+.05) >= 4.5, "Increase media text contrast against background")
    return result


def validate(data):
    check(isinstance(data, dict) and set(data) <= set(FILES), "Unsupported design file")
    for value in data.values():
        check(isinstance(value, str) and len(value.encode()) <= 65536, "Expected bounded design text")
    media_tokens([("design",data)], complete=False)
    if "components.json" in data:
        catalog = json.loads(data["components.json"])
        check(isinstance(catalog, dict) and len(catalog) <= 150 and
              all(isinstance(v, str) and 0 < len(v) <= 300 and 0 < len(k) <= 80
                  for k, v in catalog.items()), "Map component names to short descriptions")
    return data


def system(layers, ui):
    tokens, catalog, docs = {}, {}, []
    for label, layer in layers:
        validate(layer)
        if layer.get("DESIGN.md"):
            docs.append(dict(source=label, text=layer["DESIGN.md"]))
        css = re.sub(r"/\*.*?\*/", "", layer.get("tokens.css", ""), flags=re.S)
        for name, value in re.findall(r"(--[\w-]+)\s*:\s*([^;{}]+)", css):
            tokens.setdefault(name, value.strip())
        for name, use in json.loads(layer.get("components.json", "{}")).items():
            catalog.setdefault(name, use)
    found = []
    if ui:
        ui = ui.resolve(strict=True)
        for sub in ("src/components", "components"):
            root = ui / sub
            if not root.is_dir() or root.resolve() != root:
                continue
            for path in root.rglob("*"):
                if (path.suffix in {".tsx", ".jsx", ".vue", ".svelte"} and path.is_file()
                        and path.resolve() == path):
                    found.append(str(path.relative_to(ui)))
                    check(len(found) <= 500, "Select a smaller UI root")
    return dict(tokens=tokens, components=catalog, rules=docs, candidates=sorted(found))


def write(path, value):
    with path.open("x", encoding="utf8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)


def build(args):
    handoff = runpy.run_path(str(ROOT / "scripts/handoff.py"))
    data = handoff["validate"](handoff["load"](args.handoff))
    check(any(a["examples"] for a in data["api"]), "Supply at least one sanitized API scenario")
    team = runpy.run_path(str(ROOT / "scripts/team.py"))
    ctx = team["load"](args.home/"desk.sqlite", args.user, include_design=True)["context"]
    check(ctx.get("management") in (None, "current"), "Review your managed assignment first")
    layers = [(k, v) for k, v in ctx.get("design", {}).items()]
    for label, folder in [("Local system", args.system), ("Local team", args.team_system)]:
        if folder:
            layers.append((label, bundle(folder)))
    data["design"] = system(layers, args.ui)
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, sort_keys=True)
    page = (ROOT/"assets/prototype.html").read_text(encoding="utf8")
    stamp = hashlib.sha256((page + payload).encode()).hexdigest()
    page = page.replace("__STAMP__", stamp).replace("__DATA__", payload.replace("<", r"\u003c"))
    with args.out.open("x", encoding="utf8") as f:
        f.write(page)
    return dict(file=str(args.out), fingerprint=stamp, operations=len(data["api"]),
                components=len(data["design"]["candidates"]), tokens=len(data["design"]["tokens"]))


async def fetch(binary, project, name):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    check(binary.is_absolute() and binary.is_file() and binary.resolve() != Path("/usr/bin/od"),
          "Select the approved absolute Open Design CLI path")
    check(str(uuid.UUID(project)) == project.lower(),
          "Supply an explicit Open Design project ID")
    check(name in FILES, "Unsupported import")
    server = StdioServerParameters(command=str(binary), args=["mcp"])
    async with stdio_client(server) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            reply = await session.call_tool("get_file", arguments=dict(project=project, path=name,
                                                                       offset=0, limit=2000))
            check(not reply.isError and len(reply.content) == 1 and reply.content[0].type == "text",
                  "Expected a complete exact-project file without paging markers")
            value = reply.content[0].text
            check(not value.startswith("[od:"), "Review the project ID and file length")
            return validate({name: value})[name]


def compare(args):
    from PIL import Image, ImageChops
    selection = json.loads(read(args.selection))
    page = read(args.prototype, 4000000)
    marker = re.search(r'const stamp = "([a-f0-9]{64})"', page)
    check(marker and isinstance(selection, dict) and selection.get("fingerprint") == marker[1],
          "Selection does not match this prototype")
    check(selection.get("direction") in ("Focus", "Compare", "Timeline"), "Choose a valid direction")
    source = re.search(r'<script type="application/json" id="brief">(.*?)</script>', page, re.S)
    check(source, "Missing handoff")
    brief = json.loads(source[1])
    payload = json.dumps(brief, ensure_ascii=False, allow_nan=False, sort_keys=True)
    template = page[:source.start(1)] + "__DATA__" + page[source.end(1):]
    template = template.replace(marker[1], "__STAMP__", 1)
    check(hashlib.sha256((template + payload).encode()).hexdigest() == marker[1], "Prototype changed")
    cases = [case for op in brief["api"] if op["operation"] == selection.get("operation")
             for case in op["examples"] if case["state"] == selection.get("scenario")]
    check(len(cases) == 1, "Choose one matching operation and scenario")
    response = cases[0]["response"]
    count = len(response) if isinstance(response, list) else 1
    check(type(selection.get("events")) is int and 0 <= selection["events"] <= count,
          "Invalid replay position")

    def capture(path):
        with Image.open(path) as im:
            check(im.format == "PNG" and im.width*im.height <= 16000000, "Use PNG captures up to 16 MP")
            rgba = im.convert("RGBA")
            bg = Image.new("RGB", im.size, "white")
            bg.paste(rgba, mask=rgba.getchannel("A"))
            return bg
    before, after = capture(args.reference), capture(args.actual)
    check(before.size == after.size, "Match viewport and scale before review")
    r, g, b = ImageChops.difference(before, after).split()
    mask = ImageChops.lighter(r, ImageChops.lighter(g, b)).point(lambda v: 255 if v > 12 else 0)
    count = mask.histogram()[255]
    heat = Image.blend(after, Image.new("RGB", after.size, "white"), .7)
    heat.paste("#be1648", mask=mask)
    with args.out.open("xb") as f:
        heat.save(f, "PNG")
    return dict(selection=selection, changed_pixels=count, bounds=mask.getbbox(),
                changed_fraction=count/(before.width*before.height), diff=str(args.out))


def main(argv):
    parser = argparse.ArgumentParser(prog="piper design")
    sub = parser.add_subparsers(dest="action", required=True)
    inspect = sub.add_parser("discover")
    inspect.add_argument("folder", type=Path)
    prototype = sub.add_parser("prototype")
    prototype.add_argument("handoff", type=Path)
    for opt in ("system", "team-system", "ui"):
        prototype.add_argument("--"+opt, type=Path)
    prototype.add_argument("--home", type=Path, default=Path.home()/".pied-piper")
    prototype.add_argument("--user", default=os.getenv("USER", "Developer"))
    review = sub.add_parser("compare")
    for opt in ("selection", "prototype", "reference", "actual"):
        review.add_argument("--"+opt, type=Path, required=True)
    adapter = sub.add_parser("import")
    adapter.add_argument("--binary", type=Path, required=True)
    adapter.add_argument("--project", required=True)
    adapter.add_argument("--file", choices=FILES, required=True)
    for command in (inspect, prototype, review, adapter):
        command.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    os.umask(0o077)
    try:
        if args.action == "prototype":
            result = build(args)
        elif args.action == "compare":
            result = compare(args)
        elif args.action == "discover":
            pack = bundle(args.folder)
            write(args.out, pack)
            result = dict(files=list(pack), bundle=str(args.out))
        else:
            check(args.out.is_dir(), "Choose an existing private staging directory")
            target = args.out / args.file
            check(not target.exists(), "Destination already exists")
            try:
                value = asyncio.run(asyncio.wait_for(fetch(args.binary, args.project, args.file), 30))
            except ImportError:
                raise
            except Exception:
                parser.error("MCP read failed. Verify the approved CLI, exact project and complete file.")
            with target.open("x", encoding="utf8") as f:
                f.write(value)
            result = dict(staged=str(target))
        print(json.dumps(result, indent=2))
    except ImportError as exc:
        parser.error("Missing optional dependency: " + str(exc.name))
    except (ValueError, OSError, TypeError, RecursionError) as exc:
        parser.error(str(exc))
