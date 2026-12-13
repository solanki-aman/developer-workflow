"""Changed-line conventions and rollout decisions for the local reviewer."""

from datetime import date
import re

VAGUE = {
    "data",
    "thing",
    "stuff",
    "temp",
    "tmp",
    "helper",
    "manager",
    "misc",
    "utils",
    "doStuff",
    "do_stuff",
    "process_data",
    "handle_it",
    "new_feature",
    "handleIt",
    "processData",
    "newFeature",
}
NAME = re.compile(
    r"^\s*(?:(?:export|public|static|async|default|private)\s+)*(?:def|class|function|const|let|var|func|fn|interface|type)\s+([A-Za-z_]\w*)"
)
HANDOFF = re.compile(
    r"(?i)(?:@(?:agent|claude|codex|cursor)\b|\b(?:next|future|other|ai)\s+(?:coding\s+)?agent\b|\b(?:agent|claude|codex|cursor)\s*(?:handoff|instructions?|todo|:)|\bhandoff to\b)"
)
FLAG = re.compile(r"[a-z][a-z0-9]*(?:_[a-z][a-z0-9]*){1,5}")


def conventions(repo):
    path = None
    number = 0
    count = 0
    for line in repo.get("diff", "").splitlines():
        if line.startswith("diff --git "):
            path = None
            number = 0
        if not number and line.startswith("+++ b/"):
            path = line[6:]
        if line.startswith("@@ "):
            m = re.match(r"@@ -[0-9,]+ \+(\d+)", line)
            number = int(m[1]) if m else 0
            count = 0
            continue
        if not number or not path or not line.startswith(("+", " ")):
            continue
        source = f'{repo["repo"]}:{path}:{number}'
        number += 1
        if line.startswith(" ") or not path.endswith(
            (
                ".py",
                ".ts",
                ".js",
                ".tsx",
                ".jsx",
                ".mjs",
                ".java",
                ".go",
                ".rs",
                ".kt",
                ".cs",
                ".swift",
            )
        ):
            count = 0
            continue
        body = line[1:]
        match = NAME.match(body)
        if path.endswith(".py") and not match:
            match = re.match(r"^\s*([A-Za-z_]\w*)\s*(?::[^=]+)?=(?!=)", body)
        if match and match[1].strip("_") in VAGUE:
            yield "naming", f"Replace {match[1]} with the domain action or object.", source
        marker = "#" if path.endswith(".py") else r"//|/\*|\*"
        comment = re.match(r"^\s*(?:" + marker + r")\s*(.*)", body)
        count = count + 1 if comment else 0
        if count == 5:
            yield "comments", "Review this comment block. Keep the constraint or rationale and remove narration.", source
        if comment and HANDOFF.search(comment[1]):
            yield "handoff", "Move agent instructions out of source. Use a private task or handoff.", source
        elif not comment:
            stripped = re.sub(r"""(["'\x60])(?:\\.|(?!\1).)*\1""", "", body)
            tail = re.search("#" if path.endswith(".py") else r"//|/\*", stripped)
            if tail and HANDOFF.search(stripped[tail.end() :]):
                yield "handoff", "Remove the inline agent handoff.", source


