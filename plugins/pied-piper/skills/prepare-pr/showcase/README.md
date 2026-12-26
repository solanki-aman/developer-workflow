# Build a feature showcase

After checking the feature, use the host's approved browser recorder or supplied captures. Reproduce one task with synthetic data, record the critical action and pause on the result. Verify the actual checkout revision and check for uncommitted changes. Inspect every frame for private data before use. Keep the storyboard and captures together outside the code checkout. Follow the [media checklist](../assets/showcase.md).

## Local authoring

Piper generates the editable slide, poster and annotated previews locally. Use Python 3.10+, python-pptx 1.0+, Pillow 10+, FFmpeg with libx264, ffprobe and the approved regular font installed on the authoring machine. Install the Python dependencies once in an approved virtual environment, using the same interpreter for Piper. Complete [organization or team branding](../../team-desk/team.md#slide-and-demo-branding) once.

From the prepare-pr directory use the same home and user as onboarding. Keep the work folder private.

```sh
python3 -m pip install 'python-pptx>=1.0' 'Pillow>=10'
piper=../team-desk/scripts/piper.py
python3 -I "$piper" showcase brand
python3 -I "$piper" showcase brief /private/story.json /private/work
```

Open executive-summary.pptx in your presentation viewer. Verify the headline, before and after copy, revision, screenshot and font rendering. The deck uses the configured family by name. Install it on the viewing device as well. Inspect every frame-N.png for caption fit, contrast, focus and sensitive content. A clip preview uses its first frame. Review the full recording separately.

After explicit review, assemble into a new output directory.

```sh
python3 -I "$piper" showcase build /private/story.json /private/features/JIRA-203 --work /private/work --reviewed
```

Piper checks the current tokens, copy and capture hashes against brief.json. If inputs change, regenerate the previews in a new folder and review them again. Regenerate any legacy work folders before building. The builder checks slide count, aspect ratio, editable headline and revision, frame dimensions and silent video format. The final folder contains only the deck and MP4.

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

Review demo.mp4 for readability, timing and accuracy. Check executive-summary.pptx for fit in the target viewer. The command uploads nothing. Share only the reviewed outputs via the agreed destination.
