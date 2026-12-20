"""Build a silent, annotated video from approved local stills."""

import argparse, base64, hashlib, json, math, os, shutil, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PRESS = ROOT.parents[1] / "team-desk" / "lab" / "press"
CACHE = (
    Path.home()
    / ".pied-piper"
    / "tools"
    / (
        "film-"
        + hashlib.sha256((ROOT / "package-lock.json").read_bytes()).hexdigest()[:16]
    )
)
FPS = 30


def setup():
    CACHE.mkdir(parents=True, exist_ok=True)
    for name in ["package.json", "package-lock.json"]:
        shutil.copyfile(ROOT / name, CACHE / name)
    subprocess.run(
        ["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"],
        cwd=CACHE,
        check=True,
    )


def data(file):
    return base64.b64encode(file.read_bytes()).decode("ascii")


def read_story(file):
    cues = json.loads(file.read_text(encoding="utf8"))
    if not isinstance(cues, list) or not 1 <= len(cues) <= 20:
        raise ValueError("Supply 1–20 scenes")
    directory = file.resolve().parent
    for i, item in enumerate(cues):
        path = (directory / item["image"]).resolve()
        if (
            Path(item["image"]).is_absolute()
            or not path.is_relative_to(directory)
            or not path.is_file()
            or path.stat().st_size > 16000000
        ):
            raise ValueError(
                "Use a local screenshot under the storyboard folder (up to 16 MB)"
            )
        fmt = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".webp": "webp"}[
            path.suffix.lower()
        ]
        frames = item.get("seconds", 5)
        if type(frames) not in (int, float) or not 2 <= frames <= 15:
            raise ValueError("Use 2–15 seconds per scene")
        for k in ["title", "caption"]:
            if not isinstance(item[k], str) or not item[k].strip() or "\n" in item[k]:
                raise ValueError("Provide a short, single-line title and caption")
        focus = item.get("focus")
        if focus is not None:
            x, y, w, h = focus
            if not all(
                type(n) in (int, float) and math.isfinite(n) for n in focus
            ) or not (0 <= x < x + w <= 1 and 0 <= y < y + h <= 1):
                raise ValueError("Focus must fit within the screenshot")
        yield dict(
            index=i,
            count=len(cues),
            image=f"data:image/{fmt};base64," + data(path),
            title=item["title"],
            caption=item["caption"],
            focus=focus,
        ), round(frames * FPS)


def frames(page, file, pipe):
    for cue, length in read_story(file):
        page.evaluate("cue=>window.prepare(cue)", cue)
        for n in range(length):
            if n <= FPS:
                jpeg = base64.b64decode(
                    page.evaluate("time=>window.frame(time)", n / FPS)
                )
            pipe.write(jpeg)


def render(file, out):
    from playwright.sync_api import sync_playwright

    if out.suffix.lower() != ".mp4" or out.exists():
        raise ValueError("Choose a new .mp4 output path")
    esbuild = CACHE / "node_modules" / "esbuild" / "bin" / "esbuild"
    if not esbuild.exists():
        raise RuntimeError("Run render.py --setup once first")
    with tempfile.TemporaryDirectory(
        dir=out.parent
    ) as scratch, sync_playwright() as pw:
        target = Path(scratch) / "clip.mp4"
        js = subprocess.check_output(
            [str(esbuild), "--bundle", "--platform=browser"],
            input=(ROOT / "scene.js").read_bytes(),
            cwd=CACHE,
        )
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        page = browser.new_page(offline=True)
        for family, font in [("Inter", "sans"), ("Mono", "mono")]:
            page.add_style_tag(
                content=f"@font-face{{font-family:{family};font-weight:100 900;src:url(data:font/woff2;base64,{data(PRESS/(font+'.woff2'))})}}"
            )
            page.evaluate("name=>document.fonts.load('24px '+name)", family)
        page.add_script_tag(content=js.decode())
        command = [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "image2pipe",
            "-framerate",
            str(FPS),
            "-c:v",
            "mjpeg",
            "-i",
            "pipe:0",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-preset",
            "veryfast",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(target),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
            try:
                frames(page, file, process.stdin)
            finally:
                process.stdin.close()
            if process.wait():
                raise RuntimeError("FFmpeg encoding failed")
        browser.close()
        os.link(target, out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setup", action="store_true")
    parser.add_argument("storyboard", nargs="?", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.setup:
        setup()
    elif args.storyboard and args.out:
        render(args.storyboard, args.out)
    else:
        parser.error("Use --setup or STORYBOARD --out NEW.mp4")
