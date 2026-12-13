<img src="assets/pied-piper.png" width="105" alt="Pied Piper with a laptop">

# Pied Piper

A developer workflow plugin for planning a feature, challenging a design and reviewing connected pull requests. It uses the model in your coding agent. The local checks and board work offline.

**[Example PR with screenshots](examples/workspace/)** · **[API review with a failing scenario](examples/conflict/)** · **[Prompts to try](examples/prompts.md)** · **[PR template](plugins/pied-piper/skills/prepare-pr/assets/pull_request_template.md)**

## Start in your coding agent · v0.4.0

Ask **“Use Pied Piper to show Team Pulse for CAN-203. What needs my attention?”** In Claude Code with mods enabled, try **`/piper demo`** for a working example. The browser dashboard is optional.

| View | Claude Code pane | Ask in Claude Code, Codex or Cursor |
| --- | --- | --- |
| Team Pulse | `/piper CAN-203` | Who else is changing my files? What should I check first? |
| Review | `/piper CAN-203 review` | Compare the API and UI against origin/main. What might break? |
| Board | `/piper CAN-203 board` | Group recorded work by owner and show pending decisions. |
| Room | `/piper CAN-203 room ace:CHANNEL_ID` | Show recent human messages from this Ace channel. Draft a reply for me. |

Pulse combines tracked changes with locally recorded events. A named [Ace channel](plugins/pied-piper/skills/team-desk/reference.md) adds shared context. The board stays local. Claude's Room can follow a channel and preview a message before you send it. Codex and Cursor use chat for snapshots. Ace was tested with a simulator.

### Try the sample before installing

Run these commands with Python 3.10+. No account or API key is needed.

```sh
git clone https://github.com/solanki-aman/developer-workflow.git
cd developer-workflow
python3 -I plugins/pied-piper/skills/team-desk/scripts/desk.py --demo
```

```text
Sample · CAN-203 · Protect edits on retry
Overlap · Maya · api:save.py
Question · Aman · Should the editor retry a rejected save?
Fail · Aman · Two-tab regression
Aman · Compared two retry strategies against the same workload.
Ace · Example · sample channel
Recent speakers · Leo, Maya
api · 1 tracked path changed
Next · Coordinate with Maya on api:save.py
```

Add `--view review` to see how the retry changes latency and affects two callers. [Claude pane guide](plugins/pied-piper/claude/) · [Cross-repo setup](plugins/pied-piper/skills/team-desk/review.md)

## Install the shared plugin

From the clone, build and check the local marketplace. Preview the command for your client, then add `--apply` to that command to install. Keep the marketplace directory in place.

```sh
python3 pluginctl.py build
python3 pluginctl.py check
python3 pluginctl.py install --target claude
python3 pluginctl.py install --target codex
```

For example, run `python3 pluginctl.py install --target codex --apply` and start a fresh session. The installer verifies the build and refuses to overwrite a stale directory. After updates, use a fresh clone or pass the same new `--out` path to build, check and install.

| Client | Entry point | MVP coverage |
| --- | --- | --- |
| Claude Code | `/pied-piper:start-feature` and the other workflows below | Local install tested. Native panes included for clients with mods enabled. |
| Codex | Ask for Pied Piper by workflow name | Local CLI installation tested |
| Cursor | Point a team marketplace at this repository and select Pied Piper | [Catalog](.cursor-plugin/marketplace.json) included. Live installation unverified. |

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

- **Claude Code panes** — From the clone, run `claude --plugin-dir ./plugins/pied-piper` with mods enabled. Try `/lens build`, `/lens review`, `/duck` for silent debugging and `/debate` to challenge a decision. [Pane guide](plugins/pied-piper/claude/)
- **Development hooks** — [Map actual checkouts](checks/) in a trusted profile. Run `python3 checks/devflow.py --profile /path/to/feature.json review` for a JSON report. Replace `review` with `config claude`, `config cursor` or `config codex` to preview hook settings. Only mapped JSON identifiers are compared. No automatic service discovery or runtime guarantees.
- **Feature media** — Embed screenshots in the PR. Keep the silent annotated MP4 and editable executive slide in a separate showcase repo under the same feature ID. The MVP drafts the [storyboard and slide brief](plugins/pied-piper/skills/prepare-pr/assets/showcase.md). Recording, slide rendering and publication are separate steps.

