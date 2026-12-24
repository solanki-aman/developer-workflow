import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const source = readFileSync(new URL("../plugins/pied-piper/claude/register.js", import.meta.url));
const { register } = await import("data:text/javascript;base64," + source.toString("base64"));
let command;
register((event, match, handler) => {
  if (event === "command.run" && match.command === "piper") command = handler;
});

test("bare Piper prepares coaching without starting the workspace", async () => {
  let draft;
  const prompt = { fill(input) { draft = input; return { isFilled: true }; } };
  const response = await command({prompt}, {args: ""});
  assert.equal(draft.mode, "append");
  assert.match(draft.text, /coach skill/);
  assert.match(response.text, /before sending/);
  assert.match((await command({}, {args: ""})).text, /coach skill/);
});

test("explicit demo still opens a pane", async () => {
  let pane;
  await command({
    plugin: {root: "/example"},
    process: {run(args) {
      assert.ok(args.includes("--demo"));
      return {exitCode: 0, stdout: JSON.stringify({lines: [], view: "pulse"})};
    }},
    ui: {open(options) {pane = options; return {isOpened: true};}, invalidate() {}}
  }, {args: "demo"});
  assert.equal(pane.id, "piper-desk");
});
