# Pied Piper engineering values

1. **Preserve the user's sequence.** Arrival order at the API boundary defines the order of meaningful events within one response. People should experience that sequence even when a later block is faster to prepare.
2. **Ground designs in evidence.** Differentiate observed behavior, documented capability and proposed behavior. Treat missing evidence as an open question.
3. **Give people the decision.** Challenge assumptions, including the ticket's proposed solution. Ask the developer to explain the trade-off. Research owns the user evidence.
4. **Release a capability together.** Reuse controls when purpose, audience and rollback match. Respect required coverage and give temporary branches a removal plan.
5. **Make the code readable on its own.** Use domain names. Explain constraints once. Leave no agent-to-agent instructions in source.

## One sequence from ingress to perception

For each response, assign a stable event ordinal **before** any asynchronous work. Preserve first arrival, even when timestamps tie. If the source already specifies sequence numbers, verify they agree with arrival order and surface gaps. Do not silently sort by timestamp, priority, block type or completion time.

- **API** — Prepare independent work concurrently. Commit each event to the stream in arrival order. Keep the stream identifier and event identity stable across reconnects. Deduplicate confirmed replays before committing twice. Never guess about a missing event. Recover it or signal a visible interruption. Keep unrelated responses independent.
- **UI** — Reserve each block's position on first arrival. A placeholder gives feedback. It does not count as a meaningful reveal. Hold later content until the preceding event has a readable result or an explicit failure. Update repeated blocks in place. A later update to an existing block follows the event sequence without moving that block. Keep scroll and focus stable. Avoid animation delays and forced autoscroll.
- **Recovery** — Give expensive tasks a measured deadline, bounded buffers and cancellation. Preserve an error or retry affordance in the original slot. If the ordered commit itself fails, stop that stream and recover from the last acknowledged position. Never let an old response write into a new one.
- **Perception** — Check the earliest meaningful paint, every intermediate layout, DOM reading order and accessible announcement order. Use headings or position labels when concurrent content could confuse readers. Group noisy token deltas into meaningful updates before the audit. Test with keyboard navigation, reduced motion and a screen reader. Ask a participant what came first and what changed. A correct final screenshot alone cannot establish perceived order.

### Example

| Event | API arrival | What the user should experience |
| --- | --- | --- |
| 1 | Chart A | A readable chart, summary or explicit failure before the later answer |
| 2 | Text B | Text below A, even if B finished first |
| 3 | Update A | A updates in place. The change is announced after B. |
| 4 | Table C fails | Recovery stays in C's slot. Subsequent content can proceed. |

### Validate an ordered stream

[Order helpers](assets/order.mjs) are opt-in reference utilities for an instrumented development flow. Instantiate one queue per stream at each asynchronous stage. Call the queue synchronously at arrival, before awaiting anything. It starts preparation concurrently and serializes commit callbacks. Return a promise from the callback until the write or meaningful paint completes. The caller supplies timeouts, backpressure, replay handling and cancellation. Never run a queue shared across users.

```js
const enqueue = orderedCommit();
function onBlock(event) {
  return enqueue(
    () => prepareWithDeadline(event),
    result => result.ok
      ? commitAndWaitForPaint(event, result.value)
      : showFailureAndWaitForPaint(event)
  );
}
```

Use `createOrderTrace()` in an isolated integration test. `arrive(blockKey)` assigns event numbers from 1 and replaces raw block keys with local ordinals. Record `sent(n)`, `received(n)` and `announced(n)` at their actual boundaries. After each meaningful reveal call `revealed(n, visualBlockKeys, readingBlockKeys)` with independently measured layout and document order. For separate API and browser processes, join the logs by response and event identity while preserving the order recorded by each observer. Never reconstruct the expected order from the final DOM.

Put the resulting `snapshot()` under `order` in the review profile. See the last two [replay fixtures](assets/incidents.json). Run from the Team Desk folder with a real rollout profile.

```sh
python3 -I scripts/gate.py --ordered-blocks --review-config /path/to/profile.json \
  --repo api /path/to/api origin/main --repo ui /path/to/ui origin/main
```

Exit 2 means required evidence is missing or malformed. Exit 1 signals a divergence or other blocking finding. The compact check covers one completed trace of up to 200 meaningful events. It assumes one accessible notification per meaningful event. For grouped updates, define and test the group boundary separately. It checks submitted observations, not human comprehension. Run `python3 ui/order_smoke.py` from the repository root for a Chromium demonstration with deliberately reversed preparation, repeated blocks and an error.
