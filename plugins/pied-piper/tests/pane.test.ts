import { test, expect } from "claude-code/testing";
const pane = {
  plugin: "pied-piper",
  component: "Pane",
  requestId: "review-lens",
  viewport: { columns: 120, rows: 40 },
  props: {
    title: "Review Lens",
    isFocused: true,
    bodyColumns: 52,
    placement: "inline",
    scroll: { offset: 0, bodyRows: 12 },
    view: {},
  },
} as const;

test("the command registers and opens a pane", async ($, on) => {
  let name = "",
    id = "";
  on("session.start", () => ({ cwd: "/work" }));
  on("command.register", ($, e) => {
    name = e.name;
    return { value: undefined };
  });
  on("ui.open", ($, e) => {
    id = e.id;
    return { value: { isPlaced: true } };
  });
  await $.session.start({
    surface: "terminal",
    isInteractive: true,
    cwd: "/work",
  });
  await $.command.run({ command: "lens", args: "build" });
  expect(name).toBe("lens");
  expect(id).toBe("review-lens");
  expect(
    (await $.command.run({ command: "lens", args: "text" })).text,
  ).toContain("assumptions");
});
for (const surface of ["terminal", "desktop"] as const) {
  test(
    surface + " switches roles and appends only on request",
    async ($, on) => {
      let draft = "PR #19",
        sent = 0;
      on("prompt.fill", ($, e) => {
        expect(e.mode).toBe("append");
        draft += e.text;
        return { isFilled: true };
      });
      on("prompt.submit", () => {
        sent++;
        return { deny: "Test" };
      });
      const ui = await $.ui.mount({ ...pane, surface });
      await ui.press({ key: "tab-0" });
      await ui.press({ key: "topic-2" });
      expect(await ui.find({ type: "Text", text: /p95/ })).toBeDefined();
      await ui.press({ key: "tab-1" });
      await ui.press({ key: "topic-3" });
      expect(draft).toBe("PR #19");
      await ui.press({ key: "draft" });
      expect(draft).toContain("PR #19\nCompare the last revision");
      expect(sent).toBe(0);
      expect(
        await ui.find({ type: "Text", text: /Draft added/ }),
      ).toBeDefined();
      await ui.unmount();
    },
  );
}
test("all eight questions have a private plain text fallback", async ($, on) => {
  const ui = await $.ui.mount({ ...pane, surface: "terminal" });
  const set = new Set<string>();
  for (let t = 0; t < 2; t++) {
    await ui.press({ key: "tab-" + t });
    for (let i = 0; i < 4; i++) {
      await ui.press({ key: "topic-" + i });
      const { text } = await $.command.run({ command: "lens", args: "text" });
      expect(text).toContain("read-only and private");
      set.add(text);
    }
  }
  expect(set.size).toBe(8);
  await ui.unmount();
});
test("blocked draft does not report success", async ($, on) => {
  on("prompt.fill", () => ({ isFilled: false }));
  const ui = await $.ui.mount({ ...pane, surface: "terminal" });
  await ui.press({ key: "draft" });
  expect(
    await ui.find({ type: "Text", text: /Use \/lens text/ }),
  ).toBeDefined();
  await ui.unmount();
});
for (const surface of ["terminal", "desktop"] as const) {
  test(
    surface + " lets the human argue both sides before deciding",
    async ($, on) => {
      let text = "";
      on("prompt.fill", ($, e) => {
        text = e.text;
        return { isFilled: true };
      });
      const ui = await $.ui.mount({ ...pane, surface, requestId: "duck-desk" });
      await ui.press({ key: "desk-3" });
      expect(
        await ui.find({ type: "Text", text: /Make your case/ }),
      ).toBeDefined();
      expect(text).toBe("");
      await ui.press({ key: "prepare" });
      expect(text).toContain("one question at a time");
      expect(text).toContain("switch sides");
      expect(text).toContain("keep, revise or defer");
      await ui.press({ key: "desk-2" });
      await ui.press({ key: "prepare" });
      expect(text).toContain("Do not send");
      await ui.press({ key: "desk-1" });
      await ui.press({ key: "prepare" });
      expect(text).toContain("rollout order");
      await ui.unmount();
    },
  );
}

