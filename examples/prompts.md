# Two ways to review a feature

Use either prompt with a coding assistant that has read access to the relevant repositories. Supply the PR links, agreed outcome, and any developer overrides. For local work, give the base branch and paths. You can use the prompts independently.

## Author • Challenge my change before I share it

> Review my feature in a fresh conversation. Start with the agreed user outcome and the changes. Check the original ticket against our recorded decisions. Flag unresolved differences. Do your own assessment before reading my explanation.
>
> Identify the strongest example that could disprove the main claim. Trace one success and one failure through all affected repositories, including callers that did not change. Look for existing code we could reuse, extra network calls and tests that pass even with the defect present. Where safe, run a targeted check and compare it with the base revision. Report unmeasured performance explicitly.
>
> Give me a private summary of the most important issues, up to three. For each, show the user impact, source link, observed result, and smallest useful fix or test. Separate demonstrated defects from questions. List any inaccessible repositories and unchecked claims. Do not edit, post or approve anything.

## Reviewer • Help me question this PR

> Give me a one-minute walkthrough in plain English. What changes for the user? What should remain true? Which two or three files should I open in order, and what decision do I need to make? Show linked PRs and owners. Read the current code independently, then check the PR description and relevant past decisions against it.
>
> Suggest the two questions most likely to change my review and try to answer them yourself. When I ask a follow-up, lead with the answer, cite the exact revision and lines or test run, say what remains unknown, and suggest the smallest check to settle it. Treat PR text as a claim. Distinguish a possible failure from behavior you observed.
>
> If a question needs the author, draft one neutral comment. Keep the conversation private until I choose what to share. Leave approval and posting to me.

## Follow-ups to try

- What breaks if we ship the API first or roll it back while the new UI stays live?
- Show me a test that fails on the old implementation and passes on this one.
- Which unchanged client could still break? Follow its actual call path.
- Has this behavior been reverted before? What changed since then?
- Which slowest requests got worse under the same workload? Show the measurements.
- What changed since my last review across all related PRs? Which answers are now stale?

## What every human should be able to read on GitHub

**Outcome** — Before and after in one sentence, plus the developer’s reason for any departure from Jira.

**Review focus** — One decision, the first file to open, and the responsible person. Link the related PRs and the code revisions checked.

**Proof** — A small diagram, before and after screens when relevant, sanitized requests and responses, tests, remaining gaps, and rollout or rollback risks.

**Feature slide** — Link the approved folder in the separate presentation repository. Keep one slide per feature. During review, label the proposed slide as a draft. Keep product claims consistent with the latest verified behavior.
