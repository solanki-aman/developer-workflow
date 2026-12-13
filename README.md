<img src="assets/pied-piper.png" width="100" align="right" alt="Pied Piper with a laptop">

# Pied Piper

Plan a feature, challenge a design and review changes across repositories **inside Claude Code, Codex or Cursor**. Pied Piper uses your coding agent’s model. No separate app or dashboard is required.

[Install](#install) · [Claude Code screenshots](plugins/pied-piper/claude/) · [Example PR](examples/workspace/) · [PR template](plugins/pied-piper/skills/prepare-pr/assets/pull_request_template.md) · [More prompts](examples/prompts.md)

## What needs my attention?

Two developers are editing the same save handler. A test fails when both tabs save at once. Team Pulse shows who to talk to and which decision is still open.

![Claude Code Team Pulse for CAN-203 showing Maya’s overlapping edit in api:save.py, a failed test and the suggested next step](assets/claude-code/team-pulse.png)

*Claude Code · `/piper demo` · Fictional data from the bundled example.*

| Your environment | First thing to try after installation |
| --- | --- |
| Claude Code with mods enabled | Type `/piper demo`. Switch between Team Pulse, Review, Board and Room in the terminal. |
| Codex, Cursor or Claude Code chat | Ask **“Use Pied Piper Team Desk to run the demo. Show the failing check, who else is editing the file and what I should do next.”** |

## Install

Use Python 3.10+ and the CLI for your chosen agent. From a fresh clone, build and verify the local marketplace.

```sh
git clone https://github.com/solanki-aman/developer-workflow.git
cd developer-workflow
python3 pluginctl.py build
python3 pluginctl.py check
```

Run the command for **one** client, then start a new session. Omit `--apply` to preview the installation.

| Client | Install | Verification |
| --- | --- | --- |
| Claude Code | `python3 pluginctl.py install --target claude --apply` | Local install and terminal panes tested |
| Codex | `python3 pluginctl.py install --target codex --apply` | Local CLI install tested |
| Cursor | Point your team marketplace at this repository and select Pied Piper from the [catalog](.cursor-plugin/marketplace.json). | Live installation unverified |

Keep the marketplace directory in place. For upgrades, use a fresh clone or the same new `--out` path for build, check and install. If you installed the old standalone Review Lens, disable it before loading Pied Piper.

<details>
<summary>Try the sample from a clone without installing a plugin</summary>

```sh
python3 -I plugins/pied-piper/skills/team-desk/scripts/desk.py --demo
python3 -I plugins/pied-piper/skills/team-desk/scripts/desk.py --demo --view review
```

Both commands print local sample data and exit. No API key or gateway connection is needed. To try the native panes from a clone, run `claude --plugin-dir ./plugins/pied-piper` with mods enabled.

</details>

## Trace a change across repositories

In the sample, retrying a rejected save can overwrite someone else’s edit. Run `/piper demo review` to see the failed check, a jump in p95 latency from 82 to 134 ms, and the callers that depend on the save handler.

![Claude Code Review showing a latency regression, an unexpected response and the paths from the API to the client, agent and UI](assets/claude-code/review-context.png)

For a real review, give your agent the checkouts and comparison bases in chat.

> Use Pied Piper to review CAN-203 across ../api, ../client and ../agent against origin/main in each repo. Trace a stale save from request to response. Which unchanged caller could break? Flag missing evidence and keep the review private.

The native Review pane reads the current checkout. For multiple repos, the agent can pass `--repo ALIAS PATH BASE` once per checkout. Supply a [review profile](plugins/pied-piper/skills/team-desk/review.md) for dependency mappings, measured budgets and response fixtures. Untracked files are excluded. [Try the failing scenario](examples/conflict/).

## Preserve the order people experience

[Engineering values](plugins/pied-piper/skills/team-desk/values.md) guide planning, implementation and review. For ordered blocks the API preserves arrival order. The UI reveals meaningful content in that order, keeps updates in place and announces changes in sequence. A slow chart followed by fast text is a regression test, even when the final layout looks right.

Run `python3 ui/order_smoke.py` for the browser example. Add `--ordered-blocks` to the review gate to require an arrival-to-reveal trace for a streaming feature.

## Decide what ships together

Ask **“Do these PRs need independent rollbacks? Find existing controls, check both paths and tell me when we can remove the old one.”**

The [rollout check](plugins/pied-piper/skills/team-desk/practice.md) compares a proposed decision with your inventory. Keep required coverage until the team approves a different policy. The optional gate also checks added declarations and flags agent handoffs in source. Long comment blocks prompt review.

- **Catch up** with Team Pulse after a personal checkpoint. See recorded updates, unresolved questions and the next step.
- **Find callers** by adding stable contract identifiers to the review profile. Search includes unchanged checkouts. Verify candidate matches before updating the dependency map.
- **Evaluate the reviewer** with labeled incident fixtures and clean controls. Run the fictional examples with the command below.

```sh
python3 -I plugins/pied-piper/skills/team-desk/scripts/replay.py plugins/pied-piper/skills/team-desk/assets/incidents.json
```

## Brainstorm on a canvas

> Open a canvas for the streaming results flow. Suggest review comments, user-facing text and components from our UI repo.

**Opening the canvas** · Pick a card from the deck, drag it where you want it, or click a blank spot and start writing. Press **N** for a new idea.

![The green Pied Piper with a laptop between two AI prompts, above a fan of seven card types](examples/research/canvas-start.png)

[Watch the opening animation](examples/research/canvas-motion.webp) · The canvas follows your reduced-motion setting.

**Exploring an idea** · Click the **+** on a card to branch from it. Click the card itself to edit it. Here a question about late charts leads to a component choice and a copy experiment.

![Two paths from a question, with AI labels on suggested copy, an idea and a component](examples/research/canvas-branches.png)

<details>
<summary>See a board opened from a developer handoff</summary>

![Imported questions and an API operation alongside a component and an edited AI comment](examples/research/canvas.png)

</details>

Suggestions appear beside the open card. Browse with ↑ and ↓, then press Enter to add one suggestion. AI labels stay on accepted cards through edits and exports. Direct component matches have a Library label. Share editable JSON with a teammate or export a PNG for review.

<details>
<summary>See suggestions beside an open card</summary>

![A lined card editor with AI and component suggestions](examples/research/canvas-editor.png)

</details>

Try the [canvas guide](plugins/pied-piper/skills/team-desk/lab.md) for offline suggestions and opt-in local generation. Run a [first-action study](examples/research/README.md#test-a-first-action) to compare alternatives with participants.

## Hand a feature to design

[Read a complete example](examples/handoff/) · [Developer export and designer intake](plugins/pied-piper/skills/team-desk/handoff.md)

| Who | Ask Pied Piper |
| --- | --- |
| Developer | “Prepare a design handoff for FIN-204. Trace the UI, API and agent. Include reusable components, response examples, event order and open decisions.” |
| Designer | “Read this handoff. What can I change, which states does the API support and what should I test with users?” |
| Researcher | “Attach this handoff to my existing study. Keep my research question.” |

The developer gets a readable `README.md` and portable `handoff.json`. The designer can read the Markdown without an installation or checkout. Room intake is optional. Nothing is shared automatically.

## Design from API evidence

Ask **“Open a UX research room for CAN-203. Compare inline recovery with a version comparison. Which actions can the API actually support?”**

The [runnable research example](examples/research/) captures only approved response shapes and state metadata. A rejected save reports a version number. Comparing drafts also needs a way to retrieve saved content. The [design guide](plugins/pied-piper/skills/team-desk/design.md) shows how to explore both options and record a human decision. Rooms are local. The application hook stays off until explicitly enabled.

## Work with a teammate

| Claude Code | In agent chat |
| --- | --- |
| `/piper CAN-203` | Show overlapping edits and open questions for CAN-203. |
| `/piper CAN-203 board` | Group recorded work by owner. Which decisions are waiting on me? |
| `/piper CAN-203 room channel:CHANNEL_ID` | Read recent human messages in this channel. Draft a reply for my review. |
| `/lens review` | Trace a request across the linked PRs and find an unchanged caller at risk. |
| `/debate` | Let me explain my approach first. Then ask me to defend the alternative. |

The board reads local records. [Connecting a shared channel](plugins/pied-piper/skills/team-desk/reference.md) adds shared conversation and claim information. In Claude Code, choose **Follow** for updates and **Preview** before sending. Codex and Cursor use chat snapshots. The channel bridge was tested against a local simulator.

**Upgrading from 0.4?** Set `PIED_PIPER_GATEWAY_HOME` and switch to `channel:ID` or `--channel ID` for shared rooms. Local workflows need no changes.

[See all eight Claude Code screenshots](plugins/pied-piper/claude/) · [Set up local events and claims](plugins/pied-piper/skills/team-desk/reference.md)

## Use it during a feature

| Workflow | Try saying |
| --- | --- |
| [team-desk](plugins/pied-piper/skills/team-desk/) | “Show what needs me across the API and UI, then replay why we rejected automatic retries.” |
| [start-feature](plugins/pied-piper/skills/start-feature/) | “Jira says retry automatically. Let me explain why I disagree. Challenge my assumption and find our existing conflict handler.” |
| [self-review](plugins/pied-piper/skills/self-review/) | “Review my API and UI changes together. Trace unchanged callers, extra network calls and the failure path. Keep findings private.” |
| [review-pr](plugins/pied-piper/skills/review-pr/) | “Which two files should I read first? What fails if we roll back only the API? Show evidence from each revision.” |
| [prepare-pr](plugins/pied-piper/skills/prepare-pr/) | “Draft a PR with the decision, sequence diagram, sanitized request and responses, screenshots and remaining risk.” |

```mermaid
flowchart TD
    T["Idea, diagram or ticket"] --> D{"Developer agrees?"}
    D -->|Amend| O["Record override and reason"]
    D -->|Yes| P["Plan and build"]
    O --> P
    P --> R["Check related repos"]
    R --> Q{"Enough evidence?"}
    Q -->|No| P
    Q -->|Yes| A["Draft PR and request human review"]
```

Bring the ticket text, PR links or local worktrees to the session. The developer decides what to change and what to publish. There is no automatic Jira write, PR posting or commit attribution.

## Add optional tools

- **Development hooks** — [Map actual checkouts](checks/) in a trusted profile. Run `python3 checks/devflow.py --profile /path/to/feature.json review` for a JSON report. Replace `review` with `config claude`, `config cursor` or `config codex` to preview hook settings. Only mapped JSON identifiers are compared. No automatic service discovery or runtime guarantees.
- **Feature media** — Embed screenshots in the PR. Keep the silent annotated MP4 and editable executive slide in a separate showcase repo under the same feature ID. The MVP drafts the [storyboard and slide brief](plugins/pied-piper/skills/prepare-pr/assets/showcase.md). Recording, slide rendering and publication are separate steps.

- **Browser examples** — The [Team Desk walkthrough](examples/team-desk/) and [Review Lab](examples/review-lab/) show the optional dashboard. Only `--dashboard` starts the local server. The [standalone board demo](ui/index.html) stores its own data in the browser.

## Verify locally

```sh
python3 -m unittest -v
python3 -m unittest discover -s checks -v
python3 -m unittest discover -s examples/conflict -v
claude plugin test ./plugins/pied-piper
```

The workflow tests use Python 3.10+ and Node 20+ for the event observer. For the optional browser test, install Playwright and Chromium with `python3 -m pip install playwright` and `python3 -m playwright install chromium`, then run `python3 ui/smoke.py` and `python3 ui/desk_smoke.py`.
