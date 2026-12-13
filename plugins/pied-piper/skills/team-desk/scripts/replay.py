"""Score sanitized incident fixtures with the same deterministic PR reviewer."""

from pathlib import Path
import sys, json, runpy

review = runpy.run_path(str(Path(__file__).with_name("review.py")))


def evaluate(suite):
    if not isinstance(suite, list) or not suite:
        raise ValueError("Provide a nonempty list of labeled incidents")
    rows = []
    for case in suite:
        if (
            not isinstance(case, dict)
            or not isinstance(case.get("id"), str)
            or not isinstance(case.get("expected"), list)
            or not all(isinstance(t, str) for t in case["expected"])
        ):
            raise ValueError("Each incident needs an id and expected topics")
        profile = case.get("profile", {})
        patch = case.get("patch", "")
        if (
            not isinstance(patch, str)
            or not isinstance(profile, dict)
            or not (patch or profile)
        ):
            raise ValueError("Supply a sanitized patch or evidence profile")
        report = review["inspect"](
            [dict(repo="fixture", files=[], diff=patch)], [], profile
        )
        actual = {f["topic"] for f in report["findings"]}
        expected = set(case["expected"])
        rows.append(
            dict(
                id=case["id"],
                detected=sorted(actual & expected),
                missed=sorted(expected - actual),
                unexpected=sorted(actual - expected),
            )
        )
    return dict(
        cases=rows,
        matched=sum(not r["missed"] and not r["unexpected"] for r in rows),
        total=len(rows),
    )


if __name__ == "__main__":
    try:
        path = Path(sys.argv[1])
        if path.stat().st_size > 1000000:
            raise ValueError("Limit the suite to 1 MB")
        result = evaluate(json.loads(path.read_text()))
        print(json.dumps(result, indent=2))
        sys.exit(int(result["matched"] != result["total"]))
    except (
        OSError,
        ValueError,
        IndexError,
        KeyError,
        TypeError,
        AttributeError,
    ) as error:
        print("Invalid incident suite:", error, file=sys.stderr)
        sys.exit(2)
