# Pied Piper in Claude Code

With mods enabled, use the installed plugin or try it directly from the repository root. Disable the older standalone Review Lens first to avoid duplicate commands.

```sh
claude plugin validate ./plugins/pied-piper
claude plugin test ./plugins/pied-piper
claude --plugin-dir ./plugins/pied-piper
```

## Start with /piper demo

The sample shows two developers working on the same save path. Switch to **Review** for the measured regression, **Board** for pending work or **Room** for sample messages. The sample never contacts Ace. The pane runs the bundled Python script on demand. If mods are unavailable, ask the agent to use Pied Piper Team Desk in chat.

- `/piper CAN-203` shows local activity, overlaps and open questions for the feature. Without a key the feature is LOCAL. Use Refresh to reread.
- `/piper CAN-203 review` inspects tracked changes in the current checkout. For multiple repositories, ask Team Desk in chat and name the checkouts and bases.
- `/piper CAN-203 room ace:CHANNEL_ID` reads a [configured Ace channel](../skills/team-desk/reference.md). Follow polls every eight seconds while Room is open. Switch views to stop following and discard the draft. Preview shows the message before you choose Send. Channel history is shared. A feature key does not filter messages within a channel.
- `/piper CAN-203 board` groups local claims, pending requests and recorded outcomes. It never publishes the journal.

## Explain the problem

Type `/duck` and explain the code as if someone were listening. Speak aloud or use the scratchpad. No recording, prompts or suggestions. Enter keeps the text in the pane. The mod holds your notes in memory while the session stays open, including when you switch tabs. Use Clear notes to erase the scratchpad. It does not append notes to Claude or to a handoff.

## Choose when to ask for help

- `/debate` opens the separate decision exercise. Choose Draft Debate prompt and add whichever details you want to share. The exercise asks you to justify the change, switch sides, test your assumptions and decide. Preview the instruction with `/debate text`.
- Check and Pair prepare a test question or a teammate handoff. The handoff starts without your working notes.
- `/lens build` and `/lens review` prepare questions about a change or a linked pull request. Use `/lens text` for the selected question.

All prepared prompts require a separate send. Claude can see other material already in your session. Use the appropriate access controls for your organization. The browser board is a separate local example. It has no connection to this mod or to a live team.

## Media

Show screenshots inline in the application PR. Link the silent annotated MP4 and editable single-slide PowerPoint from the separate showcase repository. Use fictional examples when demonstrating private notes.
