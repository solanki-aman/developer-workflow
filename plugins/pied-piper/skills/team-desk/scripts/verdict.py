"""Sign a private review against the exact patch and verify it in CI.

Uses the reviewer's SSH key through ssh-keygen. No server, token or stored secret.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

GUIDE = Path(__file__).resolve().parents[2] / "coach/scripts/guide.py"
FOLDER = ".piper/verdicts"
SIGNERS = ".piper/allowed_signers"
NAMESPACE = "pied-piper-review"
REVIEWER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._%+@-]{0,199}")
NAME = re.compile(r"[0-9a-f]{64}-[0-9a-f]{12}\.json")
LIMIT = 16384
FIELDS = {"version", "patch", "reviewer", "result", "findings"}


class Unmet(Exception):
    """The policy was evaluated and the patch lacks a valid verdict."""


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def git(root, *args):
    p = subprocess.run(["git", "-C", str(root), "-c", "core.quotePath=true", *args],
                       capture_output=True, timeout=120)
    require(p.returncode == 0, "Git failed: " + p.stderr.decode(errors="replace").strip()[:300])
    return p.stdout


def commit(root, ref):
    require(not ref.startswith("-"), "Check the Git revision")
    return git(root, "rev-parse", "--verify", ref + "^{commit}").decode().strip()


def merge_base(root, base, head):
    found = git(root, "merge-base", "--all", base, head).decode().split()
    require(len(found) == 1, "Expected one merge base. Update the branch or fetch full history.")
    return found[0]


def patch_id(root, base, head):
    """Hash the patch like git patch-id, but keep whitespace and binary content.

    Line numbers and blob IDs are dropped, so a clean rebase keeps the same value.
    """
    raw = git(root, "diff-tree", "-r", "-p", "--text", "--no-renames", "--no-ext-diff",
              "--no-textconv", "--no-color", "--full-index", "--submodule=short", "-U3",
              "--diff-algorithm=myers", "--src-prefix=a/", "--dst-prefix=b/",
              merge_base(root, base, head), head, "--", ".", ":(top,exclude)" + FOLDER)
    require(raw.strip(), "No changes to review")
    digest = hashlib.sha256()
    for line in raw.split(b"\n"):
        # File content always starts with +, -, space or a backslash.
        if line.startswith(b"index "):
            continue
        digest.update((b"@@" if line.startswith(b"@@ ") else line) + b"\n")
    return digest.hexdigest()


def canonical(payload):
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


def filename(payload):
    who = hashlib.sha256(payload["reviewer"].encode()).hexdigest()[:12]
    return payload["patch"] + "-" + who + ".json"


def envelope(raw):
    require(len(raw) <= LIMIT, "Verdict is too large")
    data = json.loads(raw)
    require(isinstance(data, dict) and set(data) == {"payload", "signature"}, "Unexpected verdict fields")
    p = data["payload"]
    require(isinstance(p, dict) and set(p) == FIELDS and type(p["version"]) is int and p["version"] == 1,
            "Unsupported verdict")
    require(isinstance(p["patch"], str) and re.fullmatch(r"[0-9a-f]{64}", p["patch"])
            and isinstance(p["reviewer"], str) and REVIEWER.fullmatch(p["reviewer"])
            and p["result"] in ("pass", "pass_with_notes") and isinstance(p["findings"], dict)
            and isinstance(data["signature"], str), "Malformed verdict")
    return data


def signature_ok(data, signers):
    with tempfile.TemporaryDirectory() as tmp:
        allowed, sig = Path(tmp, "signers"), Path(tmp, "sig")
        allowed.write_bytes(signers)
        sig.write_text(data["signature"])
        p = subprocess.run(["ssh-keygen", "-Y", "verify", "-f", str(allowed), "-I", data["payload"]["reviewer"],
                            "-n", NAMESPACE, "-s", str(sig)],
                           input=canonical(data["payload"]), capture_output=True, timeout=20)
        return p.returncode == 0


def signing_key(root, given):
    if given:
        return given
    p = subprocess.run(["git", "-C", str(root), "config", "--type=path", "user.signingKey"],
                       capture_output=True, text=True, timeout=20)
    key = Path(p.stdout.strip() or "missing").expanduser()
    require(p.returncode == 0 and key.is_file(), "Pass --key with the path to your SSH key")
    return key


def sign(args):
    root = Path(git(args.repo, "rev-parse", "--show-toplevel").decode().strip())
    dirty = git(root, "status", "--porcelain", "--untracked-files=no", "--", ".", ":(top,exclude)" + FOLDER)
    require(not dirty.strip(), "Commit tracked changes first. A verdict covers commits only.")
    review = runpy.run_path(str(GUIDE))["batch"](json.loads(args.findings.read_text()))["findings"]
    blocking = [x for x in review["confirmed"] if x["impact"] != "low"]
    require(not blocking, "Fix the confirmed findings first: " + "; ".join(x["claim"] for x in blocking[:3]))
    counts = {k: len(v) for k, v in review.items()}
    reviewer = args.reviewer or git(root, "config", "user.email").decode().strip()
    require(REVIEWER.fullmatch(reviewer), "Check the reviewer identity")
    payload = dict(version=1, patch=patch_id(root, commit(root, args.base), commit(root, "HEAD")),
                   reviewer=reviewer, result="pass_with_notes" if any(counts.values()) else "pass",
                   findings=counts)
    if args.approve is None:
        return dict(signed=False, payload=payload, next="Review this, then repeat with --approve PATCH")
    require(args.approve == payload["patch"], "The patch changed since the preview. Review it again.")
    key = signing_key(root, args.key)
    with tempfile.TemporaryDirectory() as tmp:
        body = Path(tmp, "verdict")
        body.write_bytes(canonical(payload))
        # Keep the terminal attached so ssh-keygen can ask for a passphrase.
        p = subprocess.run(["ssh-keygen", "-Y", "sign", "-f", str(key), "-n", NAMESPACE, str(body)],
                           stdout=subprocess.DEVNULL)
        require(p.returncode == 0, "Signing failed. Check the key.")
        data = dict(payload=payload, signature=Path(tmp, "verdict.sig").read_text())
    out = root / FOLDER / filename(payload)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2) + "\n")
    return dict(signed=True, payload=payload, file=str(out.relative_to(root)), next="Commit this file with the PR")


def verify(args):
    root = Path(args.repo)
    base, head = commit(root, args.base), commit(root, args.head)
    require(args.minimum > 0, "Use a minimum of at least 1")
    # Trust keys from the base branch only. A PR cannot approve its own signer.
    try:
        signers = git(root, "cat-file", "blob", base + ":" + SIGNERS)
    except ValueError:
        raise ValueError("No " + SIGNERS + " on the base branch") from None
    patch = patch_id(root, base, head)
    changed = git(root, "diff-tree", "-r", "-z", "--no-renames", merge_base(root, base, head), head,
                  "--", ":(top)" + FOLDER).split(b"\0")
    # The folder is outside the patch ID, so allow nothing but verdicts in it.
    for meta, path in zip(changed[::2], changed[1::2]):
        mode, blob, status = (meta.split()[i].decode() for i in (1, 3, 4))
        name = path.decode(errors="replace")
        if not NAME.fullmatch(name.removeprefix(FOLDER + "/")) or (status != "D" and mode != "100644"):
            raise Unmet("Unexpected file in " + FOLDER + ": " + ascii(name))
        if status != "D":
            try:
                data = envelope(git(root, "cat-file", "blob", blob))
            except (ValueError, RecursionError):
                raise Unmet("Invalid verdict file: " + name) from None
            if filename(data["payload"]) != name.rsplit("/", 1)[1]:
                raise Unmet("Verdict name does not match its content: " + name)
    accepted, stale = {}, 0
    for row in git(root, "ls-tree", "-z", head, FOLDER + "/").split(b"\0"):
        name = row.partition(b"\t")[2].decode(errors="replace").rsplit("/", 1)[-1]
        if not NAME.fullmatch(name):
            continue
        if not name.startswith(patch):
            stale += 1
            continue
        data = envelope(git(root, "cat-file", "blob", row.split()[2].decode()))
        if data["payload"]["patch"] == patch and signature_ok(data, signers):
            accepted[data["payload"]["reviewer"]] = data["payload"]["result"]
    if len(accepted) < args.minimum:
        raise Unmet(f"{len(accepted)} of {args.minimum} valid verdicts for patch {patch[:12]}."
                    + (" Earlier verdicts cover a different patch. Review the change again." if stale else ""))
    return dict(verified=True, patch=patch, reviewers=accepted)


def main(argv):
    parser = argparse.ArgumentParser(prog="piper verdict", description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    make = sub.add_parser("sign", help="Preview a verdict. Add --approve PATCH to sign it")
    make.add_argument("--findings", type=Path, required=True, help="JSON array from the private review")
    make.add_argument("--reviewer", help="Identity in allowed_signers. Defaults to Git user.email")
    make.add_argument("--key", type=Path, help="SSH key path. Defaults to Git user.signingKey")
    make.add_argument("--approve", metavar="PATCH")
    check = sub.add_parser("verify", help="Exit 0 verified, 1 missing or stale, 2 could not check")
    check.add_argument("--head", default="HEAD")
    check.add_argument("--minimum", type=int, default=1)
    for p in (make, check):
        p.add_argument("--base", required=True)
        p.add_argument("--repo", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    try:
        print(json.dumps((sign if args.action == "sign" else verify)(args), indent=2))
        return 0
    except Unmet as exc:
        print(exc, file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
