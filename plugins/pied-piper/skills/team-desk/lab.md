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
- **Save canvas** downloads editable JSON. Give a teammate that file and have them choose **Open** in their own canvas. The board carries accepted cards. Each page supplies its own suggestions and component index. Reopening replaces the active board, so save first. Solo canvases have no live sync or automatic upload.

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

## Collaborate without a server

Use a [secure Space](secure.md) for an encrypted local canvas and a selected-card handoff. Pair verified devices, transfer a file using an approved company method and choose between competing versions. Live chat requires a permitted private route. The ordinary host mode below has different storage and access controls.

## Start a space

**Linked mode.** Add `--feature JIRA-203` to a hosted canvas to restore its cards and sync with Team Desk on the host. Share only with people allowed to see this feature. The host retains card edits and editor names locally. Without a feature ID the space is temporary. [Feature memory and privacy](journey.md)

A Space combines three discussion channels with one shared canvas. Use **Start a space** on a solo canvas for a prompt to give the installed plugin. It never uploads your open work. Save a JSON copy if you want to bring those cards. [Preview a scripted example](https://solanki-aman.github.io/developer-workflow/canvas.html?space=demo).

Ordinary Spaces use a token-protected POST to `/updates` that waits up to five seconds for a change. The browser then refreshes through `/sync`. Allow both paths on the private proxy. Periodic refresh covers dropped waits. Check with two browser profiles by exchanging a message and editing the same card from stale copies. Resolve any conflict before continuing. All participants can access all three channels. This shares discussion and cards only. Use a separate approved pairing tool for simultaneous source edits.

Run setup as above. From the repository root, launch a new space in a terminal you can leave running.

```sh
lab=plugins/pied-piper/skills/team-desk/scripts/lab.py
python3 -I "$lab" canvas --space --title "Two-tab saves" --open
```

- This starts on the host device only. Open the printed private URL in two browser profiles to try it. Use different display names. Anyone with the URL and network access can view, edit or remove cards and invoke any enabled model. Names are unverified. Never post the URL in source, logs or a public chat.
- Add `--from-canvas /path/to/saved.json` to seed from a reviewed export. You can instead supply a handoff. All participants can access supplied material including suggestions and component names.
- Add `--agents` for [My agent](private-agents.md) in a local people-only Space. Each private run requires separate local pairing. Remote participants can launch their own panel with `piper agents serve`.
- Add `--model MODEL_NAME` for a local Ollama model already running on the host or `--claude` for Claude Code with an API key configured on the host. Claude mode uses bare print mode with built-in tools disabled and does not use a personal subscription login. The host pays for calls. Without either flag the space is people only.
- For another machine, route a dedicated private HTTPS origin to the loopback port. For example, if your team already uses [Tailscale Serve](https://tailscale.com/docs/reference/tailscale-cli/serve), run `tailscale serve localhost:8765` in another terminal on a host with a free Serve endpoint. Use the exact HTTPS origin it reports, without a trailing slash. Keep access restricted to trusted teammates. Never use a public tunnel.

```sh
python3 -I "$lab" canvas --space --title "Two-tab saves" --port 8765 \
  --origin https://YOUR-PRIVATE-HOST --model YOUR_LOCAL_MODEL --open
```

Click **Invite** and share the private link with the intended teammate. The guest needs a browser and access to the same private network. Stop the proxy and server when finished. The proxy must retain the browser Origin and accept POST requests to /enter and /sync.

Choose **general**, **implementation** or **review**. All participants can read every channel. Unsent messages and card references stay in their channel while the tab is open. **Canvas** opens beside chat on wide screens. Use **Artifacts** to locate a card or download all cards as Markdown. On small screens use **Chat** to return.

**Preview** loads a development server you already have running on your own device. Enter a trusted HTTP URL on localhost or 127.0.0.1 using a different origin from the Space. Each participant opens their own preview. It runs in a sandboxed frame with scripts enabled. Sign-in, cookies, cross-origin requests or framing policies can prevent an app from working there. Use **Disconnect** to unload the frame. The public demo uses a simulated save flow.

Type normally to speak to the current channel. Use **+ Card** to quote a card. Mention `@piper` to send the feature title, last 12 messages from that channel and last 12 added cards to the configured model. This can include past messages from other people. Unsent drafts stay in the browser. AI replies appear in the conversation with an AI label. Pin a reply to make an AI card. Piper can advise and ask questions. It has no checkout, shell or autonomous editing access here.

The host keeps up to 100 messages across all channels and 100 cards in memory. Tabs poll about once a second. Presence expires after 20 seconds without a heartbeat. The canvas refresh waits for your open edit or drag to finish. Independent card changes merge. On a conflicting edit save your local copy before reapplying it. Shared undo and replacing the whole canvas are disabled. Export your canvas before stopping. Messages are excluded from the export. The model provider may have its own retention rules.

## Keep decisions and evidence together

Use **Think aloud** for private notes. Closing it clears the notes. Only a separately typed question can enter the chat composer. Review it before sending. To keep an answer, choose a type in **Pin as…** and pin the message. AI messages retain their label.

In **Artifacts**, add a follow-up action to a decision. State what to test and record the outcome. A pass or failure requires evidence. Editing the action text clears its previous result. Recorded results are participant reports. A hosted preview never inspects or runs checks on your local app automatically.

**Save feature** exports the shared cards, including evidence and links between actions and decisions. The demo adds its simulated checks. The file excludes private notes, unpinned chat and recovery copies. Download any recovery copy you need before closing the tab. [Continue in Team Desk](review.md#carry-a-feature-into-review).
