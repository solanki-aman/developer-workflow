# Brainstorm together

Ask your coding agent to “Open a canvas for the retry flow. Suggest copy, review comments and components we already have.” Any developer or researcher can start from a blank board. The browser is optional. Normal work stays in the IDE.

## Try it from a checkout

Use Python 3.10+ and npm. Setup downloads locked dependencies into a per-version user cache with install scripts disabled. Run once per lockfile. Choose new output filenames on subsequent runs.

```sh
lab=plugins/pied-piper/skills/team-desk/scripts/lab.py
python3 -I "$lab" setup
python3 -I "$lab" canvas --handoff examples/handoff/handoff.json \
  --suggestions examples/research/ideas.json --out brainstorm.html --open
```

- Omit the handoff to start empty. Use `--title "Retry flow"` or add an existing local research question and options with `--room KEY` and its optional `--home PATH`. Check imported context for sensitive details before sharing.
- Add `--components ../ui/src/components` for a filename index of JSX, TSX, Vue and Svelte components. Verify exports and props in code. Only names are indexed. Component suggestions must match that index or the handoff.
- Click a blank spot, press **N**, or pick a card from the deck. Drag a card from the deck to place it precisely. Click **+** on a card to link a new idea. Click the card itself to edit it and choose **Update**. Drag cards to group alternatives. Open **•••** to navigate the board list by keyboard.
- Each editor has three shortcuts. Try **Edge case** on a question, **Risk** on a comment, **Benefit** on an idea, **Task** on text, **Response** on an API card or **Tradeoff** on a decision. Component cards can insert a name from the supplied library. Shortcuts append to your draft. Change types using the arrow next to the card name.
- Press Ctrl or Cmd + Enter to place a new card or save an edit. For suggestions, open **✦ Ideas** or type a few words, use ↑ or ↓ to highlight, then Enter to add. Click a suggestion to add it directly. Esc dismisses the list. Press Esc again to close the editor and discard any unsaved draft. Suggestions never replace your draft automatically.
- **AI** marks prepared and live proposals, including suggested components. **Library** marks direct name matches. AI cards retain their label after editing, PNG export and reopening the saved JSON. Imported source material is labeled Context. Labels record in-app actions and cannot verify the origin of pasted text or manually modified files.
- **Save board** downloads editable JSON. Give a teammate that file and have them choose **Open** in their own canvas. The board carries accepted cards. Each page supplies its own suggestions and component index. Reopening replaces the active board, so save first. There is no live multiplayer sync or automatic upload.

## How suggestions work

Offline pages filter and rank prepared suggestions using the draft, card type, selected card and recent notes. Without a suggestions file, the page uses general starters. For a feature, have the coding agent prepare up to 100 entries like [these examples](../../../../examples/research/ideas.json). Each takes a kind (Idea, Question, Comment, Component or Text) and one line of up to 240 characters. Prepared suggestions are embedded in the page. Share only reviewed material.

For fresh completions, start a trusted locally installed Ollama model, then run the following with its local name in MODEL.

```sh
python3 -I "$lab" canvas --model "$MODEL" --out local.html --open
```

Use the private loopback link opened by the command. Enable **Live AI** to send the draft, card type, selected card, up to eight recent cards and up to 120 component names to the model after a pause. The bridge calls 127.0.0.1 on port 11434. Verify the model runs offline before using private material. Keep the link private. Stop the bridge with Ctrl+C. Opening the saved HTML directly still supports prepared ideas. No coding-agent credentials are used.

## First-action research

See the [participant example](../../../../examples/research/README.md). Use synthetic scenarios. Confirm the task and intended action with a human before testing. Each consenting participant sees shuffled alternatives, picks a first action or indicates uncertainty, then rates confidence. Practice can influence later answers. Treat the results as directional evidence. The test measures a choice among labeled buttons, not real application latency or interaction with a production screen.

Append `--audit` when building either page to run axe-core with Python Playwright and installed Chromium at two viewport widths. Check focus, contrast, announcement order and usability manually too.

## Open source

The [lockfile](lab/package-lock.json) pins the optional tools. Generated pages include license notices for [Konva](https://github.com/konvajs/konva) or [jsPsych and its plugins](https://github.com/jspsych/jsPsych) and bundled dependencies. [axe-core](https://github.com/dequelabs/axe-core) (MPL-2.0) runs only in the local audit browser.