for (const surface of ["terminal", "desktop"] as const) {
  test(
    surface + " quiet mode keeps notes out of prompts and handoffs",
    async ($, on) => {
      let appended = "",
        openCount = 0;
      on("ui.open", () => {
        openCount++;
        return { value: { isPlaced: true } };
      });
      on("prompt.fill", ($, e) => {
        appended += e.text;
        return { isFilled: true };
      });
      await $.command.run({ command: "duck", args: "" });
      const ui = await $.ui.mount({ ...pane, surface, requestId: "duck-desk" });
      expect(openCount).toBe(1);
      expect(await ui.find({ key: "prepare" })).toBeUndefined();
      await ui.input({
        key: "notes",
        text: "PRIVATE TOKEN 729",
        kind: "change",
      });
      await ui.input({ key: "notes", text: "PRIVATE TOKEN 729" });
      expect(appended).toBe("");
      await ui.press({ key: "desk-2" });
      await ui.press({ key: "prepare" });
      expect(appended).not.toContain("729");
      await ui.press({ key: "desk-0" });
      expect((await ui.find({ key: "notes" })).props.value).toBe(
        "PRIVATE TOKEN 729",
      );
      await ui.press({ key: "clear" });
      expect((await ui.find({ key: "notes" })).props.value).toBe("");
      await ui.unmount();
    },
  );
}

for (const surface of ["terminal", "desktop"] as const) {
  test(
    surface +
      " reads inline views and sends only the previewed text to the selected channel",
    async ($, on) => {
      on("session.start", () => ({ cwd: "/work" }));
      on("command.register", () => ({ value: undefined }));
      const sent: string[] = [];
      const reads: string[] = [];
      on("ui.open", () => ({ value: { isPlaced: true } }));
      on("process.run", ($, e) => {
        const argv = e.argv;
        const view = argv[argv.indexOf("--view") + 1];
        const channel = argv[argv.indexOf("--channel") + 1];
        const write = argv.includes("--say");
        if (write) {
          expect(argv[argv.indexOf("--confirm-channel") + 1]).toBe("team3");
          sent.push(e.init?.stdin || "");
        } else {
          reads.push(view);
          expect(argv.includes("--dashboard")).toBe(false);
        }
        return {
          value: {
            exitCode: 0,
            stdout: JSON.stringify(
              write
                ? { sent: true, channel }
                : {
                    view,
                    feature: "JIRA-203",
                    title: "Test",
                    connection: "Live",
                    lines: ["Sample " + view],
                  },
            ),
            stderr: "",
            isStdoutTruncated: false,
            isStderrTruncated: false,
          },
        };
      });
      await $.session.start({ surface, isInteractive: true, cwd: "/work" });
      expect(
        (await $.command.run({ command: "piper", args: "demo channel:team3" }))
          .text,
      ).toContain("never connects");
      await $.command.run({ command: "piper", args: "JIRA-203 channel:team3" });
      const ui = await $.ui.mount({
        ...pane,
        surface,
        requestId: "piper-desk",
      });
      expect(
        await ui.find({ type: "Text", text: /Sample pulse/ }),
      ).toBeDefined();
      for (const tab of ["review", "board", "room"])
        await ui.press({ key: "piper-" + tab });
      expect(reads).toEqual(["pulse", "review", "board", "room"]);
      await ui.press({ key: "watch" });
      await ui.press({ key: "watch" });
      await ui.input({ key: "reply", text: "Can we pair?", kind: "change" });
      await ui.press({ key: "preview" });
      expect(sent).toEqual([]);
      await ui.press({ key: "send" });
      expect(sent).toEqual(["Can we pair?"]);
      expect(
        await ui.find({ type: "Text", text: /Sent to team3/ }),
      ).toBeDefined();
      await ui.unmount();
    },
  );
}
