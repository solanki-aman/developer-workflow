const topics = [
  [
    [
      "Challenge my plan",
      "Which assumptions came from the ticket? Compare the proposed approach with the agreed outcome and any developer overrides. Show one simpler alternative and the trade-off.",
    ],
    [
      "Find existing code",
      "Before we add code, find the closest implementation in this project and its related repositories. Compare reuse, extension and a new implementation. Recommend the smallest change.",
    ],
    [
      "Check latency",
      "Compare the critical path before and after this change. Count added calls and round trips. Compare p95 only for equivalent measured workloads. If measurements are missing, propose a reproducible benchmark.",
    ],
    [
      "Break my change",
      "Try to disprove the main user-facing claim. Trace one counterexample through the code. Would the current tests catch it? Give the smallest failing test you would add.",
    ],
  ],
  [
    [
      "Trace across repos",
      "Which unchanged caller could break? Trace one request across the affected repositories. Show the request, response and first point where the contract could fail.",
    ],
    [
      "Challenge the tests",
      "Which test could still pass if the behavior were broken? Show the missing assertion and an input that would expose the gap. Separate observed defects from hypotheses.",
    ],
    [
      "Reverse the rollout",
      "What happens if we ship the API first, then roll it back while the new client stays live? Check both version combinations. Identify any irreversible effects.",
    ],
    [
      "Since my last review",
      "Compare the last revision I reviewed with the current one across all linked PRs. Which findings are fixed, still open or invalidated? If the baseline is missing, ask for it.",
    ],
  ],
];
const guard =
  "Use the current change or linked PRs. Cite code or test evidence and identify gaps. Ask for missing scope. Keep this read-only and private.";
