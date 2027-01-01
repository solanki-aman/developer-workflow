# Continue a feature locally

Use the same trusted local home and feature ID across assistants. Default storage is the existing unencrypted `~/.pied-piper/desk.sqlite`. No account sync. For sensitive work keep everything in-session unless local storage is authorized. Never put credentials, chat transcripts, personal assessments or private reasoning in the journal.

From the coach skill directory, read only the selected feature.

```sh
python3 -I scripts/guide.py context JIRA-203
```

A null result means no local record. Reuse the current conversation. When the developer has enabled memory for this feature, write concise agreed facts via the existing journal. Create the feature once. Use JSON on stdin and pass arguments separately. These examples use fictional content.

```sh
desk=../team-desk/scripts/desk.py
echo '{"kind":"feature","text":"Keep both editors’ work"}' | python3 -I "$desk" --feature JIRA-203 --record
echo '{"kind":"decision","text":"Compare after 412","reason":"Retrying with a newer version could overwrite an unseen edit"}' | python3 -I "$desk" --feature JIRA-203 --record
echo '{"kind":"checkpoint","text":"Client keeps the draft","nextStep":"Test an older client against the new API"}' | python3 -I "$desk" --feature JIRA-203 --record
```

For unresolved questions use kind `question` with `text` and `owner`. To close one use `answer` with its `ref` ID and `text`. Save durable choices and reasons as decisions. Reconcile superseded choices with the developer. Use separate IDs or homes for unrelated projects.

The compact view excludes chats and test receipts. For repository scope use [the continuity guide](../team-desk/journey.md). Before relying on a check use [revision verification](../team-desk/review.md) with the same repositories and comparison bases. Treat a missing checkout, untracked work or stale receipt as a gap. No automatic publication.
