# Start with a task and an API trace

Start independently or [read a developer handoff](handoff.md). Research owns the question. Engineering verifies which states are possible. Design explores different ways to complete the task. The developer and researcher decide together which outcome the evidence supports.

```mermaid
flowchart TD
  A["Observe a real task"] --> B["Explore failure cases"]
  B --> C["Agree on one user outcome"]
  C --> D["Capture approved response shapes"]
  D --> E{"Enough evidence?"}
  E -->|No| F["List contract gaps"]
  F --> D
  E -->|Yes| G["Inline recovery"]
  E -->|Yes| H["Compare versions"]
  G --> I["Test both with the same scenario"]
  H --> I
  I --> J{"Can users recover?"}
  J -->|No| C
  J -->|Yes| K["Record choice and rationale"]
```

For ordered responses, apply [arrival and perception checks](values.md). Record the sequence participants experienced, including late results and updates. The response-shape hook alone cannot prove delivery or display order.

## Observe the application

Use [the observer](assets/observe.mjs) at the existing development API client or stream reducer after parsing. Pass a fixed operation label, the observed state and only the already available metadata and parsed object. Use one observer per scenario. Review [the allowlist](assets/ux-schema.json) with the API owner. Keep names static. Never use URLs, dynamic keys or participant details as labels. Do not patch global fetch, intercept unrelated traffic, save raw traces or enable capture in production.

```js
import { createObserver } from "./observe.mjs";

const trace = createObserver(
  { saveDraft: ["version", "conflict", "message"] },
  { enabled: isDevelopment && captureApproved }
);

trace.observe("saveDraft", "loading");
// Call from the existing response handler when a conflict is observed.
trace.observe("saveDraft", "conflict", { status, body, elapsedMs });
const sample = trace.drain();
```

The observer is off by default. It keeps up to 100 events in memory, in order. No network calls, body values, headers, URLs or automatic writes. Timing is coarse, under 200 ms, 200–999 ms, at least one second or unknown. These buckets are for interaction design. Use measured benchmarks for latency reviews. Only supply plain parsed JSON objects. Drain once after the scenario, review the metadata and pass the JSON array to `ux.py capture` on stdin. The importer validates structure against the schema. It cannot verify that a human supplied a truthful label.

## Design against evidence

| Evidence | Design implication |
| --- | --- |
| Loading or partial output | Keep the task visible. Show progress without inventing percentages or a cancel operation. |
| Success and empty | Distinguish a completed request with no rows from a failed request. |
| HTTP 412 and version metadata | Preserve the local draft. Offer comparison only after verifying a supported read of the saved version. |
| Timeout, denial, cancellation or missing field | Mark unsupported states as open questions. Check retry safety, focus, screen-reader announcements and keyboard recovery. |

Use approved design-system components. Explore at least two distinct flows, including the simplest current behavior. Test task completion, irreversible mistakes, time, accessibility and comprehension on the same scenario. Keep synthetic examples separate from participant evidence. Free-text entries are stored locally as entered. Use de-identified summaries only. Never publish the journal.

A researcher can create a named local room. Contributors using the same trusted journal can add evidence, alternatives and observations. Display names are labels. This is a local SQLite record with no identity or remote sync. For distributed work, draft a minimal summary for an existing shared channel and require explicit approval before sending. Use the room key to link the two. No channel is created remotely.