export function register(on) {
  const views = ["pulse", "review", "board", "room", "resume"];
  const viewNames = ["Team Pulse", "Review", "Board", "Room", "Resume"];
  const guide =
    "Use /piper [demo|FEATURE] [pulse|review|board|room|resume] [channel:CHANNEL_ID]. For example, /piper JIRA-203 review.";
  let scope = [],
    channel = "",
    current = "pulse",
    snapshot = null,
    generation = 0,
    notice = "",
    composing = "",
    pending = "",
    sending = false,
    busy = false,
    timer = null;
  const stopWatching = () => {
    if (timer) timer.cancel();
    timer = null;
  };
  const clearRoom = () => {
    stopWatching();
    composing = "";
    pending = "";
  };
  const program = (root) => [
    "python3",
    "-I",
    root + "/skills/team-desk/scripts/desk.py",
  ];
  const load = async (root, run, mode) => {
    if (sending) return;
    const mine = ++generation;
    if (mode !== current) {
      clearRoom();
      snapshot = null;
    }
    current = mode;
    busy = true;
    notice = "";
    const args = [...program(root), ...scope, "--view", mode, "--json"];
    if (channel && (mode === "room" || mode === "pulse"))
      args.push("--channel", channel);
    try {
      const proc = await run(args);
      if (mine !== generation) return;
      if (proc.exitCode !== 0 || proc.isStdoutTruncated) throw Error();
      const result = JSON.parse(proc.stdout);
      if (!Array.isArray(result.lines) || result.view !== mode) throw Error();
      snapshot = result;
      if (result.connection === "Offline") {
        stopWatching();
        notice = "Room offline. Check PIED_PIPER_GATEWAY_HOME and channel access.";
      }
    } catch {
      if (mine !== generation) return;
      stopWatching();
      snapshot = null;
      notice =
        "Unable to load Pied Piper. Check Python 3.10+, process permission and the plugin installation.";
    } finally {
      if (mine === generation) busy = false;
    }
  };
  on("command.run", { command: "piper" }, async ($, e) => {
    if (sending) return { text: "Waiting for the channel receipt." };
    const parts = (e.args || "").trim().split(/\s+/).filter(Boolean);
    if (!parts.length) {
      const draft = "Use Pied Piper’s coach skill on my current task. Check the evidence first, stay quiet on routine work and raise only the most important unresolved trade-off.";
      try {
        const result = await $.prompt.fill({ text: draft + "\n", mode: "append" });
        if (result.isFilled) return { text: "Coaching prompt added. Review it before sending." };
      } catch {
        // Hosts without prompt editing can still display the request.
      }
      return { text: draft };
    }
    let mode = "",
      target = "",
      feature = "";
    for (const word of parts) {
      if (views.includes(word) && !mode) mode = word;
      else if (/^channel:[a-zA-Z0-9_][a-zA-Z0-9_.:-]{0,127}$/.test(word) && !target)
        target = word.slice("channel:".length);
      else if (
        /^[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,63}$/.test(word) &&
        !feature &&
        !views.includes(word)
      )
        feature = word;
      else return { text: guide };
    }
    if (feature === "demo" && target)
      return { text: "The demo never connects to the room." };
    clearRoom();
    channel = target;
    scope =
      feature === "demo" ? ["--demo"] : feature ? ["--feature", feature] : [];
    snapshot = null;
    await load(
      $.plugin.root,
      (argv) => $.process.run(argv, { timeoutMs: 20000 }),
      mode || "pulse",
    );
    const pane = await $.ui.open({
      id: "piper-desk",
      title: "Pied Piper",
      focus: true,
      closeOnEscape: true,
      rows: 18,
      columns: 60,
    });
    if (!pane.isPlaced)
      return {
        text: channel
          ? "Pane unavailable. Use the team-desk skill for this channel."
          : snapshot?.lines.join("\n") || notice,
      };
    await $.ui.invalidate("ui.render");
    return {};
  });
  on("ui.close", async ($, e, next) => {
    if (e.id === "piper-desk") {
      generation++;
      busy = false;
      clearRoom();
      snapshot = null;
    }
    return next(e);
  });
  on("ui.render", { component: "Pane" }, async ($, e, next) => {
    if (e.requestId !== "piper-desk") return next(e);
    const { Box, Text, Button, Input } = $.ui.resolve(e);
    const line = (str, bold = false) => Text({ bold, children: [str] });
    const button = (key, label, onPress) => Button({ key, label, onPress });
    const bar = (children) =>
      Box({ flexDirection: "row", columnGap: 1, children });
    const update = async (mode) => {
      if (busy || sending) return;
      await load(
        $.plugin.root,
        (argv) => $.process.run(argv, { timeoutMs: 20000 }),
        mode,
      );
      await $.ui.invalidate("ui.render");
    };
    const actions = [
      button("reload", busy ? "Loading…" : "Refresh", () => update(current)),
    ];
    const editor = [];
    if (current === "room" && channel && snapshot?.connection === "Live") {
      actions.push(
        button("watch", timer ? "Pause updates" : "Follow", () => {
          if (timer) stopWatching();
          else
            timer = $.clock.every(8000, () => {
              if (current === "room" && !pending && !busy && !sending)
                void update("room");
            });
          return $.ui.invalidate("ui.render");
        }),
      );
      editor.push(
        line("Human message to " + channel + " · visible in channel history"),
      );
      if (!pending) {
        editor.push(
          Input({
            key: "reply",
            rows: 2,
            value: composing,
            placeholder: "Only this message will be sent",
            submitLabel: "Preview",
            onInput: (v) => {
              composing = v;
            },
            onSubmit: (v) => {
              composing = v;
              pending = v.trim();
              return $.ui.invalidate("ui.render");
            },
          }),
        );
        editor.push(
          button("preview", "Preview message", () => {
            pending = composing.trim();
            return $.ui.invalidate("ui.render");
          }),
        );
      } else {
        const approved = pending,
          destination = channel;
        editor.push(
          line(approved),
          bar([
            button("back", "Edit", () => {
              if (!sending) pending = "";
              return $.ui.invalidate("ui.render");
            }),
            button(
              "send",
              sending ? "Sending…" : "Send to " + destination,
              async () => {
                if (
                  sending ||
                  busy ||
                  current !== "room" ||
                  pending !== approved ||
                  channel !== destination
                )
                  return;
                if (approved.length > 1500 || /@[^\s@]/.test(approved)) {
                  notice =
                    "Use up to 1,500 characters without @mentions.";
                  return $.ui.invalidate("ui.render");
                }
                sending = true;
                stopWatching();
                const before = generation;
                try {
                  const receipt = await $.process.run(
                    [
                      ...program($.plugin.root),
                      "--channel",
                      destination,
                      "--say",
                      "--confirm-channel",
                      destination,
                    ],
                    { stdin: approved, timeoutMs: 15000 },
                  );
                  const result = JSON.parse(receipt.stdout);
                  if (
                    receipt.exitCode !== 0 ||
                    !result.sent ||
                    result.channel !== destination
                  )
                    throw Error();
                  if (before === generation) {
                    pending = "";
                    composing = "";
                    notice =
                      "Sent to " + destination + ". Refresh to read replies.";
                  }
                } catch {
                  if (before === generation) {
                    pending = "";
                    notice =
                      "Delivery unconfirmed. Check the channel before retrying.";
                  }
                } finally {
                  sending = false;
                }
                return $.ui.invalidate("ui.render");
              },
            ),
          ]),
        );
      }
    }
    return Box({
      flexDirection: "column",
      children: [
        bar(
          views.map((mode, i) =>
            Button({
              key: "piper-" + mode,
              label: viewNames[i],
              plain: true,
              dimColor: mode !== current,
              onPress: () => update(mode),
            }),
          ),
        ),
        ...(snapshot
          ? [
              line(
                (snapshot.sample ? "Sample · " : "") +
                  snapshot.feature +
                  " · " +
                  snapshot.title,
                true,
              ),
              ...snapshot.lines.map((s) => line(s)),
            ]
          : []),
        bar(actions),
        ...editor,
        line(notice || "Only an explicit Send shares a message."),
      ],
    });
  });
  let view = 0,
    hint = "",
    scratch = "";
  on("command.run", { command: "debate" }, async ($, e) => {
    if ((e.args || "").trim() === "text") return { text: deskCards[3][3] };
    view = 3;
    hint = "";
    await $.ui.open({
      id: "duck-desk",
      title: "Developer workspace",
      focus: true,
      closeOnEscape: true,
    });
    return {};
  });
  on("command.run", { command: "duck" }, async ($, e) => {
    if ((e.args || "").trim() === "text")
      return {
        text: "Explain your code in your own words. Use /duck for a quiet scratchpad or /debate for a challenge.",
      };
    view = 0;
    hint = "";
    await $.ui.open({
      id: "duck-desk",
      title: "Developer workspace",
      focus: true,
      closeOnEscape: true,
    });
    return {};
  });
  on("ui.render", { component: "Pane" }, async ($, e, next) => {
    if (e.requestId !== "duck-desk") return next(e);
    const { Box, Text, Button, Input } = $.ui.resolve(e);
    const update = () => $.ui.invalidate("ui.render");
    const [role, title, question, draft] = deskCards[view];
    return Box({
      flexDirection: "column",
      children: [
        Box({
          flexDirection: "row",
          columnGap: 2,
          children: deskCards.map(([label], i) =>
            Button({
              key: "desk-" + i,
              label,
              hotkey: String(i + 1),
              plain: true,
              dimColor: i !== view,
              onPress: () => {
                view = i;
                hint = "";
                update();
              },
            }),
          ),
        }),
        Text({ bold: true, children: [title] }),
        Text({ children: [question] }),
        ...(view === 0
          ? [
              Input({
                key: "notes",
                rows: 6,
                value: scratch,
                placeholder: "I expected…",
                submitLabel: "Keep here",
                onInput: (value) => {
                  scratch = value;
                },
                onSubmit: (value) => {
                  scratch = value;
                },
              }),
              Text({
                dimColor: true,
                children: [
                  "Working notes stay in this pane until cleared or the session ends.",
                ],
              }),
              Button({
                key: "clear",
                label: "Clear notes",
                onPress: () => {
                  scratch = "";
                  update();
                },
              }),
            ]
          : [
              Text({ dimColor: true, children: [" "] }),
              Button({
                key: "prepare",
                label: "Draft " + role + " prompt",
                hotkey: "d",
                variant: "primary",
                onPress: async () => {
                  try {
                    const result = await $.prompt.fill({
                      text: "\n" + draft,
                      mode: "append",
                    });
                    hint = result.isFilled
                      ? "Draft added. Read it before sending."
                      : "Check your draft or use /duck text.";
                  } catch {
                    hint = "Check your draft or use /duck text.";
                  }
                  update();
                },
              }),
              Text({
                dimColor: true,
                children: [
                  hint ||
                    "Only the prepared prompt goes into your draft. You decide when to send.",
                ],
              }),
            ]),
      ],
    });
  });
  let tab = 1,
    selected = 0,
    note = "";
  on("session.start", async ($, e, next) => {
    await $.command.register({
      name: "piper",
      description: "Draft a coaching request or open a named workspace view",
      argumentHint: "[demo|FEATURE] [pulse|review|board|room|resume] [channel:CHANNEL_ID]",
    });
    await $.command.register({
      name: "duck",
      description: "Explain your code in a silent scratchpad",
    });
    await $.command.register({
      name: "debate",
      description: "Challenge a decision by arguing both sides",
    });
    await $.command.register({
      name: "lens",
      description: "Draft a self-review or PR question",
      argumentHint: "[build|review|text]",
    });
    return next(e);
  });
  on("command.run", { command: "lens" }, async ($, e) => {
    const mode = (e.args || "").trim();
    if (mode === "text")
      return { text: topics[tab][selected][1] + " " + guard };
    if (mode === "build" || mode === "review") {
      tab = mode === "build" ? 0 : 1;
      selected = 0;
    }
    note = "";
    await $.ui.open({
      id: "review-lens",
      title: "Review Lens",
      focus: true,
      closeOnEscape: true,
    });
    return {};
  });
  on("ui.render", { component: "Pane" }, async ($, e, next) => {
    if (e.requestId !== "review-lens") return next(e);
    const { Box, Text, Button } = $.ui.resolve(e);
    const refresh = () => $.ui.invalidate("ui.render");
    const label = (s, dimColor = false) => Text({ children: [s], dimColor });
    const draft = topics[tab][selected][1] + " " + guard;
    const action = async () => {
      try {
        const result = await $.prompt.fill({
          text: "\n" + draft,
          mode: "append",
        });
        note = result.isFilled
          ? "Draft added. Check the scope before sending."
          : "Check the prompt box. Use /lens text for a copy.";
      } catch {
        note = "Check the prompt box. Use /lens text for a copy.";
      }
      refresh();
    };
    return Box({
      flexDirection: "column",
      children: [
        Box({
          flexDirection: "row",
          columnGap: 2,
          children: ["Self-review", "Reviewer"].map((name, i) =>
            Button({
              key: "tab-" + i,
              label: name,
              hotkey: i ? "r" : "s",
              plain: true,
              dimColor: tab !== i,
              onPress: () => {
                tab = i;
                selected = 0;
                note = "";
                refresh();
              },
            }),
          ),
        }),
        label(" "),
        ...topics[tab].map(([name], i) =>
          Button({
            key: "topic-" + i,
            label: (i === selected ? "› " : "  ") + name,
            hotkey: String(i + 1),
            plain: true,
            dimColor: i !== selected,
            onPress: () => {
              selected = i;
              note = "";
              refresh();
            },
          }),
        ),
        label(" "),
        Text({ bold: true, children: ["Question preview"] }),
        label(topics[tab][selected][1]),
        label(guard, true),
        label(" "),
        Button({
          key: "draft",
          label: "Add to prompt",
          hotkey: "a",
          variant: "primary",
          onPress: action,
        }),
        label(note || "You decide when to send.", true),
      ],
    });
  });
}

