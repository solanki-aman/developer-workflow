"""Run the cross-repo demo in a temporary workspace, leaving the fixtures intact."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CHECKS = HERE.parent / "checks"


def verify(profile, expected):
    result = subprocess.run(
        [
            sys.executable,
            str(CHECKS / "devflow.py"),
            "--profile",
            str(profile),
            "verify",
        ],
        check=False,
    )
    if result.returncode != expected:
        raise SystemExit(f"Expected exit {expected}, got {result.returncode}")


def main():
    with TemporaryDirectory() as directory:
        root = Path(directory)
        for name in ["api", "ui"]:
            shutil.copytree(CHECKS / name, root / name)
        profile = root / "feature.json"
        shutil.copyfile(CHECKS / profile.name, profile)
        print("1. The API and UI disagree on the event name.", flush=True)
        verify(profile, 1)
        print("\n2. Align the UI with the agreed API event in this copy.", flush=True)
        ui = root / "ui" / "subscriptions.json"
        ui.write_text(json.dumps({"refresh": {"on": "canvas_updated"}}))
        verify(profile, 0)
        print(
            "\n3. Remove the subscriber fixture to show incomplete coverage.",
            flush=True,
        )
        ui.unlink()
        verify(profile, 2)

    print("\n4. Can an automatic retry still erase another edit?", flush=True)
    subprocess.run([sys.executable, str(HERE / "conflict" / "probe.py")], check=True)


if __name__ == "__main__":
    main()
