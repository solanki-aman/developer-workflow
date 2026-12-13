import { createObserver } from "../../plugins/pied-piper/skills/team-desk/assets/observe.mjs";
import { readFileSync } from "node:fs";
const schema = JSON.parse(readFileSync(new URL("../../plugins/pied-piper/skills/team-desk/assets/ux-schema.json", import.meta.url)));
const { observe, drain } = createObserver(schema, { enabled: true });
observe("saveDraft", "loading");
observe("saveDraft", "conflict", {
  status: 412, elapsedMs: 312, body: { version: 8, conflict: true, message: "example detail", privateField: "discard" }
});
observe("saveDraft", "success", { status: 200, elapsedMs: 98, body: { version: 9 } });
console.log(JSON.stringify(drain()));
