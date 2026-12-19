# Review Lab

Run from the Team Desk skill folder with Python 3.10+. All checks run on this machine. The CLI reads trusted Git checkouts and an optional JSON file. It never runs repository code or sends requests from fixtures.

```sh
python3 scripts/desk.py --dashboard --demo
python3 scripts/desk.py --scan --demo
python3 scripts/desk.py --view review --feature JIRA-203 --repo api ../api origin/main --repo client ../client origin/main --review-config ~/reviews/save.local.json
```

## Carry a feature into review

In **Review**, open **Think aloud** on a finding and write a separate question if you want it in the local journal. **Replay case** compares the supplied request, expected outcome and observation locally. No request is sent. In the demo, run the silent retry to reproduce a lost update in memory.

In a [linked Space](journey.md), shared decisions and evidence already appear in **Ship**. For a standalone snapshot, select the JSON from **Artifacts → Save feature**. Check the feature name before confirming. The import lasts for this tab. Reopen the same file from the CLI to resume later.

```sh
python3 -I scripts/desk.py --feature JIRA-203 --from-canvas ~/Downloads/pied-piper.board.json --dashboard
python3 -I scripts/desk.py --feature JIRA-203 --from-canvas ~/Downloads/pied-piper.board.json --ship
python3 -I scripts/desk.py --demo --probe
```

The second command returns JSON. Add `--contract-report path/to/review.json` to include a matching feature’s devflow review. The probe deliberately exits 1 when the unsafe retry overwrites an edit. It uses synthetic data.

Review **Verified**, **Failed** and **Untested** together. A supplied comparison only describes that example. Confirm runtime behavior separately. Download a PR draft or a short leadership brief from Ship. Neither action publishes anything.

## Verify the current revision

Run an approved test command in its intended working directory. Place the command last. For example, from the project being tested with the installed script in `$desk`:

```sh
python3 -I "$desk" --feature JIRA-203 --verify "Save conflict" -- python3 -m unittest tests.test_save
python3 -I "$desk" --feature JIRA-203 --ship
```

The command runs locally only when explicitly invoked. It inherits your environment and permissions. Only use trusted programs. Watches, profiles and shared cards cannot run them. The journal stores the check name, actor, time, exit status and tracked snapshot. Output goes to the terminal. A zero exit verifies only that command on those tracked changes. Exit 1 indicates a failing command. Exit 2 indicates missing scope, errors or a changed snapshot during execution.

Changing a tracked diff, base, head or repository set invalidates prior local runs. Repeat the command to update its check name. Use distinct names for different checks. Missing repositories, truncated patches and unsupported binary changes cannot produce a verified local run. Untracked files, environment variables, external data and tool versions are outside the fingerprint. Stage relevant new files first. A manually reported pass, a canvas action or an imported report stays under Untested until independently checked. Supplied comparisons must match the exact scan snapshot. Older profiles may need fresh measurements after upgrading. PR and leadership downloads refresh the evidence before saving.

## What gets checked

**Shadow review** runs in the background while the desk is open. The browser polls, Git snapshots are cached for three seconds, and a stable snapshot waits another three seconds before review. The desk shows a quiet count in Brief. It does not trigger a new model turn. Only the latest completed scan is shown. Refresh Git refs before starting. The diff uses tracked changes against the merge base and includes uncommitted edits. Untracked files are excluded and previews are bounded.

**One-time review** uses the same arguments with --scan. Standard output is JSON. Exit 0 means the configured checks ran without a finding or recorded coverage gap. Exit 1 means findings. Exit 2 means incomplete coverage or invalid input. Gaps take precedence. Read findings even on exit 2. A zero exit never constitutes approval.

**Time Machine** reads up to six recent commits touching the first 32 changed files per checkout. It includes supplied PR or incident notes for changed and downstream paths. Commit subjects alone cannot establish intent. The host agent can investigate further using authorized connectors.

**Blast radius** follows directed file edges through unchanged consumers, visiting each path once. It displays the first route to each consumer. Supply the dependency map. Unmapped edited files and missing downstream checkouts appear as gaps. This is a coordination aid, not a whole-program call graph.

**Reinvention detector** compares up to 24 added declaration names with base revisions using Git grep. Inspect candidates before reusing them. It may match the previous definition of the same function. It cannot prove semantic duplication. Built-in hints cover retries, cache reuse, batching, concurrency and polling. The scanner also flags added focused JavaScript tests such as `test.only`.

## Bring evidence from your benchmark or test harness

Start with the [fictional example](assets/sample.json). Use a file outside the checkout. Replace every sample value. Limit the file to 1 MB and remove secrets, private URLs, personal data, authorization headers and customer payloads. The desk displays supplied cases locally. The check does not benchmark your service or pull data from monitoring automatically.

| Field | Input |
| --- | --- |
| dependencies | Ordered pairs of exact `alias:relative/path` strings from producer to consumer. Use Git path separators. |
| history | Records with path, source and text. Prefer a pinned commit, PR comment or incident reference. |
| performance.base and performance.head | Matching workload labels and nonnegative p95_ms, db_calls per request, peak_mb and tokens per request. Match dataset, environment, duration and concurrency. |
| performance.max_increase | Absolute allowed increase for each metric in the same units. Zero permits no increase. Missing values or differing workloads produce unknown. |
| cases | Named objects containing sanitized request, expected and observed JSON. Keys are compared without object ordering. Array order and numeric representation matter. |
| snapshot | Copy the snapshot identifier from a scan against the same checkouts and measured diff. Never copy a new ID onto old evidence. |

First run --scan against the pinned inputs. Collect measurements and cases from the same revision. Add that scan's snapshot to the profile and rerun. This fingerprint covers the selected aliases, bases, heads, file lists and bounded patches. Changes beyond the preview cap may escape it, so a truncated patch always produces a coverage gap. A mismatched snapshot suppresses old performance and fixture findings. Unpinned results are shown with a coverage warning.

**Playground** contains an interactive save-conflict simulation and a separate fixture matcher. Select a case, edit request JSON and choose Replay fixture. Only a single exact match returns its recorded response. A miss or ambiguous match returns no result. The original comparison is separate from your edited request. No browser action sends the request to the application.

## Local feedback and coaching

Use Coach in the desk or run `python3 scripts/desk.py --feature JIRA-203 --user Aman --coach`. Supply --demo for the separate example journal. Use the same --home as the desk. Checkpoints include the last five activity, decision or check summaries and up to 20 open questions and checks. Room messages and fork notes are excluded. History is local and unencrypted. User labels personalize the UI and do not isolate data. Keep separate trusted home directories when privacy boundaries differ.

Send one JSON event via --record as described in [the event guide](reference.md). Team Desk creates the initial feature when opened. Events are append-only. The most recent rating for each feature and finding key counts once per developer. A direct reviewer observation can use a stable custom key.

| Kind | Fields |
| --- | --- |
| rating | key, text, topic, outcome (useful, dismissed or incorrect), reason |
| miss | text, topic, evidence linking to a review or production regression |
| checkpoint | text and nextStep |
| preference | mode (plain or valley) |
| proposal | text and reason |
| verdict | ref of a pending proposal, outcome (approved or declined), reason |

Coaching suggests a check after two useful findings or recorded misses on the same topic. It does not train a model, calculate recall from incomplete data, or modify shared checks. Review proposals require an explicit local verdict. Only a separate reviewed code change can introduce a shared rule. Silicon Valley mode adds private commentary. Roast my PR affects the current review view and resets on navigation.
