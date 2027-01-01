# Pied Piper development hooks

Give a coding agent the feature goal on entry and a short, specific warning when an edit breaks a configured contract. Use the same check in CI and carry the results into the PR review. It does not install plugins or modify client settings.

## Run the example

Use Python 3.10+ on macOS or Linux. Run from the checks directory.

```sh
python3 -m unittest -v
python3 devflow.py start
python3 devflow.py verify
python3 devflow.py review > evidence.json
```

The example is intentionally broken. The API emits canvas_updated while the UI expects canvas_update. The last two commands each return 1. Edit ui/subscriptions.json to use canvas_updated, then repeat verify and review. Run the included tests on the original fixtures. A match confirms identifier equality only. Reload behavior, actual event delivery, draft retention and other acceptance tests remain unverified.

- 0 means all configured fields matched.
- 1 means the check found a mismatch.
- 2 means verification was incomplete. Inspect the individual results too. If inputs are malformed the command may report an error instead of producing a report.

## Configure a feature

Keep the script and profile in a trusted location outside the branches being reviewed. Copy feature.json to a file per active feature. Relative repo paths are resolved from that profile's directory. Map each repo to the actual worktree for the feature, including unchanged clients. Use separate worktrees if features overlap. Only configure paths you are authorized to read. The profile is trusted guidance to the model, so review it before use. Do not include customer data or credentials.

Each contract side is [repository alias, relative JSON filename, JSON pointer]. The example uses two fixture directories. The checker reads only configured files up to 1 MiB and supports short string identifiers. It does not discover consumers or parse source code. A new checker would be needed for OpenAPI compatibility, TypeScript types or other contracts. Contract values and feature text enter the host agent's context. The script does not call a model, query GitHub or send network requests.

## Generate hook settings

Set --profile before the subcommand to select a real feature. These commands print JSON. They never write client files.

```sh
python3 devflow.py --profile feature.json config claude
python3 devflow.py --profile feature.json config cursor
python3 devflow.py --profile feature.json config codex
```

| Client | Local configuration | Events |
| --- | --- | --- |
| Claude Code | Merge hooks into the project's .claude/settings.local.json | SessionStart, PostToolUse |
| Cursor | Merge the version and hooks into .cursor/hooks.json | sessionStart, postToolUse |
| Local Codex | Merge into trusted .codex/hooks.json and review hook trust | SessionStart, PostToolUse |
| ChatGPT without local hooks | Provide the report generated in CI as review context | No local installation |

Merge only once per feature and preserve other handlers. Generated commands contain absolute paths for the local interpreter, script and profile. Regenerate per developer after moving files. Keep local paths out of shared commits. To remove the hooks, remove just its handler entries. Local client policy and version may affect support. Start the agent inside a mapped worktree. Cursor session context is best effort.

Post-tool warnings go to the agent. If an edit tool supplies a path, the check filters feedback to mapped paths. A patch without a path triggers a check of the configured pairs. Manual editor saves, terminal edits and client-specific aliases may not raise an event. Run verify again in CI on the expected set of checkouts. Store the commit IDs and link the evidence report with that run. A missing checkout must never count as a pass.

Optional flag --retry after the client name adds a stop hook. It requests one follow-up on a known mismatch, using each host's continuation indicator to limit loops. Stop events are per turn. An existing mismatch could trigger on a discussion-only turn. Leave it disabled during initial rollout. No hook runs a repair script or changes files. The agent's own tools still have their existing permissions. Missing evidence should go to a person.

## Carry findings into review

Keep the report with the inspected commit IDs. Share only verified, sanitized results and unresolved scope. Keep the author's private notes out of the public PR. Use the same feature ID for the profile, related PRs and showcase folder. Run the runtime tests separately.

## References

- [Claude Code hooks](https://code.claude.com/docs/en/hooks)
- [Cursor hooks](https://cursor.com/docs/agent/hooks)
- [Codex hooks](https://developers.openai.com/codex/hooks)
- [AI Engineer · Talha Sheikh](https://www.youtube.com/watch?v=MpZzWMdmQCE&t=117s)
- [AI Engineer · Ryan Lopopolo](https://www.youtube.com/watch?v=am_oeAoUhew&t=1444s)
- [AI Engineer · Nick Nisi and Zack Proser](https://www.youtube.com/watch?v=q4WC4TowkBo&t=278s)
- [AI Engineer · Kieran Klaassen](https://www.youtube.com/watch?v=_ehJyfHg1Vk&t=395s)

## Optional private Git coaching

For an individual developer’s trusted local profile, add `"git_coaching": true` at the top level. On session start only, the hook runs the bundled [Git coach](../plugins/pied-piper/skills/team-desk/coaching.md) against the mapped checkouts. Only repeated topic names and a coaching instruction enter the coding agent’s context. The helper has a two-second hook budget. A timeout leaves the usual feature brief intact. No extra Git work runs on edits or stops. Leave this off for shared profiles and remove the setting to disable it.

## Optional inline coaching

For a trusted profile, set `"coaching": true`. This is separate from opt-in personal Git analysis. Use a full repository checkout for the hook script and its bundled selector. A coaching-only profile can omit contracts.

```json
{
  "id": "JIRA-203",
  "goal": "Keep both editors' work",
  "acceptance": ["An older client cannot overwrite an unseen change"],
  "repos": {"app": "./app"},
  "coaching": true
}
```

Preview with `python3 devflow.py --profile /trusted/feature.json config claude` or substitute `cursor` or `codex`. Review the commands and merge them with your approved host configuration. Nothing installs automatically. To disable coaching remove the field and retain a valid contract profile, or remove the coaching-only hooks.

Session start introduces the coaching policy. After recognized edit events, a mapped contract problem takes priority. Otherwise the hook uses scoped filenames to return one topic hint. It does not read the changed source to classify risk. Unknown tool formats may provide no filename. Hints can recur on subsequent edits. The skill checks the actual change and suppresses redundant questions in conversation. Hooks never authorize a command and post-edit hints cannot prevent a write. Without contracts, verify and review exit 2. The ordinary skill works without hooks.
