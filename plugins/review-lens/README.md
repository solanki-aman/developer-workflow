# Review Lens

Open the extracted folder in your terminal. From the parent of the review-lens directory, run the following commands in a recent Claude Code installation with mods enabled.

```sh
claude plugin validate ./review-lens
claude plugin test ./review-lens
claude --plugin-dir ./review-lens
```

## Explain the problem

Type `/duck` and explain the code as if someone were listening. Speak aloud or use the scratchpad. No recording, prompts or suggestions. Enter keeps the text in the pane. The mod holds your notes in memory while the session stays open, including when you switch tabs. Use Clear notes to erase the scratchpad. It does not append notes to Claude or to a handoff.

## Choose when to ask for help

- `/debate` opens the separate decision exercise. Choose Draft Debate prompt and add whichever details you want to share. The exercise asks you to justify the change, switch sides, test your assumptions and decide. Preview the instruction with `/debate text`.
- Check and Pair prepare a test question or a teammate handoff. The handoff starts without your working notes.
- `/lens build` and `/lens review` prepare questions about a change or a linked pull request. Use `/lens text` for the selected question.

All prepared prompts require a separate send. Claude can see other material already in your session. Use the appropriate access controls for your organization. The browser board is a separate local example. It has no connection to this mod or to a live team.

## Media

Show screenshots inline in the application PR. Link the silent annotated MP4 and editable single-slide PowerPoint from the separate showcase repository. Use fictional examples when demonstrating private notes.
