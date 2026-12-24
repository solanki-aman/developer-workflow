# Build a feature showcase

After checking the feature, use the host's approved browser recorder or supplied captures. Reproduce one task with synthetic data, record the critical action and pause on the result. Verify the actual checkout revision and check for uncommitted changes. Inspect every frame for private data before use. Keep the storyboard and captures together outside the code checkout. Follow the [media checklist](../assets/showcase.md).

Use Node 20+, FFmpeg with libx264 and ffprobe. With approval, install the local dependencies once. From the plugin's prepare-pr skill directory run the builder with an existing parent and a new output folder.

```sh
tools="$HOME/.pied-piper/tools/showcase"
npm install --prefix "$tools" --ignore-scripts --no-audit --no-fund --save-exact pptxgenjs@4.0.1 @napi-rs/canvas@0.1.100
NODE_PATH="$tools/node_modules" node showcase/build.cjs /private/story.json /private/features/JIRA-203
```

Example story.json follows. Set approved to true only after review. Revision labels are supplied by the author. The builder checks agreement but cannot verify capture provenance.

```json
{
  "approved": false,
  "feature": "JIRA-203 / Draft recovery",
  "revision": "abc123",
  "outcome": "Editors can recover a draft after a conflicting save",
  "before": "A second save could erase a teammate’s work.",
  "benefit": "An editor can compare both drafts before choosing which title to keep.",
  "poster": 1,
  "scenes": [
    {"revision":"abc123","clip":"save.mp4","seconds":10,"title":"A teammate saves first","caption":"The second editor tries to save an older draft."},
    {"revision":"abc123","image":"compare.png","seconds":10,"title":"Compare both titles","caption":"The editor sees both versions.","focus":[0.1,0.2,0.7,0.5]},
    {"revision":"abc123","image":"result.png","seconds":10,"title":"Confirm the result","caption":"The selected title remains after a reload."}
  ]
}
```

Supply 2–12 scenes, each 2–15 whole seconds. Clips (MP4, MOV, WebM) play from the beginning and must cover the interval. Stills (PNG, JPEG, WebP) support crop and focus as fractional left, top, width and height. Focus is relative to the crop. Poster selects a zero-based scene, defaulting to the last. A clip uses its first frame on the slide.

Review demo.mp4 for readability, timing and accuracy. Check executive-summary.pptx for fit in the target viewer. The slide uses editable text and an embedded capture with a generic blue theme. Use an approved template separately if required. The command uploads nothing. Share only the reviewed outputs via the agreed destination.
