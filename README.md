<img src="assets/pied-piper.png" width="105" alt="Pied Piper with a laptop">

# Pied Piper

A developer workflow plugin for planning a feature, challenging a design and reviewing connected pull requests. It uses the model in your coding agent. The local checks and board work offline.

**[Example PR with screenshots](examples/workspace/)** · **[API review with a failing scenario](examples/conflict/)** · **[Prompts to try](examples/prompts.md)** · **[PR template](plugins/pied-piper/skills/prepare-pr/assets/pull_request_template.md)**

![Pied Piper local board with tasks, ownership and requests for help](examples/workspace/screenshots/board.png)

## Take a two-minute tour

Clone the repository and run the demo with Python 3.10 or newer. No API key, packages or live repositories are needed.

```sh
git clone https://github.com/solanki-aman/developer-workflow.git
cd developer-workflow
python3 examples/demo.py
```

The API emits `canvas_updated`. The UI listens for `canvas_update`. The demo catches the mismatch, repairs a temporary copy and shows how a missing checkout is reported. Then it reproduces a silent retry that overwrites another person's edit despite four passing tests.

Open [ui/index.html](ui/index.html) from your local clone. Choose **Protect edits on retry → Think aloud** and explain the bug. Start a blank handoff for a teammate or open **Debate** to argue the other side. The board stores tasks and preferences in your browser. Opt in to visit counts to personalize your shortcut. Think aloud notes clear on reload. Handoffs are manual Markdown downloads. There is no live team sync.

| Think aloud | Debate |
| --- | --- |
| ![Private scratchpad with a worked retry scenario](examples/workspace/screenshots/step2.png) | ![Decision exercise that starts by asking why](examples/workspace/screenshots/debate.png) |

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
| Claude Code | `/pied-piper:start-feature` and the other workflows below | Local install tested. Optional native panes are separate. |
| Codex | Ask for Pied Piper by workflow name | Local CLI installation tested |
| Cursor | Point a team marketplace at this repository and select Pied Piper | [Catalog](.cursor-plugin/marketplace.json) included. Live installation unverified. |

## Use it during a feature

| Workflow | Try saying |
| --- | --- |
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

- **Claude Code panes** — From the clone, run `claude --plugin-dir ./plugins/review-lens` with mods enabled. Try `/lens build`, `/lens review`, `/duck` for silent debugging and `/debate` to challenge a decision. [Pane guide](plugins/review-lens/)
- **Development hooks** — [Map actual checkouts](checks/) in a trusted profile. Run `python3 checks/devflow.py --profile /path/to/feature.json review` for a JSON report. Replace `review` with `config claude`, `config cursor` or `config codex` to preview hook settings. Only mapped JSON identifiers are compared. No automatic service discovery or runtime guarantees.
- **Feature media** — Embed screenshots in the PR. Keep the silent annotated MP4 and editable executive slide in a separate showcase repo under the same feature ID. The MVP drafts the [storyboard and slide brief](plugins/pied-piper/skills/prepare-pr/assets/showcase.md). Recording, slide rendering and publication are separate steps.

## Verify locally

```sh
python3 -m unittest -v
python3 -m unittest discover -s checks -v
python3 -m unittest discover -s examples/conflict -v
claude plugin test ./plugins/review-lens
```

The Python tests use the standard library. For the optional browser test, install Playwright and Chromium with `python3 -m pip install playwright` and `python3 -m playwright install chromium`, then run `python3 ui/smoke.py`.
