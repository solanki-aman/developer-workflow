# One feature across sessions

Use your Jira ticket key or a feature name as the feature ID. The examples use the fictional Jira key `JIRA-203`. Use the same local home and user across agents. The default is the current OS user and `~/.pied-piper`. A feature ID names a shared canvas within that home. Use separate trusted homes for separate teams. The home is a local trust boundary. Display names are not authentication.

In Team Desk, the feature bar keeps the current feature visible as you move from discussion to verification and shipping. Use **Home → Resume** for the next check and **Library → Replay** for the history. The standalone canvas revision slider is separate from the feature record and resets when you close or replace the canvas.

## Discover checkouts and switch agents

Run inside a trusted project. Resume, Scan, Ship, verification and watches automatically use the current Git checkout if the feature has no saved or explicit scope. The local base is selected from origin's default branch, main, master or HEAD. No fetch occurs. Supply explicit bases when reviewing a branch against a particular revision.

For multiple repositories, preview the chosen workspace and its immediate Git children with `python3 -I scripts/desk.py --discover /path/to/workspace`. Check aliases, base refs and project markers. Discovery skips hidden children and symlinks. There is no recursive disk search or inferred dependency map. To save the reviewed set, add `--feature JIRA-203 --remember` or choose individual repositories using `--repo`. Keep the workspace trusted and unchanged between preview and save.

Use `--next --json` for the latest feature or `--feature JIRA-203 --next --json` for a specific one. The summary includes decisions, open questions, changes since the last Resume, urgent checks, ready [watches](dots.md) and one recommended action with its reason. This read does not advance the visit baseline. A recorded checkpoint, decision, saved scope or Resume selects the recent feature. The authoritative state is in the same local home, scoped to the user and feature. Switching between local Claude Code, Codex and Cursor requires those sessions to have access to that home. A different machine, sandbox or cloud session cannot see it automatically.

## Resume and review

Run from the installed Team Desk folder, or resolve the scripts to absolute paths from the developer’s checkout. Replace the example checkout paths and bases with approved ones.

```sh
python3 -I scripts/desk.py --feature JIRA-203 --title "Protect drafts" --resume --remember \
  --repo api ../api origin/main --repo client ../client origin/main \
  --review-config ~/reviews/save.local.json
python3 -I scripts/desk.py --resume
python3 -I scripts/desk.py --feature JIRA-203 --dashboard
python3 -I scripts/desk.py --feature JIRA-203 --watch
```

- **Resume** uses the latest personal baseline or checkpoint, recorded activity, linked cards, current check results and open questions. The first visit establishes a baseline. Later visits compare checkout fingerprints. A changed checkout can mean a new commit, a working tree change or a different comparison scope. Check the diff before inferring a cause. Opening the dashboard or running Resume updates the personal baseline. A bare Resume uses the last feature opened this way.
- **Remember** retains trusted checkout paths, comparison bases and an optional [review profile](review.md) path. Omit the profile when unavailable. Explicit checkouts override remembered ones. Use `--feature JIRA-203 --forget-scope` to clear remembered paths. The journal, card revisions and fingerprints remain. No patches or model replies are saved by these commands.
- **Watch** runs until interrupted. It checks tracked changes locally, waits for the diff to settle and prints changed reports as JSON lines. It never invokes a model, edits code or posts a message. The dashboard already runs a background review. Neither updates Git refs. Fetch separately as appropriate.
- **Impact** starts at changed files. Follow the explicit dependency map to unchanged consumers. Paths are hypotheses until checked against the implementation. Treat every missing checkout, missing measurement or stale profile as an open question.

## Share selected work

Run `python3 -I scripts/lab.py setup` once for the optional canvas. Then start a [Space](lab.md#start-a-space) with the same ID.

```sh
python3 -I scripts/lab.py canvas --space --feature JIRA-203 --title "Protect drafts" --open
```

The host saves shared canvas cards, editor display names and revision history to the local journal database. Other participants use the invitation link. Space and Team Desk poll for changes while open. Reopening the ID restores the canvas. Unpinned chat, unsent messages and Think Aloud drafts stay out of feature memory. A linked Space can share the existing cards with every invitee. Check the ID and audience before inviting anyone. Omit `--feature` for an ephemeral Space. An offline HTML file and the public demo have no connection to your local database.

**Pin to Space** in Resume shares a new card. From an agent, after the developer approves the exact text and audience, pipe a JSON object like `{"kind":"Question","text":"Which test protects the newer draft?"}` to `python3 -I scripts/desk.py --feature JIRA-203 --pin`. Agent pins default to AI suggestions. Shared cards enter the next local read, including Pulse, Review and Ship. Journal entries stay local unless explicitly shared. Never pin raw logs, credentials or private thoughts. Removing a card clears it from the current canvas. It remains in local history.

## Challenge and practice

Run `python3 -I scripts/desk.py --feature JIRA-203 --challenge`. Use the host coding agent to evaluate the four perspectives. Read the actual code and tests, identify conflicting evidence and ask for a defense of the highest-impact tradeoff. The browser can prepare the same prompt. A prompt is not a model finding.

Only on explicit request, add `--model MODEL_NAME` for an installed Ollama model or `--model claude-cli` for Claude Code. The selected model receives four separate requests with the feature ID, selected decisions, evidence, paths and findings. Claude Code may send this material to its provider. No model runs by default. Treat generated claims as hypotheses. Missing replies are labeled. The same model takes four roles.

Practice uses prior feedback and recent self-assessments per user and topic. A missed explanation prompts guided practice. Two successes in the last three raise the difficulty. The developer judges their answer. Keep coaching private.

## Revisit a release

Select **Resume → Timeline** or run `python3 -I scripts/desk.py --feature JIRA-203 --timeline`. Play at half, normal or double speed, pause, step through events or drag the slider. A change to recorded history pauses playback. Rewind the visible decisions, rejected options, actions and checks without changing the checkout. Record a rejected option with its reason from Challenge. Link a production incident to a decision or check, supply a sanitized reference, then record a regression fix with evidence. Open incidents appear under Failed in Ship. Resolution is a participant report and never overrides a failing measured check.

Use `--record` with a JSON object on stdin for the same local actions. Use the exact same-feature event IDs returned by Timeline.

| Kind | Required fields |
| --- | --- |
| rejected | text, reason |
| incident | text, evidence, ref to a decision or check |
| lesson | text, evidence, ref to an open incident |
| practice | topic, status of pass or fail |

There is no production monitoring connection. Bring a reviewed incident reference. Published release notes exclude feature history, personal coaching and incident details.
