# A morning with Team Desk

Aman and Maya are both changing the save path. Aman wants to make a failed save easier to recover from. Maya is changing when the UI refreshes. The same file appears in two features. All names, tasks and measurements in the screenshots are illustrative.

![Morning brief with three requests, a file overlap, review evidence and model usage](brief.png)

From the repository root, open a fresh sample journal. Closing the browser leaves the server running. Stop it with Ctrl+C.

```sh
python3 plugins/pied-piper/skills/team-desk/scripts/desk.py --dashboard --demo
```

1. **Brief** recommends coordinating with Maya. Open Room to inspect the claim. Local notes stay on this machine. The demo has no live channel.
2. **Arena** shows two proposals. Add a discussion note under one, record a trial and choose a result. A choice requires a reason. The developer makes the call.
3. **Diff** shows a small fixture. In a real session it compares the tracked files in each checkout against its merge base.
4. **Memory** searches recorded facts across tickets. Try “polling” to see why a previous change reused an event.
5. **Replay** follows the current feature through questions, alternatives, tests and decisions. It excludes free-form room and branch notes.
6. Press **⌘ K** or **Ctrl K** and type “check”. Enter the same check name to replace its current status. The previous result stays in Replay.

![Two approaches compared by latency, tests, complexity and reuse](arena.png)

## Reproduce a comparison

```sh
python3 examples/team-desk/arena.py
```

This runs both strategies against the [save fixture](../conflict/) in alternating order. After warmup it measures 100 batches of 100 edits per approach, records both trials in a disposable journal and prints p95 for each. An automatic retry overwrites the other title. Timing varies by machine. The sample dashboard numbers are fictional and independent of this run.

## Try real work

```sh
desk=plugins/pied-piper/skills/team-desk/scripts/desk.py
python3 "$desk" --dashboard --feature JIRA-203 --title "Protect edits" --user Aman \
  --repo api ../api origin/main --repo ui ../ui origin/main
```

In another terminal, from the same clone, record a local activity or decision.

```sh
desk=plugins/pied-piper/skills/team-desk/scripts/desk.py
echo '{"kind":"activity","text":"Checked the UI retry handler."}' | python3 "$desk" --feature JIRA-203 --user Aman --record
echo '{"kind":"question","owner":"Aman","text":"Should the editor preserve a stale draft?"}' | python3 "$desk" --feature JIRA-203 --user Aman --record
python3 "$desk" --feature JIRA-203 --user Aman --brief
```

## Try the optional collaboration bridge

Follow the [channel setup and event reference](../../plugins/pied-piper/skills/team-desk/reference.md). On two trusted machines, select the same channel and distinct user names matching their channel identities. In Room, have one participant send `/claim api:save.py` to the room. On the other machine, make a matching local claim. Check that Brief shows an overlap and that `/release api:save.py` from the first participant clears it. Check that a local decision or branch note never appears in Gateway.

The bridge was tested against a local simulator. The simulator checks the gateway envelopes, replay, captions, usage and a human message. It cannot verify a live gateway deployment, team identity or host permissions.

```sh
python3 -m pip install 'websockets>=16,<17'
python3 examples/team-desk/channel_smoke.py
```
