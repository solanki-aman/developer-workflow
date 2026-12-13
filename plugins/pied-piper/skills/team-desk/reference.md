# Team Desk reference

Python 3.10+ runs the local desk with no third-party packages. Run these examples from this folder. The default view prints Team Pulse and exits. Only `--dashboard` starts a server. Stop it with Ctrl+C. Use the same home and feature to resume.

```sh
python3 -I scripts/desk.py --demo
python3 -I scripts/desk.py --feature CAN-203 --view board
python3 -I scripts/desk.py --feature CAN-203 --view review --repo api ../api origin/main --repo ui ../ui origin/main
python3 scripts/desk.py --dashboard --demo
python3 scripts/desk.py --dashboard --feature CAN-203 --title "Protect edits" --user Aman \
  --repo api ../api origin/main --repo ui ../ui origin/main
python3 scripts/desk.py --feature CAN-203 --user Aman --brief
python3 scripts/desk.py --search "retry"
python3 scripts/desk.py --feature CAN-203 --replay
```

Add `--json` to a view for structured output. With no explicit repositories, Pulse and Review use the current checkout and try the local remote default, main, master and finally HEAD. Pass explicit bases for a PR. The board reads recorded feature events on this machine. It does not infer who is online.

The local URL grants access to this desk. Keep it private. The service binds to 127.0.0.1 on an ephemeral port. Pass --no-browser for manual opening. The unencrypted journal lives under ~/.pied-piper in desk.sqlite or demo.sqlite. Pick a dedicated --home directory per trust boundary. Anyone with access to the same journal can read and write it. Display names are labels. SQLite serializes updates from local sessions. Stop the service before backing up the directory.

## Event API

The desk and the command line share a journal. In a second shell, pipe one JSON object to --record. Use the same feature, home and user. Start the interactive desk first or create a feature with the first command. A successful write returns the event ID. Repeat feature creation is rejected.

```sh
desk=./scripts/desk.py
echo '{"kind":"feature","text":"Protect edits"}' | python3 "$desk" --feature CAN-203 --record
echo '{"kind":"check","text":"Two-tab test","status":"fail"}' | python3 "$desk" --feature CAN-203 --record
echo '{"kind":"activity","text":"Compared retry behavior in the API and UI."}' | python3 "$desk" --feature CAN-203 --record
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

For a trial, supply a JSON array named samples with 20–100000 elapsed milliseconds instead of p95 to compute nearest-rank p95. Log the same workload label only when conditions match. The desk records evidence from your benchmark harness. It never runs arbitrary code from a card. A fork starts a separate local discussion with a parent link and prior decision context. For isolated code, use an approved Git worktree or run `ace fork CHANNEL_ID` in your own Ace host. That creates a separate Ace channel. The desk never pushes or merges.

Brief and Diff poll the local server every two seconds. Git snapshots are cached for three seconds. Use only trusted checkouts. Changes include tracked staged, unstaged and committed work relative to each base's merge point. Untracked files are excluded. Diff previews are capped at 96 KB per repo. Refresh local refs before reviewing. File or contract name overlap is a coordination hint. It does not prove a merge conflict. Replay includes curated facts, decisions and test records. Only the Room or Arena shows the corresponding free-form notes.

## Optional Ace bridge

Use [GitHub Next Ace](https://github.com/githubnext/ace) with its helper already running. In a virtual environment install `python3 -m pip install 'websockets>=16,<17'`. Find the channel ID with `ace ls --team`. Launch the desk with --ace CHANNEL_ID and set --user to your Ace identity. Use the channel ID to avoid ambiguous names.

For a one-time read, use `python3 -I scripts/desk.py --view room --ace CHANNEL_ID`. Room shows up to eight recent human messages, shortened for display. Pulse shows recent speakers, the latest caption and matching claims. A read waits for the replay to complete, then disconnects. To post exactly one approved message, pipe its text to `python3 -I scripts/desk.py --say --ace CHANNEL_ID --confirm-channel CHANNEL_ID`. Only do this after reviewing both text and destination. Check channel history before retrying an uncertain delivery.

In the browser dashboard the bridge connects to the [local gateway](https://ace.githubnext.com/commands/) at 127.0.0.1:4140 using the host token under ACE_HOME (defaults to ~/.local/state/ace). It subscribes to the default chat with watch and reads info for usage. Ace stays optional. Offline status means there is no live coverage. Verify the helper, selected channel, gateway version and access if it persists. The desk attempts reconnection after five seconds.

In Room, Local note stays on this machine. Send to Ace writes the text you enter to the selected channel with say. This does not launch an agent. Other people and future agents in that channel can read it. Review before sending. Send /claim api:save.py and later /release api:save.py for team overlap hints. The same syntax works for contract:EventName. Only the last 250 visible human messages are used. The bridge keeps those messages and the latest caption in memory, discards them on disconnect and rebuilds from the stream. It never shares diffs, journal entries, usage or browser drafts automatically. Ace costs and local entries display separately. Ace channel totals include all chats, so use a dedicated channel per feature for useful estimates.
