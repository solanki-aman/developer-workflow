---
name: design-review
description: Inspect a UI change for task clarity, visual quality, accessibility and performance. Use for a design critique or a pre-merge interface review.
---

# Review an interface

Start with one real task, the intended user and what they must be able to decide. Inspect the existing design tokens and components. Compare before and after using the same content, zoom and theme. Keep screenshots local until reviewed for sensitive data.

## Collect evidence

Use an approved local build with synthetic data. Run this optional tool from this folder with Python 3.10+, Playwright and Chromium. Set CHROMIUM for a system binary and AXE for a trusted local axe.min.js. Use a new output directory outside the checkout.

```sh
python3 audit.py http://127.0.0.1:8000/ --out /tmp/piper-review
```

The tool opens a fresh context for each view, blocks off-origin HTTP requests, checks visible buttons for accessible names, records overflow, JavaScript errors, first keyboard focus and navigation timings, and captures the initial viewport. Off-origin dependencies can change the rendering. Report missing checks. Do not infer interaction latency or WCAG compliance from this probe.

Walk the task with mouse, keyboard and touch where available. Check loading, empty, error, long content, undo and returning to work. Verify that ordered events remain in order visually and when announced. Verify that authorship, pending AI suggestions and publication boundaries are clear. Time the critical interaction on the baseline and candidate using repeated identical runs. Confirm reduced motion keeps essential feedback. For a collaborative flow, test with two clients and distinguish private drafts from shared edits.

## Give a verdict

Use the weights in the generated report. Award points only with evidence and mark untested rows pending. Include a reproduction, affected users and smallest repair for each significant issue. Originality means a recognizable interaction that helps this specific task. Extra decoration earns no credit.

Aim for 95/100 across all ten completed rows. Block a recommendation to ship on lost work, unintended disclosure, an inaccessible required action or a broken primary task regardless of score. Name remaining risks, untested devices and evidence still needed from users. Recheck the fix with the same scenario.
