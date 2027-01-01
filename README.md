<h1 align="center">Pied Piper</h1>
<p align="center"><strong>AI writes code. You own it.</strong></p>
<p align="center">
  <a href="https://solanki-aman.github.io/developer-workflow/">Explore the website</a> ·
  <a href="https://solanki-aman.github.io/developer-workflow/canvas.html">Try the canvas</a> ·
  <a href="#install">Install</a> ·
  <a href="examples/workspace/">Read a sample PR</a>
</p>

Pied Piper coaches developers inside **Claude Code, Codex and Cursor**. It helps you challenge a risky assumption, check the code that depends on it and explain the decision in your PR.

## Start in your coding assistant

> Piper, help me implement JIRA-203. Check how older clients retry before changing the API. Challenge me if the evidence leaves a real choice.

1. **Plan** around the intended outcome and an example that could fail.
2. **Build** with guidance relevant to the change. Routine edits stay quiet.
3. **Review** the diff and unchanged callers in one private pass. Choose fixes together.
4. **Ship** a draft that distinguishes current checks from assumptions and missing evidence.

Use the [coach skill](plugins/pied-piper/skills/coach/) in a normal conversation. With Claude mods enabled, bare `/piper` drafts a coaching request for you to review. Explicit commands such as `/piper demo` and `/piper JIRA-203 pulse` retain their workspace views. [Local memory](plugins/pied-piper/skills/coach/memory.md) and [edit hooks](checks/) are optional. The host determines which skills and hooks run. Coaching never grants permission to publish.

## Try a design before implementing it

Replay a synthetic finance response in three layouts. Step through a late update, switch to an access denial and save a direction. The [design workflow](plugins/pied-piper/skills/team-desk/prototype.md) supports approved enterprise and team design systems, local component discovery, visual comparisons and optional read-only Open Design imports.

```sh
python3 -I plugins/pied-piper/skills/team-desk/scripts/piper.py design prototype examples/handoff/handoff.json --out /tmp/finance-review.html
```

## Work with remote teammates through Conduit

Use the [existing Conduit MCP connection](plugins/pied-piper/skills/team-desk/conduit.md) in your coding assistant. Try “Piper, remember this Slack thread for APP-42 and read Jira APP-42.” Later ask “Catch me up on APP-42 and draft a reply.” Supply the Slack permalink on first use. Posting requires an explicit send request and an authorized thread reply tool.

Piper stores only local feature references for this integration. The host performs requests on demand with the permissions IT grants. Browser Spaces do not mirror Slack automatically. No new service is needed.

## Check in CI that a review happened

Sign a private review with your SSH key. CI then checks that the signature covers the exact patch. A clean rebase keeps it and any later edit expires it. [Signed verdicts](plugins/pied-piper/skills/team-desk/verdict.md) need no server or token. They show who signed what, not how careful the review was.

## Ask your coding agent privately

Run `python3 -I plugins/pied-piper/skills/team-desk/scripts/piper.py agents serve` from the checkout. Pair locally, select an approved agent and task, and review the answer before sharing. [My agent](plugins/pied-piper/skills/team-desk/private-agents.md) also works inside local people-only Spaces. Enterprise teams opt in per agent and task.

## Join your team

