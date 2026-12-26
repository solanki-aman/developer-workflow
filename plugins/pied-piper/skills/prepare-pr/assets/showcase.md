# Feature showcase

Use one stable folder per feature, `features/<feature-id>/`, in the separate showcase repository. Keep screenshots in the PR body. When the destination is unavailable, hand off a ZIP with that folder structure.

## Demo

Start with the user's problem. Show one continuous task using fictional data, highlight the critical action and pause on the result. Use a short caption for each step, visible focus and enough contrast to read at laptop size. Aim for 30–60 seconds at 1920×1080 and 30 fps. Remove audio tracks, unrelated tabs and notifications. Check the actual export. For feature showcases use the PPT Master frames and the showcase builder. The standalone video renderer is independent.

```sh
ffprobe -v error -show_entries stream=codec_type,width,height,avg_frame_rate -show_entries format=duration demo.mp4
```

## Executive slide

Use a single editable 16:9 slide. Give it an outcome headline and a plain-language example showing who had the problem, what they can do now and why that matters. Label prototypes and forecasts. Use PPT Master for the editable slide and annotated video frames with the same approved media tokens. Follow the [handoff](../showcase/README.md). Check the rendered slide for clipping and legibility.

## Example

A developer notices a retry might erase a teammate's edit. The recording follows the task into Think aloud, then shows a blank handoff and one question written for a teammate. The slide headline is “Think it through. Ask for help where it counts.” The example demonstrates a workflow. It makes no claim about measured time savings.
