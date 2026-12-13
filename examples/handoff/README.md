# FIN-204 · Explain a spending variance as results arrive

Developer brief · Design and research decisions remain open.

**Source revisions** — Fictional example · Finance UI r18, reporting API v2, agent r12

**Who can clarify** — Reporting team for the API, research lead for task validation

**Who** — A finance partner checking a department's monthly spend on a laptop or phone.

**User task** — Identify why spending exceeded plan and decide whether the result is complete enough to share.

**Today** — A fast narrative appears before a slower chart. Readers can mistake the partial answer for the final report.

**Success looks like** — A reader identifies the largest driver, recognizes incomplete results and can recover without losing context.

**Scope and exclusions** — Design the reading and recovery flow. Exclude editing the budget, exports and new permissions.

**Release and permissions** — Reuse the existing variance\_insights release control for the same audience. When off, keep the current report.

## Open questions for design

- Can users tell which amounts are provisional before the final event?
- Should a partial failure stay inline or also appear in the report summary?
- API owner to confirm whether a failed block can be retried independently.

## Constraints

- Keep API arrival order on screen and in reading order. Announce meaningful changes in sequence. Preserve focus on updates.
- Use existing components, support keyboard navigation and reduced motion, and avoid horizontal scrolling on a narrow screen.
- The service may omit the explanation. A missing number is not zero.

## Decisions and overrides

- The example ticket proposed automatic retries. Engineering ruled those out until duplicate requests are safe.
- Research can challenge the layout and recovery flow. The order of the evidence is fixed.

## Components to consider

- src/components/VarianceChart.tsx — Show plan versus actuals with a text equivalent. · Loading, provisional, final, unavailable
- src/components/InsightText.tsx — Explain the main cost driver. · Pending, ready, missing
- src/components/InlineNotice.tsx — Distinguish partial data from a denied request. · Advisory, failure, denied

## API capabilities

### explainVariance · synthetic

POST /v2/reports/\{reportId\}/explanation · Invented API v2 example. A POST returns a stream of ordered events.

**Access** — Requires report read access. The client cannot grant permission.

**Failure and recovery** — Timeout, cancellation and reconnection remain unverified. Do not promise automatic recovery.

- period is a required month in YYYY-MM. Values are whole USD in this example.
- blockId identifies a stable position. An update changes the content in place.
- amount may be null while pending. explanation is optional. Only a complete event marks the report final.

**Expected sequence** · Keep updates in their original slots. Verify actual delivery and perception separately.

1. A · chart — Render the first comparison or an explicit failure before revealing the explanation.
2. B · text — Read the explanation after the chart.
3. A · update — Keep the original chart position. Announce the revised amount.
4. Report · complete — Signal completion without moving focus.

**Complete stream** · 200 — Show the revised chart in the original position and label the result final only on completion.

Synthetic request and response

~~~json
{
  "request": {
    "period": "2026-10"
  },
  "response": [
    {
      "blockId": "A",
      "event": "chart",
      "amount": 12000,
      "plan": 10000
    },
    {
      "blockId": "B",
      "event": "text",
      "explanation": "Travel is the largest driver."
    },
    {
      "blockId": "A",
      "event": "update",
      "amount": 11800
    },
    {
      "event": "complete"
    }
  ]
}
~~~

**Partial failure** · 200 — Keep the chart slot and communicate that the result is incomplete.

Synthetic request and response

~~~json
{
  "request": {
    "period": "2026-10"
  },
  "response": [
    {
      "blockId": "A",
      "event": "chart",
      "amount": null
    },
    {
      "blockId": "A",
      "event": "error",
      "code": "DATA_DELAYED"
    }
  ]
}
~~~

**Access denied** · 403 — Remove stale content and explain the access boundary.

Synthetic request and response

~~~json
{
  "request": {
    "period": "2026-10"
  },
  "response": {
    "code": "REPORT_DENIED"
  }
}
~~~

## Development evidence

No observed trace attached. Examples and expected sequences are illustrative.

## Delivery and reading order

No order audit supplied. Verify what users see and hear, including late updates and failures.

## Acceptance scenarios

- A slow chart followed by quick text stays first. The reader explains what changed when the chart updates.
- When access is denied, no previous report values remain visible.
- With reduced motion and keyboard only, a reader can identify the failed section without losing focus.

## Supporting material

- Example only. No production screenshots, recordings or participant data are included.
- Request the current mobile screen and accessibility study from the research lead before choosing a layout.