const deskCards = [
  [
    "Explain",
    "Rubber duck debugging",
    "Explain the code step by step. No replies or suggestions.",
    "",
  ],
  [
    "Check",
    "Before you ship",
    "What breaks first? Which test would catch it?",
    "Ask me to predict a user-visible failure before you inspect the change. Wait for my answer. Then challenge my prediction using the current diff and any available callers in linked repositories. Check the opposite rollout order and extra round trips. Distinguish measured facts from assumptions. Ask which trade-off I accept before drafting any recommendation. No writes or posting.",
  ],
  [
    "Pair",
    "Ask for a second opinion",
    "What one decision needs another person?",
    "Help me draft a short handoff for a teammate. First ask me what decision is open and what I choose to share. Wait for my reply. Use only information I explicitly select, including any related PR links. Draft the shared goal, the unresolved question and one concrete check. Leave out our private debate. Do not send, post or edit anything.",
  ],
  [
    "Debate",
    "Make your case",
    "Who has the problem? Why solve it now?",
    "Challenge a decision with me. Ask one question at a time and wait for my reply. First ask me to explain the problem, my proposed decision and why doing nothing would hurt someone. Do not offer a solution yet. Treat any ticket as a proposal. Ask me to defend the weakest assumption with evidence. Then switch sides. Have me make the strongest case for the alternative, including doing nothing. Once I have tried, challenge me with a concrete counterexample and ask what would change my mind. If I ask you to defend your recommendation, argue for it with evidence and state its weakest assumption. Let me keep, revise or defer my decision. Ask for my reason. End with a short draft of my choice, rationale, remaining risk and next test for me to edit. Respect my choice even when we disagree. Skip answered questions. Stop if I opt out. Do not change files or post anything.",
  ],
];
