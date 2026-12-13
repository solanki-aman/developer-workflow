"""Synthetic in-memory contract. No HTTP server, authentication or database."""

from copy import deepcopy

ROUTE = "/v2/canvases/c42/widgets/w7"
DRAFT = "Q4 revenue outlook"
CURRENT = "Q4 revenue by region"


def initial():
    return {"version": 8, "title": CURRENT}


def request(version):
    return {
        "method": "PATCH",
        "path": ROUTE,
        "headers": {"If-Match": f'"{version}"'},
        "body": {"title": DRAFT},
    }


def patch(row, req, guarded=True):
    """Compare and write in a single-threaded simulation."""
    if guarded and req["headers"]["If-Match"] != f'"{row["version"]}"':
        return 412, {"error": "version_conflict", "current_version": row["version"]}
    row.update(version=row["version"] + 1, title=req["body"]["title"])
    return 200, deepcopy(row)


def display(status):
    if status == 412:
        return (
            "Version conflict",
            "Draft kept. Compare with the latest title before retrying.",
        )
    return "Saved", "Your title is now visible to everyone."


def run(version, guarded):
    row = initial()
    req = request(version)
    status, body = patch(row, req, guarded)
    return dict(
        request=req,
        status=status,
        response=body,
        stored=row,
        banner=display(status)[0],
        draft=req["body"]["title"],
    )


if __name__ == "__main__":
    import json

    print(
        json.dumps(
            {
                "before_stale": run(7, False),
                "after_stale": run(7, True),
                "after_current": run(8, True),
            },
            indent=2,
        )
    )