def rollout(cfg, today=None):
    if not isinstance(cfg, dict):
        raise ValueError("Expected a rollout object")
    today = today or date.today()
    issues = []
    scope = cfg.get("scope")
    mode = cfg.get("mode")
    if mode not in ("required", "risk"):
        raise ValueError("Use required or risk mode")
    if not isinstance(scope, str) or not FLAG.fullmatch(scope):
        raise ValueError("Use a short semantic scope, e.g. draft_recovery")
    change = cfg.get("change")
    if change not in ("internal", "release", "experiment", "operations"):
        raise ValueError("Classify the change")
    existing = cfg.get("existing", [])
    if not isinstance(existing, list) or any(not isinstance(f, dict) for f in existing):
        raise ValueError("Provide a list of current flags")
    if any(not isinstance(f.get("key"), str) or not f["key"].strip() for f in existing):
        raise ValueError("Every inventoried control needs a key")
    if len({f["key"] for f in existing}) != len(existing):
        raise ValueError("Duplicate key in flag inventory")
    matches = [
        f
        for f in existing
        if f.get("scope") == scope
        and f.get("purpose") == change
        and f.get("sameRollback") is True
        and f.get("sameAudience") is True
        and f.get("active") is True
    ]
    if len(matches) > 1:
        issues.append(
            "Multiple controls govern this rollout. Consolidate or clarify ownership."
        )
    need = mode == "required" or change != "internal"
    action = "reuse" if need and matches else "create" if need else "omit"
    key = cfg.get("key")
    if need:
        if "existing" not in cfg:
            issues.append("Inventory existing controls before proposing a new key.")
        prior = [
            f
            for f in existing
            if f.get("active") is True
            and f.get("scope") == scope
            and f.get("key") != key
        ]
        if (
            prior
            and not matches
            and not (
                isinstance(cfg.get("interaction"), str) and cfg["interaction"].strip()
            )
        ):
            issues.append(
                "Explain which existing control wins, how mixed states are tested and when the old path retires."
            )
        if (
            not isinstance(key, str)
            or not FLAG.fullmatch(key)
            or re.search(
                r"(?:^|_)(?:flag|temp|new|stuff|misc|v\d+|pr\d+|ticket\d+)(?:_|$)", key
            )
        ):
            issues.append(
                "Use a semantic capability key without ticket, version or flag suffix."
            )
        if matches and key not in [m.get("key") for m in matches]:
            issues.append(
                "Reuse the matching control or document a distinct release boundary."
            )
        if not matches and any(f.get("key") == key for f in existing):
            issues.append(
                "Key already controls a different rollout. Avoid coupling unrelated releases."
            )
        for field in ("owner", "rollback", "offTest", "onTest", "reason"):
            if not isinstance(cfg.get(field), str) or not cfg[field].strip():
                issues.append("Missing " + field)
        try:
            if date.fromisoformat(cfg.get("reviewBy", "")) <= today:
                issues.append(
                    "Review date reached. Retire or explicitly renew the control."
                )
        except (ValueError, TypeError):
            issues.append("Set reviewBy to a future ISO date.")
        if change != "operations" and not (
            isinstance(cfg.get("removeWhen"), str) and cfg["removeWhen"].strip()
        ):
            issues.append("Define the removal condition.")
    elif key:
        issues.append("Explain the independent release risk before adding a control.")
    elif not isinstance(cfg.get("reason"), str) or not cfg["reason"].strip():
        issues.append("Explain why behavior and rollback are unchanged.")
    return dict(
        action=action,
        scope=scope,
        candidates=[f.get("key") for f in matches],
        issues=issues,
    )


def check_order(trace):
    """Compare a complete stream against event ordinals assigned at ingress."""
    keys = {
        "arrivals",
        "sent",
        "received",
        "revealed",
        "announced",
        "visual",
        "reading",
    }
    if not isinstance(trace, dict) or set(trace) != keys:
        raise ValueError(
            "Incomplete order trace. Include arrivals, sent, received, revealed, announced, visual and reading."
        )

    def valid(sequence):
        return (
            isinstance(sequence, list)
            and len(sequence) <= 200
            and all(type(n) == int and n > 0 for n in sequence)
        )

    blocks = trace["arrivals"]
    if not valid(blocks) or not blocks:
        raise ValueError("Provide 1–200 anonymous block ordinals at ingress")
    expected = list(range(1, len(blocks) + 1))
    issues = []
    for stage in ("sent", "received", "revealed", "announced"):
        actual = trace[stage]
        if not valid(actual):
            raise ValueError("Expected event ordinals for " + stage)
        if actual != expected:
            first = next(
                (i for i, (a, b) in enumerate(zip(expected, actual)) if a != b),
                min(len(expected), len(actual)),
            )
            issues.append(
                f"{stage} diverged at position {first+1}. Check for overtaking, a gap or a duplicate."
            )
    for stage in ("visual", "reading"):
        frames = trace[stage]
        if not isinstance(frames, list) or not all(valid(f) for f in frames):
            raise ValueError("Expected block lists for " + stage)
        if len(frames) != len(blocks):
            issues.append(f"{stage} needs one frame per meaningful event.")
            continue
        visible = []
        for i, block in enumerate(blocks):
            if block not in visible:
                visible.append(block)
            if frames[i] != visible:
                issues.append(
                    f"{stage} block order changed at event {i+1}. Update existing blocks in place."
                )
                break
    return issues
