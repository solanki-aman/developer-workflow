# One private review

Start with the requirement, approved overrides, exact revisions, diff and tests. Form a first assessment before reading the implementation narrative. Use a fresh review context when available and permitted. Otherwise disclose a same-session review. Do not claim independent execution unless it happened.

Collect issues without making edits. Reproduce the largest risk, trace an unchanged consumer and identify the smallest falsifying test. Run the bundled formatter with the entire private array on stdin, including an empty array when nothing was found.

```sh
python3 -I scripts/guide.py batch <<'JSON'
[{"kind":"concerns","impact":"high","claim":"A client might replay an unseen version","evidence":"client/editor.ts retry branch, runtime untested","command":"","output":"","expected":"","check":"Reject v7 against v8 and assert no second write","question":"What prevents a retry from replacing the other editor’s title?"}]
JSON
```

Use confirmed, concerns or untested for kind and high, medium or low for impact. Confirmed requires a run against the real code. Supply evidence with location and revision, the exact command, the output it printed and the output the requirement expects. Rerun the command before submitting and drop the finding if it does not repeat. The formatter moves a confirmed finding without that proof to concerns and says what is missing. It never runs commands and cannot validate a claim. Sanitize output before including it. Merge related symptoms before submission.

Present one response with up to three primary findings, followed by remaining risks and checks. Show one optional understanding question only when it matters and remains unanswered. Allow the author to accept, reject, change or defer individual items together. Keep review read-only. Apply only fixes within the developer's authorization in a separate implementation step, rerun affected checks and revisit the batch against the new revision. Keep unresolved findings visible. No automatic posting or approval.

When the team requires a signed review, follow [signed verdicts](../team-desk/verdict.md). Prepare the preview and let the developer sign.