<details>
<summary>Optional browser dashboard, screenshots and walkthroughs</summary>

```sh
python3 plugins/pied-piper/skills/team-desk/scripts/desk.py --dashboard --demo
```

**[Review Lab walkthrough and screenshots](examples/review-lab/)** · [Evidence format](plugins/pied-piper/skills/team-desk/review.md)

![Review Lab with two budget overruns, an unexpected response and affected consumers](examples/review-lab/Review.png)

[Walkthrough and runnable benchmark](examples/team-desk/) · [Connect local repos or Ace](plugins/pied-piper/skills/team-desk/reference.md)

![Pied Piper brief showing overlapping work, a failing test and pending decisions](examples/team-desk/brief.png)

| View | What you can do |
| --- | --- |
| Brief | See open requests, failed checks, activity captions, the next suggested action and reported model usage. |
| Arena | Fork a discussion, compare measurements and record the developer's choice. |
| Review | Inspect Git history, mapped consumers, possible reuse and budget changes as the diff settles. Rate a finding or privately try Roast my PR. |
| Playground | Replay a two-tab conflict or match an edited request against your local response fixtures. |
| Coach | Record misses, review recurring issues, propose a rule, choose Silicon Valley mode or save tomorrow’s next step. |
| Diff | Follow tracked changes across multiple checkouts. |
| Memory and Replay | Search decisions across features or retrace the evidence for one change. |
| Room | Write local notes or explicitly send a human message to a connected Ace channel. |

Press **⌘ K** or **Ctrl K** to search commands. The local journal preserves submitted records across restarts. The separate browser Kanban demo below keeps its own data. Team Desk can follow Ace messages, captions, claims and usage. The journal and board remain local. Live Ace compatibility is unverified.

For a real feature, connect trusted checkouts with repeated `--repo ALIAS PATH BASE` arguments. Add `--review-config` for your dependency map, history and measured results. The dashboard refreshes the scan while open. Use `--scan` for a one-time report. The demo intentionally contains three findings. Missing coverage remains visible.

### Take a two-minute tour

Clone the repository and run the demo with Python 3.10 or newer. No API key, packages or live repositories are needed.

```sh
git clone https://github.com/solanki-aman/developer-workflow.git
cd developer-workflow
python3 examples/demo.py
```

The API emits `canvas_updated`. The UI listens for `canvas_update`. The demo catches the mismatch, repairs a temporary copy and shows how a missing checkout is reported. Then it reproduces a silent retry that overwrites another person's edit despite four passing tests.

Open [ui/index.html](ui/index.html) from your local clone. Choose **Protect edits on retry → Think aloud** and explain the bug. Start a blank handoff for a teammate or open **Debate** to argue the other side. The board stores tasks and preferences in your browser. Opt in to visit counts to personalize your shortcut. Think aloud notes clear on reload. Handoffs are manual Markdown downloads. The board does not sync with Ace.

| Think aloud | Debate |
| --- | --- |
| ![Private scratchpad with a worked retry scenario](examples/workspace/screenshots/step2.png) | ![Decision exercise that starts by asking why](examples/workspace/screenshots/debate.png) |

</details>

## Verify locally

```sh
python3 -m unittest -v
python3 -m unittest discover -s checks -v
python3 -m unittest discover -s examples/conflict -v
claude plugin test ./plugins/pied-piper
```

The Python tests use the standard library. For the optional browser test, install Playwright and Chromium with `python3 -m pip install playwright` and `python3 -m playwright install chromium`, then run `python3 ui/smoke.py` and `python3 ui/desk_smoke.py`.
