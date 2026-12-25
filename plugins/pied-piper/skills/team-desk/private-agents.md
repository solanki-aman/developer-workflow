# My agent

Use your current coding assistant for repository work. For a private second opinion, open My agent on your own machine. Piper sends the text you enter with task instructions and any previous exchanges you choose to include. It does not attach the repository, Git history, team discussion or Space cards.

## Start on your device

Run these commands from the team-desk directory with the same Piper home and user you joined with. The first checks approved CLIs. The second prints a loopback URL and a separate pairing code.

```sh
python3 -I scripts/piper.py agents list
python3 -I scripts/piper.py agents serve
```

Open the URL on this computer. Enter the code, select an agent, task and model, and write a request. For example, paste a sanitized diff and ask which regression test would catch the riskiest change. Review the streamed answer before copying it. Stop ends the local run. Clear session drops Piper’s in-memory history. Exit the server with Ctrl+C. Keep the terminal and pairing code private.

For an ordinary local Space, complete [Lab setup](lab.md) first, then run the following command.

```sh
python3 -I scripts/lab.py canvas --space --agents --open
```

Choose **My agent** in Chat. A Space invite alone cannot authorize private calls. Remote teammates can launch their own standalone panel. The embedded panel is unavailable in Secure Spaces, behind a reverse proxy or alongside a shared model. The existing shared `--claude` and `--model` options let room participants invoke the host’s configured model and are separate from private agent permissions.

## Choose a runtime

| Agent | How Piper connects | Models and sign-in |
| --- | --- | --- |
| Claude Code | `claude` bare print mode with built-in tools disabled | Default or ANTHROPIC_MODEL. Configure a bare-mode provider. A subscription login alone will not work here. |
| Codex | `codex app-server` over stdio, ephemeral read-only thread | Probes CLI login and the model catalog from `codex debug models`. |
| Cursor | `cursor-agent` with Ask mode and streaming JSON | Probes CLI status and models. Requires an installation advertising Ask mode. |
| ACP | Explicit stdio executable using Agent Client Protocol | Default model. Configure sign-in outside Piper. Piper declines permission requests and offers no filesystem tools. |

For ACP append `--acp /absolute/path/to/approved-runner` to the command. The runner must speak ACP on standard input and output without additional arguments. Only use executables approved for your environment. The browser cannot supply executable paths or command flags.

Piper checks availability without running a test prompt. A status probe may contact a provider. CLI versions, account permissions and provider billing determine which calls succeed. The CLI inherits its environment and runs in a temporary directory. This directory provides no security isolation. The CLI’s own tools, credentials and data retention rules may apply. Use native plugin sessions for edits, approvals and existing subscription workflows.

## Enterprise setup

Set `agent_access` in the [enterprise configuration](team.md) and distribute the updated snapshot through the usual onboarding or managed profile flow. For example, merge this field into enterprise.json.

```json
{
  "agent_access": {
    "claude": ["discuss"],
    "codex": ["review", "research"],
    "cursor": ["prototype"]
  }
}
```

Each named CLI must also appear in `assistants`. ACP needs its own explicit entry and local runner. An absent or empty map disables private agents for joined enterprise teams. Review a changed managed assignment before using the panel. On unmanaged setups without an enterprise policy all supported local adapters are eligible. This setting controls Piper's private panel only. Use device management for executable restrictions.

The supported tasks are discuss, research, prototype, implement, review and ship. They select instructions for an advisory response. Implement proposes changes and ship drafts release guidance. Neither grants write or publish access.

One run can be active per server, with a two-minute timeout. Continuation replays up to three successful exchanges in memory, limited to 8,000 characters per request and per prior answer, with the same agent, task, model selection and team snapshot. Each run opens a fresh CLI session. Switching any selection requires a fresh conversation.

The adapter design draws on [Open Design](https://github.com/nexu-io/open-design). Piper implements its own local adapters.
