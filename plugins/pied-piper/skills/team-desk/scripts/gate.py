"""Run conventions and rollout checks on tracked changes without executing repository code."""

import argparse, runpy, sys, json
from pathlib import Path

desk = runpy.run_path(str(Path(__file__).with_name("desk.py")))
rules = desk["review"]["quality"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", action="append", nargs=3, required=True)
    p.add_argument("--review-config", type=Path, required=True)
    p.add_argument(
        "--ordered-blocks", action="store_true", help="Require a complete order trace"
    )
    args = p.parse_args()
    profile = desk["review"]["load_config"](args.review_config)
    if "rollout" not in profile:
        raise ValueError("Missing rollout decision")
    decision = rules["rollout"](profile["rollout"])
    if args.ordered_blocks and "order" not in profile:
        raise ValueError("Ordered blocks need an order trace")
    checks = (
        [("order", issue, "stream") for issue in rules["check_order"](profile["order"])]
        if "order" in profile
        else []
    )
    gaps = []
    for alias, path, base in args.repo:
        repo = desk["git_snapshot"](alias, path, base)
        if repo.get("error") or repo.get("truncated"):
            gaps.append(alias)
        checks.extend(rules["conventions"](repo))
    print(
        json.dumps(dict(rollout=decision, findings=checks, incomplete=gaps), indent=2)
    )
    return (
        2
        if gaps
        else int(bool(decision["issues"] or any(v[0] != "comments" for v in checks)))
    )


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as e:
        print(e, file=sys.stderr)
        sys.exit(2)
