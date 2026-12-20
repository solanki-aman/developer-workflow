# Render a feature demo

Start with approved, sanitized PNG, JPEG or WebP screenshots from the same feature revision. Remove private information before rendering. A focus outline only dims the surrounding area. It cannot redact it.

On macOS or Linux use Python 3.10+, Node with npm, Playwright with Chromium and FFmpeg with libx264. Run the following in this directory using your Python virtual environment.

```sh
python3 -m pip install playwright
python3 -m playwright install chromium
python3 -I render.py --setup
python3 -I render.py /path/to/story.json --out /path/to/demo.mp4
ffprobe -v error -show_entries stream=codec_type,width,height,avg_frame_rate -show_entries format=duration /path/to/demo.mp4
```

Setup downloads locked npm dependencies to a per-user cache. Rendering uses the bundled typefaces, Motion Canvas Core easing and interpolation, an offline Chromium page and FFmpeg. Set `CHROMIUM` to an installed Chromium executable if needed. The output must be a new file in an existing folder.

## Storyboard

Place the screenshots beside `story.json`. List 1–20 scenes in presentation order. Use one-line titles and captions. Each scene lasts 2–15 seconds, defaulting to five. Optional focus coordinates are fractions of the image in left, top, width, height order.

```json
[
  {"image":"before.png","title":"Two editors, one draft","caption":"Maya saves while Leo is still writing."},
  {"image":"after.png","title":"Both edits survive","caption":"Leo compares versions before saving.","focus":[0.48,0.22,0.45,0.60],"seconds":6}
]
```

Inspect the finished 1920×1080, 30 fps video for legibility, factual accuracy and private details. Keep screenshots in the PR and send the MP4 to the separate showcase only after approval. The renderer does not capture a screen, add audio or publish files.
