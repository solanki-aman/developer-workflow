# Review a capability across PRs

Run from this folder with Python 3.10+. Work on trusted checkouts, refresh local refs first and keep local profiles outside version control.

## Rollout decision

Ask the developer what must be released and rolled back together. Inventory active controls across repositories and environments before proposing a key. Use one decision per independently releasable capability. A shared control can cover several PRs when team policy allows it.

| Situation | Recommendation |
| --- | --- |
| Same capability, purpose, audience and rollback | Reuse the active key. Confirm each new code path honors it. |
| Separate experiment, release or operational fallback | Keep it independent. Explain mixed states and precedence if another control affects the same capability. |
| Internal change with identical behavior | Keep the required policy. Propose omission only under an adopted risk policy with a written rationale. |
| Rollout complete or superseded | Verify all live consumers first. Remove the obsolete path, tests specific to the retired path and registry entry in deployment-safe order. |

Copy [the example profile](assets/rollout.json), replace the fictional evidence and choose a real review date. Use `required` for a flag on every PR. `risk` is an explicit alternative that permits omission for `internal` only. Classify other changes as `release`, `experiment` or `operations`. The last can remain long-lived with periodic review. Use `existing: []` only after an inventory. Record `interaction` when adding a second control in the same active scope. Document behavior with both on, both off and each mixed combination. Prefer a single mutually exclusive variant when states cannot coexist. Never silently change policy or modify a remote flag.

```sh
python3 -I scripts/gate.py --review-config /path/to/profile.json \
  --repo api /path/to/api origin/main --repo ui /path/to/ui origin/main
```

This optional local or CI check returns 0 for no blocking findings, 1 for policy issues, generic names or agent handoffs, and 2 for invalid input or incomplete checkouts and truncated diffs. Configure the command explicitly in the project that owns the policy. The profile records assertions. Inspect actual flag evaluation, rollout configuration and test output separately. The command cannot verify a remote registry, enforce branch protection or prove the switch works.

## Code that explains itself

Choose a domain noun for a value and a verb with an object for an action. Prefer `saveDraft` to `processData`. Match the language and nearby conventions. Keep public wire names compatible. Delete comments that narrate obvious operations. Keep relevant constraints, invariants, compatibility rationale, required notices and public documentation. Never store instructions to the next agent or session notes in source, comments, docstrings or test names.

The check looks for common declarations, generic names and comment patterns on added, tracked lines in common source files. Five consecutive added comment lines trigger a review suggestion only. This is a heuristic. Review multiline strings, unconventional syntax, generated files, unsupported languages and untracked additions separately.

## Trace an unchanged consumer

Run `scripts/desk.py --view review` with the same repo and profile arguments. For a full JSON report use `--scan`. Supply `dependencies` for verified transitive paths and `symbols` for stable contract identifiers keyed by changed or reachable `repo:path`. A fixed-string search checks tracked working files in all supplied repositories, including unchanged consumers. Up to 12 identifiers and 30 matches per identifier per checkout are shown in the full report. Confirm proposed edges in code before adding them to the map. Missing text matches cannot rule out dynamic dispatch.

## Replay incidents

```sh
python3 -I scripts/replay.py assets/incidents.json
```

The [sample suite](assets/incidents.json) includes fictional regressions and a clean change. Build a private suite with sanitized historical patches or frozen evidence profiles. Label expected finding topics before running the tool. Include clean controls and hold out recent incidents when tuning. Review missed and unexpected topics separately. Exit 1 means the topic sets differ and 2 indicates invalid input. This scores the deterministic reviewer at topic level. It does not execute historical code, call a model or measure production recall.

## Resume work

Record a `checkpoint` with `text` and `nextStep` via the [local journal](reference.md). Open Team Pulse again with the same home, user and feature. The summary counts subsequent recorded changes and shows the latest four. It excludes private chat and other people's checkpoints. It cannot infer unrecorded Git activity or channel history.