On [managed Macs](plugins/pied-piper/skills/team-desk/team.md#managed-macs), ask “Piper, set me up.” IT can distribute the team and enterprise settings in a macOS configuration profile. Run `piper onboard --open` with the documented CLI shortcut to review your assigned team without a configuration checkout.

> Piper, set me up with Decision Intelligence for this project.

Use the [local setup wizard](plugins/pied-piper/skills/team-desk/team.md#join-in-the-browser) to confirm your workspace, choose personal Git coaching and review your team settings. Start with the sample below from this checkout. It uses fictional data and saves nothing.

```sh
python3 -I plugins/pied-piper/skills/team-desk/scripts/piper.py onboard --demo --open
```

## Set up an organization or team

[Walk through onboarding](plugins/pied-piper/skills/team-desk/team.md#guided-onboarding) with the bundled Python CLI. Start with “Piper, preview team setup for this workspace.” Review a proposed repository map and recurring PR feedback, then bring committed guidance into each assistant with one local approval. Run `doctor` to compare snapshots and inspect dependencies.

## Three things to try on a feature

- **“Learn from my commits here.”** [Personal coaching](plugins/pied-piper/skills/team-desk/coaching.md) looks for recurring risks in your own changes. Enable it per checkout, mute a topic or forget the setting.
- **“Open a live Space for this decision.”** [Work together](plugins/pied-piper/skills/team-desk/lab.md#start-a-space) on chat and canvas cards. Remote teammates need an approved private HTTPS route to the host.
- **“Prepare this feature for review.”** [Set up slide and demo branding once](plugins/pied-piper/skills/team-desk/team.md#slide-and-demo-branding), then [build a feature showcase](plugins/pied-piper/skills/prepare-pr/showcase/) with a silent annotated walkthrough and one editable slide from approved captures. Keep both outside the code repository.

<details>
<summary>Optional workspace, collaboration and visual tools</summary>

[Set up your team](plugins/pied-piper/skills/team-desk/team.md) · [Create an AI teammate](#incubator) · [Try the interactive demo](https://solanki-aman.github.io/developer-workflow/canvas.html?space=demo)

[![Trace a one-line API change through a client retry and a regression test](assets/website.webp)](https://solanki-aman.github.io/developer-workflow/)

| 01 · Shape the idea | 02 · Build together | 03 · Review and ship |
| --- | --- | --- |
| [Debate a ticket and override assumptions](#use-it-during-a-feature) | [Spot overlapping edits on Team Pulse](#what-needs-my-attention) | [Trace unchanged callers across repos](#trace-a-change-across-repositories) |
| [Sketch options with AI-labeled cards](#brainstorm-on-a-canvas) | [Talk with teammates and @piper in a space](#start-a-space) | [Check response order, latency and database calls](#preserve-the-order-people-experience) |
| [Test a first click against API evidence](#design-from-api-evidence) | [Practice with questions based on your Git history](#learn-from-your-commits) | [Interrogate a PR or challenge your own diff](#use-it-during-a-feature) |
| [Give design a handoff with real constraints](#hand-a-feature-to-design) | [Find reusable code and challenge duplicate flags](#decide-what-ships-together) | [Draft the PR and build the demo and slide](#add-optional-tools) |

</details>

**[Run the five-step trace](https://solanki-aman.github.io/developer-workflow/).** Compare the original version with the latest version. A teammate edits a title while your draft is still open. Does your next save protect their work? [Try the interactive Space](https://solanki-aman.github.io/developer-workflow/canvas.html?space=demo) · [Follow a decision into a PR](#from-a-question-to-a-pr) or [explore the workflow and copy a prompt](https://solanki-aman.github.io/developer-workflow/#story).

<details>
<summary>See the workflow from ticket to pull request</summary>

![Workflow from ticket to review, including the paths for challenging the proposed solution and returning to implementation when evidence is missing](assets/workflow.svg)

</details>

Pied Piper uses your coding agent’s model. You choose the plan and decide what to publish. The browser canvas is optional.

## Install

[Choose your workspace on the website](https://solanki-aman.github.io/developer-workflow/#install) or run the commands for your CLI below. Review the [plugin source](plugins/pied-piper/) first. Local scripts require Python 3.10+.

**Claude Code**

```sh
claude plugin marketplace add https://github.com/solanki-aman/developer-workflow.git &&
claude plugin install pied-piper@pied-piper-tools
```

**Codex**

```sh
codex plugin marketplace add https://github.com/solanki-aman/developer-workflow.git &&
codex plugin add pied-piper@pied-piper-tools
```

Start a new session and ask **“Piper, review my current change in one batch. What could break in an unchanged caller?”**

**ChatGPT and Cursor** · Workspace admins can import the repository URL through [ChatGPT marketplace import](https://help.openai.com/en/articles/20001504-importing-and-syncing-plugin-marketplaces-from-github) or [Cursor team marketplaces](https://forum.cursor.com/t/cursor-2-6-team-marketplaces-for-plugins/153484). These paths depend on workspace settings and have not been tested in a managed workspace. Use a local agent for checkout-dependent checks and Claude Code for native terminal panes.

<details>
<summary>Build a local marketplace from a clone</summary>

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

</details>

<details>
<summary>Try the sample from a clone without installing a plugin</summary>

```sh
python3 -I plugins/pied-piper/skills/team-desk/scripts/desk.py --demo
python3 -I plugins/pied-piper/skills/team-desk/scripts/desk.py --demo --view review
```

Both commands print local sample data and exit. No API key or gateway connection is needed. To try the native panes from a clone, run `claude --plugin-dir ./plugins/pied-piper` with mods enabled.

</details>

## Incubator

Describe the colleague you want to work with. Give them a handle and a perspective. In **Team Desk → Incubator** choose **Create teammate**, or try Anton as a starting point.

> Create Mira. Ask what the user would see if this request fails. Challenge my assumptions and help me design the simplest recovery.

[![The Incubator with two sample personal AI teammates](assets/incubator.webp)](plugins/pied-piper/skills/team-desk/team.md)

Use a private brief in your coding tool or explicitly invite a profile to a model-backed Space. Export only the profile for team review. Private feature notes stay out of exports and shared Space requests. Secure Spaces exclude AI.

## Set up a team

Start with [the team guide](plugins/pied-piper/skills/team-desk/team.md) and a private configuration repository. Developers preview and approve the exact snapshot on each machine. Project guidance can override team defaults. Keep personal coaching, paths, notes and outcomes local.

**Home** shows your feature and its next action. **Spaces** opens a local conversation and canvas. **Review** combines findings, diffs and experiments. **Incubator** lets you pick an AI teammate. **Library** holds Memory and Replay. Use the feature bar to jump to **Ship** for PR evidence. Press **⌘/Ctrl K**, type to filter, then use the arrow keys and Enter. Open **Settings** for preferences, [Watches](plugins/pied-piper/skills/team-desk/dots.md) and [Outcomes](assets/outcomes.webp). Outcome totals are self-reported estimates. Local watches work while Team Desk or the watcher runs.

[Discover repositories and switch agents](plugins/pied-piper/skills/team-desk/journey.md#discover-checkouts-and-switch-agents) · [Verify the current revision](plugins/pied-piper/skills/team-desk/review.md#verify-the-current-revision)

## Resume a feature

**“Piper, what should I do next?”** Get one recommendation with the reason and the evidence that needs attention. Ask **“Piper, catch me up.”** See changes since your last visit, the choice your teammate pinned and the check that still needs evidence. In Claude Code with mods enabled, try `/piper demo resume`. In Codex or Cursor, ask Pied Piper to **resume my last feature**.

[![Interactive impact explorer for an API change with two downstream consumers](assets/impact.webp)](plugins/pied-piper/skills/team-desk/journey.md)

`JIRA-203` is a sample Jira ticket key. Use your own ticket key or a feature name like `draft-recovery`. Teammates should use the same ID. No Jira connection is required.

Run this from a checkout to explore the sample.

```sh
desk=plugins/pied-piper/skills/team-desk/scripts/desk.py
python3 -I "$desk" --demo --dashboard
```

- **Resume → Overview** shows recent activity, linked Space cards and coaching based on prior feedback and practice.
- **Impact** traces mapped consumers. **Challenge** prepares four review perspectives for your coding agent. A local watcher checks the diff when edits settle.
- **Timeline** replays decisions and rejected options. Link a production regression to a check, then attach proof of the fix.
- **Ship** assembles evidence from the same feature ID. In a hosted Space, add `--feature JIRA-203` to sync with the host’s Team Desk. Unpinned messages and private notes stay out.

[Set up a linked feature](plugins/pied-piper/skills/team-desk/journey.md) · [See Resume](assets/resume.webp) · [See Timeline](assets/timeline.webp) · [Download the latest verified package](https://github.com/solanki-aman/developer-workflow/releases/latest)

## What needs my attention?

Two developers are editing the same save handler. A test fails when both tabs save at once. Team Pulse shows who to talk to and which decision is still open.

![Team Desk for sample Jira ticket JIRA-203 showing Maya’s overlapping edit in api:save.py, a failed test and the suggested next step](assets/pulse.webp)

*Team Desk demo · [See the Claude Code terminal panes](plugins/pied-piper/claude/README.md#screenshot-gallery).*

| Your environment | First thing to try after installation |
| --- | --- |
| Claude Code with mods enabled | Type `/piper demo`. Switch between Team Pulse, Review, Board and Room in the terminal. |
| Codex, Cursor or Claude Code chat | Ask **“Use Pied Piper Team Desk to run the demo. Show the failing check, who else is editing the file and what I should do next.”** |

## Trace a change across repositories

Run `/piper demo review`. In the [sample data](plugins/pied-piper/skills/team-desk/assets/sample.json), the server accepts a stale draft with HTTP 200 when it should return 412. An unchanged client could overwrite a teammate’s title.

The same workload of 100 two-tab saves shows **63% higher p95 latency** (82 → 134 ms) and twice the database calls per request (1 → 2). The allowed increase was 5 ms. Investigate the extra call before blaming it for the slowdown. These are fictional measurements.

![Team Desk Review showing a latency regression, an unexpected response and the paths from the API to the client, agent and UI](assets/review.webp)

For a real review, give your agent the checkouts and comparison bases in chat.

> Use Pied Piper to review JIRA-203 across ../api, ../client and ../agent against origin/main in each repo. Trace a stale save from request to response. Which unchanged caller could break? Flag missing evidence and keep the review private.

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

**Opening the canvas** · Pick a card from the toolbar, drag it where you want it, or click a blank spot and start writing. Press **N** for a new idea. Hover over a suggestion or use the arrow keys to preview it when there’s room. Press Escape to dismiss it.

**Review the options** · Right-click a card to compare branches or present a path. Press **P** to present and **F** to fit. Hold Alt while dragging to skip alignment. Open **Card sequence** to inspect API lines in the order you wrote them. **Version history** keeps up to 35 previous edits in the standalone canvas session. Save a copy before closing.

**Work from a conversation** · In [the demo Space](https://solanki-aman.github.io/developer-workflow/canvas.html?space=demo), select part of a message to reply or draft a question, decision or action. Drag a short message into Canvas using its handle. Use the divider or its arrow keys to resize the workspace. Paired secure sessions use the explicit pin controls.

![The green Pied Piper with a laptop above two AI suggestions and a toolbar with seven card types](examples/research/canvas-start.png)

[Open the playground](https://solanki-aman.github.io/developer-workflow/canvas.html) · [Watch a card take shape](examples/research/canvas-motion.webp) · The canvas follows your reduced-motion setting.

**Exploring an idea** · Click the **+** on a card to branch from it. Click the card itself to edit it. Here a question about late charts leads to a component choice and a copy experiment.

![Two paths from a question, with AI labels on suggested copy, an idea and a component](examples/research/canvas-branches.png)

<details>
<summary>See a board opened from a developer handoff</summary>

![Imported questions and an API operation alongside a component and an edited AI comment](examples/research/canvas.png)

</details>

![Three open canvas cards showing a question, an API contract and a decision](examples/research/card-editors.webp)

**Try a card**  [Idea](https://solanki-aman.github.io/developer-workflow/canvas.html?card=Idea) · [Question](https://solanki-aman.github.io/developer-workflow/canvas.html?card=Question) · [Comment](https://solanki-aman.github.io/developer-workflow/canvas.html?card=Comment) · [Text](https://solanki-aman.github.io/developer-workflow/canvas.html?card=Text) · [Component](https://solanki-aman.github.io/developer-workflow/canvas.html?card=Component) · [API](https://solanki-aman.github.io/developer-workflow/canvas.html?card=API) · [Decision](https://solanki-aman.github.io/developer-workflow/canvas.html?card=Decision)

Each card opens with shortcuts for its type. Try **Edge case** on a question, **Request** and **Response** on an API card, or **Tradeoff** on a decision. Insert a component from your linked library, turn text into a checklist, or add an observation to a comment. These shortcuts append lines without replacing your draft.

Suggestions appear beside the open card. Browse with ↑ and ↓, then press Enter to add one suggestion. AI labels stay on accepted cards through edits and exports. Direct component matches have a Library label. Share editable JSON with a teammate or export a PNG for review.

<details>
<summary>See suggestions beside an open card</summary>

![A card editor with AI and component suggestions](examples/research/canvas-editor.png)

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

Ask **“Open a UX research room for JIRA-203. Compare inline recovery with a version comparison. Which actions can the API actually support?”**

The [runnable research example](examples/research/) captures only approved response shapes and state metadata. A rejected save reports a version number. Comparing drafts also needs a way to retrieve saved content. The [design guide](plugins/pied-piper/skills/team-desk/design.md) shows how to explore both options and record a human decision. Rooms are local. The application hook stays off until explicitly enabled.

## Work together without a server

[![Two test devices sharing a decision in an encrypted Space](assets/secure.webp)](plugins/pied-piper/skills/team-desk/secure.md)

**Different time zones?** Pair devices in **Devices**, compare the verification code over a trusted call and send a teammate only the cards you choose in an encrypted file. Each person can edit offline. When two edits disagree, you get both versions.

**Ready for review?** Use Devices → Hand off to Team Desk to approve a separate, unencrypted local copy of selected card text. Actions need fresh verification.

**Working at the same time?** With an approved private route, both people can start live chat and share the whole canvas. Existing chat stays local. The screenshot shows two local test processes.

[Set up a secure Space](plugins/pied-piper/skills/team-desk/secure.md) · Experimental and offline by default. Uses separate encrypted storage. Hosted AI and automatic Team Desk sync are disabled.

## Start a space

[![Channels, team chat with Piper and an interactive two-tab save preview](assets/space.webp)](https://solanki-aman.github.io/developer-workflow/canvas.html?space=demo)

> “Start a Pied Piper space for the retry feature. I want to work with Leo and ask Piper to challenge our design.”

Switch between **#general**, **#implementation** and **#review** without losing your draft. Everyone in the Space can read all three channels. Mention **@piper** for a labeled AI reply when the host has enabled a model.

- **Canvas** opens beside the conversation. Pin a reply, quote a card or edit different cards together.
- **Preview** runs the two-tab save example in the demo. In a hosted Space, open a local app on your own machine.
- **Artifacts** groups checks by outcome. Attach a follow-up action to a decision, add a result with evidence or download the notes.

Close the right pane to focus on chat. Small screens switch between views. Choose System, Light or Dark in the theme controls. Dark uses a navy background.

[See the split canvas](assets/space-canvas.webp) · [Try the scripted preview](https://solanki-aman.github.io/developer-workflow/canvas.html?space=demo) · [Host a live space](plugins/pied-piper/skills/team-desk/lab.md#start-a-space)

The host runs the space. Teammates on other devices need a private HTTPS route and the invitation link. Choose Ollama or Claude Code with API credentials for live AI. Each mention shares the feature title, up to 12 recent messages in that channel and up to 12 shared cards with the model. Linked Spaces retain cards and revisions on the host. Export an unlinked canvas before closing it. Conversation history is temporary.

## From a question to a PR

[Try this in the demo Space](https://solanki-aman.github.io/developer-workflow/canvas.html?space=demo). The teammates and saves are simulated.

1. **Think aloud.** Work through the risk privately. Type a separate question to draft in chat, then decide whether to send it.
2. **Pin the answer.** Hover over a message or focus its actions with Tab. On touch screens, use the controls under it. Choose Decision, Question or Action. In Artifacts, add a follow-up action to the decision. Include evidence when recording a pass or failure.
3. **Try to break it.** Save in both tabs, compare the titles and keep a copy. Choose **Test a silent retry** to see which edit would disappear.
4. **Review & ship.** Open Artifacts for a PR draft or leadership brief. **Save feature** downloads the canvas and checks. In [Team Desk](plugins/pied-piper/skills/team-desk/review.md#carry-a-feature-into-review), open **Ship**, select that file and confirm the feature to combine it with local review evidence. Review the drafts before sharing.

[![Team Desk showing the release decision, evidence, next check and open questions for a sample feature](assets/ship.webp)](plugins/pied-piper/skills/team-desk/review.md#carry-a-feature-into-review)

## Work with a teammate

| Claude Code | In agent chat |
| --- | --- |
| `/piper JIRA-203` | Show overlapping edits and open questions for JIRA-203. |
| `/piper JIRA-203 board` | Group recorded work by owner. Which decisions are waiting on me? |
| `/piper JIRA-203 room channel:CHANNEL_ID` | Read recent human messages in this channel. Draft a reply for my review. |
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

Bring the ticket text, PR links or local worktrees to the session. The developer decides what to change and what to publish. There is no automatic Jira write, PR posting or commit attribution.

## Learn from your commits

> “Start this feature with Pied Piper. Look at how I usually handle failures and make me defend my approach.”

In a private feature session, Pied Piper samples your own recent commits from the trusted checkouts. It uses repeated patterns to choose a harder question when a similar decision comes up. You answer first. Ask for a hint, correct the interpretation or skip it.

**Example**  Two previous changes added retries. Today you propose retrying a save.

> The server saved your change, but the response timed out. A teammate then updated the record. Walk me through your retry. Which test would fail if it overwrote their work?

The [coaching guide](plugins/pied-piper/skills/team-desk/coaching.md) explains sampling, local identity, privacy and opt-out. The [optional session hook](checks/) can bring relevant topics into your coding agent.

## Review interaction design

> Follow the new chart from its API event to its first visible frame. What happens when the next text block finishes first or the user prefers reduced motion?

[Review an interface](plugins/pied-piper/skills/design-review/) with a task walkthrough and a ten-part rubric. The optional local check captures mobile and desktop views in both themes and records accessibility findings when axe is available. Review the captures before sharing.

[Design motion](plugins/pied-piper/skills/design-motion/) checks the existing components, visible order, keyboard interaction, accessible announcements and latency. For a recorded feature in Team Desk, open **Home → Resume → Impact** to inspect a caller or **Timeline** to play through decisions and checks. Replay never changes the checkout.

## Add optional tools

- **Development hooks** — [Map actual checkouts](checks/) in a trusted profile. Run `python3 checks/devflow.py --profile /path/to/feature.json review` for a JSON report. Replace `review` with `config claude`, `config cursor` or `config codex` to preview hook settings. Only mapped JSON identifiers are compared. No automatic service discovery or runtime guarantees.
- **Feature media** — Embed approved screenshots in the PR. Use the [showcase builder](plugins/pied-piper/skills/prepare-pr/showcase/) to export both files together. Piper generates the executive slide and demo frames. FFmpeg assembles the silent recording.

- **Browser examples** — The [Team Desk walkthrough](examples/team-desk/) and [Review Lab](examples/review-lab/) show the optional dashboard. Only `--dashboard` starts the local server. The [standalone board demo](ui/index.html) stores its own data in the browser.

## Release a version

On a change to `plugin-spec.json` on main, the [release workflow](.github/workflows/release.yml) checks the manifests, runs the Python suites and verifies the marketplace package. A new version publishes a GitHub tag, release notes, the marketplace ZIP and SHA-256 checksum. Include `changes/vX.Y.Z.md` for a user-facing summary alongside generated notes. Existing tags are left untouched.

## Verify locally

```sh
python3 -m unittest -v
python3 -m unittest discover -s checks -v
python3 -m unittest discover -s examples/conflict -v
claude plugin test ./plugins/pied-piper
```

The workflow tests use Python 3.10+ and Node 20+ for the event observer. For the optional browser test, install Playwright and Chromium with `python3 -m pip install playwright` and `python3 -m playwright install chromium`, then run `python3 ui/smoke.py` and `python3 ui/desk_smoke.py`.

[Website source, design references and preview instructions](site/) · [Shared fonts and card artwork](plugins/pied-piper/skills/team-desk/lab/press/)
