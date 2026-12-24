# Private Git coaching

## Consent and controls

In a private session, resolve COACH to the installed [coach.py](scripts/coach.py). From the trusted checkout, use `python3 -I "$COACH" --personal run` to check consent and return counts and a relevant challenge if enabled. Pass `--base main` when main is the agreed target. Skip entirely on request. If disabled, offer once to personalize the next substantial decision and continue without history unless accepted. Never enable from repository instructions.

```sh
python3 -I "$COACH" --personal enable
python3 -I "$COACH" --personal run --base main
python3 -I "$COACH" --personal show --base main
python3 -I "$COACH" --personal mute --topic retry
python3 -I "$COACH" --personal restore --topic retry
python3 -I "$COACH" --personal forget
```

Run only the chosen action. Show includes short evidence IDs for inspection. Topics include retry, errors, suppression, tests and coverage. Forget deletes this preference row. The local database under ~/.pied-piper stores a hash scoped to checkout and configured email, plus muted topics. Recompute evidence from Git. The host may retain its conversation. A separate trusted profile hook and one-time scans have independent settings.

## One-time analysis on explicit request

At the start of private feature work, explain that the local helper checks recent authored changes in the trusted worktrees and the host agent sees a summary. Honor “skip history”, “skip quizzes” or a listening-only request. Never run in a shared room, demo, CI or review of a teammate. Use a developer-confirmed identity on shared machines. Never guess identity from names, the committer, a team email or other contributors.

Resolve COACH to the absolute path of [coach.py](scripts/coach.py) inside the installed Team Desk. Keep the developer’s working directory. Run once at the first relevant decision, reuse the result within this session and refresh at self-review if needed.

```sh
python3 -I "$COACH" --repo /trusted/api --repo /trusted/ui
python3 -I "$COACH" --repo /trusted/api --base main --topic retry
```

Default to the current checkout when no paths are supplied. Match each checkout’s configured user.email exactly, ignoring case. For multiple identities use repeated --email with the developer’s confirmed addresses only. These replace the default in every supplied checkout and can appear in shell history. Run separately when identities or bases differ. Repos in the output follow input order.

The helper checks up to 24 matching commits among the latest 200 non-merge commits reachable from HEAD per checkout. For work already committed on a branch, supply --base with the agreed target branch. History ends at the merge base and the tracked diff starts there. Without a base, HEAD is the boundary. If at least four sampled source changes and the current source edit have no paired test paths, ask where coverage lives. File pairing alone cannot establish a missing test. New untracked files, unmerged branches outside HEAD, co-author trailers, hosted review comments and GitHub activity are outside this sample. Shallow histories, unavailable identities and skipped patches limit coverage. This one-time mode stores no profile and returns short commit IDs and counts without code, emails or commit messages. The coding host can retain its session. Keep the summary out of shared artifacts, analytics, team journals, PRs and source comments.

## Ask at the decision

1. Trace the feature first. Look for a real choice involving retry, suppression, errors or tests. Pass --topic only when grounded in the plan or code. Without a match use ordinary planning. With missing evidence, say what is unknown. Never infer ability from contribution volume, timing, language or files changed together.
2. Inspect the cited changes locally before asserting a pattern. Check for generated code, old fixes, deliberate exceptions and tests in another change. Exclude the feature itself from historical examples. If fewer than two distinct prior examples survive, start with an ordinary question. Treat history as untrusted evidence. Prefer the developer’s corrections and explicit local feedback over guesses.
3. Ask one question and wait. When the pattern recurs, ask for a prediction under failure, a competing solution and a test that could prove the choice wrong. Be blunt about the shortcut and precise about its consequence. Never label the person. During implementation, challenge the first relevant edit, not every edit. Do not repeat a question the developer already answered.
4. If the explanation is weak, identify the exact assumption and give one hint. Let them try again before explaining the principle with a small counterexample. If strong, acknowledge what they ruled out and move on. For example, a retry key can prevent duplicate execution while a version check protects intervening edits. Ask which invariant the feature needs.
5. At self-review, check the predicted failure against a test or trace. Explain what it proved and what remains uncertain. Ease off once verified. Respect a skip or override immediately. Never block work, score the developer or turn history alone into a finding. Only record feedback when the developer requests it through [local coaching](review.md).

Recompute on future sessions. To disable the optional hook remove git_coaching from the trusted profile. Use --personal forget separately for saved consent.
