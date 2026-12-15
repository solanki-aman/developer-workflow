# Example PR · Keep a teammate’s saved title when edits collide

**Sample Jira ticket JIRA-203** · Fictional change, backed by a runnable in-memory simulation.

Aman opens version 7. Maya saves a new title at version 8. Before this change, Aman's older draft could replace Maya's work. The proposed service rejects the outdated save and the client retains the draft.

**Review first** — Does any client silently retry the old draft against the newest version? [Read the service guard](canvas.py#L21-L26), then [the simulated retry](probe.py) and [the four tests](test_canvas.py).

## Decision

The ticket suggested “retry automatically.” The developer chose to pause on a same-field conflict. Retrying would be easier for people editing independent fields, but this example has only one field. A field-aware merge needs separate evidence.

| Component | What to inspect | Evidence |
| --- | --- | --- |
| API | Compare the expected version and save atomically | Single-threaded simulation only |
| UI | Keep the draft and offer a comparison after rejection | State and banner simulated |
| Other clients | Check whether they replace the version and resend | Actual clients unavailable |

```mermaid
sequenceDiagram
    participant A as Aman
    participant UI as Editor
    participant API as Save service
    A->>UI: Save title
    UI->>API: PATCH with the version Aman opened
    alt Version still current
        API-->>UI: 200, saved title and next version
        UI-->>A: Saved
    else Maya has already saved
        API-->>UI: 412, current version 8
        UI-->>A: Keep draft and offer comparison
    end
```

## Request and responses

Illustrative HTTP rendering of the Python fixture. No network call is made.

```http
PATCH /v2/canvases/c42/widgets/w7 HTTP/1.1
If-Match: "7"
Content-Type: application/json

{"title":"Q4 revenue outlook"}
```

With version 8 already stored, the stale request returns the following response.

```http
HTTP/1.1 412 Precondition Failed
Content-Type: application/json

{"error":"version_conflict","current_version":8}
```

A save intentionally made against version 8 succeeds.

```http
HTTP/1.1 200 OK
Content-Type: application/json

{"version":9,"title":"Q4 revenue outlook"}
```

## Reproduce from the repository root

```sh
python3 examples/conflict/canvas.py
python3 -m unittest discover -s examples/conflict -v
python3 examples/conflict/probe.py
```

| Scenario | Observed in the fixture |
| --- | --- |
| Unprotected save of version 7 | Overwrites version 8 |
| Guarded save of version 7 | Rejects it and keeps the draft |
| Replay the identical request | Still rejected |
| Replace the version automatically and retry | Overwrites Maya's title |

**Review finding** — Four green tests leave a blind spot. A client can still bypass the user's choice by silently changing the precondition. The probe demonstrates the risk. It does not establish that a production client behaves this way.

**Reviewer question** — “Can you show what each client sends after a 412, and a test that verifies there is no second write until the user confirms?”

**Rollout** — Check that existing clients handle 412 before enabling the guard. Keep the guard in place while rolling back a UI change. Disabling it reopens the lost-update risk. Database concurrency, client compatibility and p95 latency remain unmeasured.

See [the debugging walkthrough](../workspace/) for the screenshots and handoff. Those screens show the review process, not a running editor.
