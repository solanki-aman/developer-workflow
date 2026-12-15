# Team Desk reference

Python 3.10+ runs the local desk with no third-party packages. Run these examples from this folder. Replace the example Jira ticket key `JIRA-203` with your own key or feature name. The default view prints Team Pulse and exits. Only `--dashboard` starts a server. Stop it with Ctrl+C. Use the same home and feature to resume.

```sh
python3 -I scripts/desk.py --demo
python3 -I scripts/desk.py --feature JIRA-203 --view board
python3 -I scripts/desk.py --feature JIRA-203 --view review --repo api ../api origin/main --repo ui ../ui origin/main
python3 scripts/desk.py --dashboard --demo
python3 scripts/desk.py --dashboard --feature JIRA-203 --title "Protect edits" --user Aman \
  --repo api ../api origin/main --repo ui ../ui origin/main
python3 scripts/desk.py --feature JIRA-203 --user Aman --brief
python3 scripts/desk.py --search "retry"
python3 scripts/desk.py --feature JIRA-203 --replay
```

Add `--json` to a view for structured output. With no explicit repositories, Pulse and Review use the current checkout and try the local remote default, main, master and finally HEAD. Pass explicit bases for a PR. The board reads recorded feature events on this machine. It does not infer who is online.

The local URL grants access to this desk. Keep it private. The service binds to 127.0.0.1 on an ephemeral port. Pass --no-browser for manual opening. The unencrypted journal lives under ~/.pied-piper in desk.sqlite or demo.sqlite. Pick a dedicated --home directory per trust boundary. Anyone with access to the same journal can read and write it. Display names are labels. SQLite serializes updates from local sessions. Stop the service before backing up the directory.

## Event API

The desk and the command line share a journal. In a second shell, pipe one JSON object to --record. Use the same feature, home and user. Start the interactive desk first or create a feature with the first command. A successful write returns the event ID. Repeat feature creation is rejected.

```sh
desk=./scripts/desk.py
echo '{"kind":"feature","text":"Protect edits"}' | python3 "$desk" --feature JIRA-203 --record
echo '{"kind":"check","text":"Two-tab test","status":"fail"}' | python3 "$desk" --feature JIRA-203 --record
echo '{"kind":"activity","text":"Compared retry behavior in the API and UI."}' | python3 "$desk" --feature JIRA-203 --record
```

| Kind | Required fields beyond kind |
| --- | --- |
| feature, activity, chat | text |
| question, review | text, owner (name or team) |
| answer | ref of question or review, text. First answer wins. |
| claim, release | text using the same repo:path or contract:name |
| check | text naming the check, status of pending, pass or fail. Latest per name wins. |
| decision | text, reason |
| fork | text, ref to a feature, question, review, decision or fork |
| note | text, ref to a fork |
| trial | ref to a fork, text, workload, p95 in ms, tests, complexity, reuse |
| choose | ref to a trial, reason |
| usage | tokens and cost in USD for this increment, used and window for current context |

For a trial, supply a JSON array named samples with 20–100000 elapsed milliseconds instead of p95 to compute nearest-rank p95. Log the same workload label only when conditions match. The desk records evidence from your benchmark harness. It never runs arbitrary code from a card. A fork starts a separate local discussion with a parent link and prior decision context. For isolated code, use an approved Git worktree. The desk never pushes or merges.

Brief and Diff poll the local server every two seconds. Git snapshots are cached for three seconds. Use only trusted checkouts. Changes include tracked staged, unstaged and committed work relative to each base's merge point. Untracked files are excluded. Diff previews are capped at 96 KB per repo. Refresh local refs before reviewing. File or contract name overlap is a coordination hint. It does not prove a merge conflict. Replay includes curated facts, decisions and test records. Only the Room or Arena shows the corresponding free-form notes.

## Optional shared channels

Pied Piper includes a client for a compatible team gateway. Local work and the demo need no credentials. For shared rooms, ask your team for a channel ID and the state directory of its running local gateway. The client expects a WebSocket at `ws://127.0.0.1:4140/ws`, a bearer token in `host.token` and the `channel` protocol with `watch`, `info` and `say` operations. The [loopback example](../../../../examples/team-desk/channel_smoke.py) exercises the protocol with fictional messages.

**Upgrading from 0.4** — Set `PIED_PIPER_GATEWAY_HOME` to the absolute path of the existing gateway state directory before starting your coding client. The old automatic path lookup and channel selector have been replaced. Use `channel:CHANNEL_ID` in Claude Code or `--channel CHANNEL_ID` in Python. Keep the token out of chat, source control and screenshots.

```sh
export PIED_PIPER_GATEWAY_HOME="/absolute/path/to/gateway-state"
python3 -m pip install 'websockets>=16,<17'
python3 -I scripts/desk.py --view room --channel CHANNEL_ID
```

Use the same Python environment for installation and execution. Set `--user` to the name used in your room. Room shows up to eight recent human messages, shortened for display. Pulse shows recent speakers, the latest caption and matching claims. A read waits for replay to complete, then disconnects. Offline means the channel could not be verified. The optional dashboard retries after five seconds.

To post one approved message, pipe its text to `python3 -I scripts/desk.py --say --channel CHANNEL_ID --confirm-channel CHANNEL_ID` after reviewing the destination and exact text. Use plain text without @mentions to avoid triggering agents. Other people and future agents can read the message. Check history before retrying an uncertain delivery.

Send `/claim api:save.py` and later `/release api:save.py` for overlap hints. The same syntax works for `contract:EventName`. Only the last 250 visible human messages are considered. The dashboard keeps messages and captions in memory until disconnect. Local notes, diffs, journal entries, usage and drafts stay local. Usage reported by a channel includes all chats, so use a dedicated channel per feature.
