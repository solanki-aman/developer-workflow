# Can someone recover a rejected save without losing their draft?

Run from the repository root with Python 3.10+ and Node 20+. The script uses a disposable local room, fabricated events and a fictional observation. No service is contacted.

```sh
desk=plugins/pied-piper/skills/team-desk
room_home=$(mktemp -d)
research_room() {
  python3 -I "$desk/scripts/ux.py" "$1" JIRA-203 --home "$room_home" "${@:2}"
}
research_room create --user Research --text "Recover a stale draft without losing edits"
node examples/research/sample.mjs | research_room capture --user Engineering --schema "$desk/assets/ux-schema.json"
research_room option --user Design --text "Keep the draft and show an inline conflict alert"
research_room option --user Engineering --text "Compare the saved and local versions side by side"
research_room observe --user Research --text "Synthetic walkthrough. The response lacks saved content for comparison."
research_room choose --user Design --option 1 --text "Retain the draft. Verify a read endpoint before offering comparison."
research_room show
```

The shell function uses Bash. In a real room, stop before choosing. Have the researcher and developer verify the trace and test the options. The tool checks that an observation and a trace exist. The people reviewing them decide if the evidence is sufficient.

[Design process and capture boundaries](../../plugins/pied-piper/skills/team-desk/design.md)

## Test a first action

![Participant deciding how to recover a save conflict](study.png)

From the checkout, run setup once. Open the study with a consenting participant. They can stop and discard or download their responses locally. No participant name is requested. Keep individual results private.

```sh
lab=plugins/pied-piper/skills/team-desk/scripts/lab.py
study=examples/research/first-action.json
python3 -I "$lab" setup
python3 -I "$lab" study --study "$study" --out study.html --open
```

Collect the downloaded files with permission. Put only responses for this revision in a results directory.

```sh
python3 -I "$lab" results --study "$study" results/*.json
```

Add `--room JIRA-203 --home "$room_home"` to record only aggregate results in the room above. Duplicate sessions in the same batch and changed study revisions are rejected. Compare intended choices, uncertainty, median time and confidence. Ask what led to the choice before deciding which design to pursue.
