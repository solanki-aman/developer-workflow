# Give developers a quiet place to explain a bug

Feature-ID: developer-workspace

A developer can open **Think aloud** from a task and walk through the code without getting suggestions. For a second opinion, they can open **Debate** or write a separate note for a teammate. This example uses fictional data.

**Please check** that typing never starts a model turn and a new handoff starts empty. The developer chooses what to share.

## Screenshots

| Select a task | Explain the problem |
| --- | --- |
| ![Team board showing ownership and requests for help](screenshots/board.png) | ![Quiet scratchpad with no prompts to answer](screenshots/quiet.png) |

**Handoff** — Aman writes one question for Maya. His debugging notes stay out of the export.

![One explicitly selected question for a teammate](screenshots/handoff.png)

## What leaves the scratchpad?

```mermaid
flowchart TD
    A["Explain the code"] --> B["Session memory"]
    B --> C{"Next action"}
    C -->|Clear| D["Discard notes"]
    C -->|Handoff| E["Start with a blank note"]
    E --> F["Write a question"]
    F --> G["Download Markdown"]
    C -->|Debate| H["Open a separate exercise"]
```

## Verification

- In the browser, type a unique phrase into Think aloud. Confirm the handoff is blank. Export a separate question and check that the phrase is absent. Reload and confirm the scratchpad is empty.
- In Claude Code, open `/duck`. Enter keeps text in the pane. Clear notes discards it. Open `/debate` to request a challenge. Review the draft before sending.
- Nine Claude Code tests passed with simulated terminal and desktop surfaces. No live team or hosted PR was used. There are no new HTTP requests in the local browser flow.

## Feature media

Publication pending. Link the 37-second demo and the one-slide brief from the separate showcase repository once a revision is available. The shared folder is `features/developer-workspace/`.

## Try it yourself

Open [the local board](../../ui/index.html) from a clone. Select **Protect edits on retry** and choose **Think aloud**. The scratchpad stays in the current page. Choose **Draft handoff** to start a separate note. Only the chosen question and task metadata appear in [the exported example](handoff.md).

![Developer follows a stale save through the retry](screenshots/step2.png)

| Challenge your own decision | Return to your pinned task |
| --- | --- |
| ![Debate asks the developer to defend a decision](screenshots/debate.png) | ![Personal desk with a review checklist and shortcuts](screenshots/desk.png) |

[Walkthrough captions](chapters.md) · [Run the two-tab counterexample](../conflict/)
