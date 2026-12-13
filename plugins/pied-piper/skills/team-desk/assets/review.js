"use strict";
// Local review panes. All profile, Git and journal values are rendered as text.
const labState = { roast: false, version: "7", policy: "guard", selected: 0 };
function mine(kind) {
  return state.rows.filter((e) => e.kind === kind && e.actor === state.user);
}
function valley() {
  return mine("preference").at(-1)?.mode === "valley";
}
function latestCheckpoint() {
  return mine("checkpoint")
    .filter((e) => e.feature === state.feature)
    .at(-1);
}
function reviewNudge() {
  const r = state.report,
    c = latestCheckpoint();
  const open = r?.findings?.filter(
    (f) =>
      !state.feedback.rated.some(
        (v) => v.key === f.key && v.feature === state.feature,
      ),
  ).length;
  return (
    (open
      ? row(
          badge("Shadow review", "hot"),
          esc(open + " findings to assess"),
          button("Inspect", "Review"),
        )
      : "") +
    (r?.error ? empty(r.error) : "") +
    (c
      ? row(badge("Resume"), esc(c.nextStep), button("Checkpoint", "Coach"))
      : "") +
    (valley()
      ? empty(
          "Your startup has one investor, " +
            state.user +
            ". It’s the person reviewing this diff.",
        )
      : "")
  );
}
function reviewLab() {
  const r = state.report;
  if (!r || r.error)
    return box(
      "Shadow reviewer",
      empty(
        r?.error ||
          "Waiting for the diff to settle. The review updates automatically.",
      ),
    );
  const jokes = {
    performance: "Your performance budget just filed for Chapter 11.",
    contract: "The client and the API are in different meetings.",
    tests: "That one test got the whole stage. Bring back the ensemble.",
  };
  const findings = r.findings
    .map((f) => {
      const rated = state.feedback.rated.find(
        (x) => x.key === f.key && x.feature === state.feature,
      );
      return row(
        badge(f.topic, "hot"),
        (labState.roast
          ? "<strong>" +
            esc(jokes[f.topic] || "A plot twist in the diff.") +
            "</strong><br>"
          : "") +
          esc(f.text) +
          "<small>" +
          esc(f.source) +
          "</small>" +
          (rated
            ? "<p>" + esc(rated.outcome + " · " + rated.reason) + "</p>"
            : ""),
        button(rated ? "Update rating" : "Rate", "rateFinding", f.key),
      );
    })
    .join("");
  const rows = r.metrics
    .map(
      (m) =>
        "<tr><th>" +
        esc(m.label) +
        "</th><td>" +
        esc(m.base ?? "—") +
        "</td><td>" +
        esc(m.head ?? "—") +
        "</td><td>" +
        esc(m.limit ?? "—") +
        "</td><td>" +
        badge(
          m.status,
          m.status === "fail" ? "hot" : m.status === "unknown" ? "alt" : "",
        ) +
        "</td></tr>",
    )
    .join("");
  const evidence = box(
    "Performance budget",
    '<div class="scrollTable"><table><thead><tr><th>Measure</th><th>Base</th><th>Head</th><th>Allowed +</th><th>Result</th></tr></thead><tbody>' +
      rows +
      "</tbody></table></div><small>From supplied measurements. Limits are absolute increases.</small>",
  );
  const routes = r.routes
    .map(
      ([a, b]) =>
        '<div class="route">' +
        badge(a, "alt") +
        "<strong>→</strong>" +
        badge(b) +
        "</div>",
    )
    .join("");
  const reuse = r.similar
    .map((s) =>
      row(
        badge("Candidate"),
        "<strong>" +
          esc(s.name) +
          "</strong><small>" +
          esc(s.source) +
          "</small>",
      ),
    )
    .join("");
  const history = r.history
    .map((h) => row(badge(h.source, "alt"), esc(h.text)))
    .join("");
  const gaps = r.gaps.map((g) => row(badge("Gap", "alt"), esc(g))).join("");
  return (
    '<div class="hero"><div><span class="small">' +
    esc(state.feature) +
    " · SHADOW REVIEW</span><h1>" +
    r.findings.length +
    (r.findings.length === 1 ? " finding" : " findings") +
    " to review</h1><p>" +
    r.files.length +
    (r.files.length === 1 ? " changed path · " : " changed paths · ") +
    r.routes.length +
    " downstream paths · " +
    r.gaps.length +
    " coverage gaps</p></div>" +
    button(labState.roast ? "Back to plain review" : "Roast my PR", "roast") +
    "</div>" +
    '<div class="grid"><div>' +
    box(
      "Review findings",
      findings ||
        empty("No configured check raised a finding. Check coverage below."),
      button("Report a miss", "miss"),
    ) +
    evidence +
    box(
      "Time Machine",
      history ||
        empty("No matching Git history or supplied PR and incident records."),
    ) +
    (gaps ? box("Unchecked scope", gaps) : "") +
    "</div><div>" +
    box(
      "Blast radius",
      empty(
        "Possible impact from mapped dependencies. Arrows follow consumers.",
      ) + (routes || empty("No mapped paths reached.")),
    ) +
    box(
      "Reinvention detector",
      (reuse || empty("No matching names found in the scanned declarations.")) +
        r.patterns.map((x) => row(badge("Pattern"), esc(x))).join("") +
        empty("Check behavior and ownership before reusing a candidate."),
    ) +
    box(
      "Review quality",
      empty(
        "Explain which findings helped, and record anything missed. Your feedback stays local.",
      ),
      button("Open coach", "Coach"),
    ) +
    "</div></div>"
  );
}
function jsonBlock(value) {
  return "<pre>" + esc(JSON.stringify(value, null, 2)) + "</pre>";
}
function sandboxResult() {
  const original = Number(labState.version),
    policy = labState.policy;
  const attempts = [];
  let saved = { version: 8, title: "Maya’s title" };
  function patch(version) {
    const request = { method: "PATCH", ifMatch: version, title: "My draft" };
    const rejected = policy !== "unguarded" && version !== saved.version;
    if (!rejected) saved = { version: saved.version + 1, title: request.title };
    attempts.push({
      request,
      response: rejected
        ? { status: 412, version: saved.version }
        : { status: 200, version: saved.version },
    });
  }
  patch(original);
  if (policy === "retry" && attempts[0].response.status === 412)
    patch(saved.version);
  return { attempts, saved };
}
function sameJson(a, b) {
  if (a === b) return true;
  if (
    !a ||
    !b ||
    typeof a !== "object" ||
    typeof b !== "object" ||
    Array.isArray(a) !== Array.isArray(b)
  )
    return false;
  return (
    Object.keys(a).length === Object.keys(b).length &&
    Object.keys(a).every((k) => Object.hasOwn(b, k) && sameJson(a[k], b[k]))
  );
}
function playground() {
  const cases = state.report?.cases || [];
  const sandbox = sandboxResult();
  const picked = cases[labState.selected] || cases[0];
  let result =
    sandbox.saved.version === 8
      ? "Draft kept. The newer title survived."
      : labState.version === "7"
        ? "Lost update. A stale edit overwrote Maya’s title."
        : "Saved against the current version.";
  return (
    box(
      "PR Playground",
      empty(
        "Offline simulation · Maya saved version 8. Try sending version 7, then change the retry policy. No requests leave this desk.",
      ),
    ) +
    '<div class="grid"><div>' +
    box(
      "Two-tab save",
      '<label>Version you opened<select id="version">' +
        [7, 8]
          .map(
            (v) =>
              '<option value="' +
              v +
              '" ' +
              (String(v) === labState.version ? "selected" : "") +
              ">" +
              v +
              "</option>",
          )
          .join("") +
        '</select></label><label>Client and service policy<select id="policy">' +
        [
          ["guard", "Keep the draft on conflict"],
          ["retry", "Retry against the newest version"],
          ["unguarded", "Skip the version check"],
        ]
          .map(
            ([v, t]) =>
              '<option value="' +
              v +
              '" ' +
              (v === labState.policy ? "selected" : "") +
              ">" +
              t +
              "</option>",
          )
          .join("") +
        "</select></label>" +
        button("Replay save", "simulate", "", "primary") +
        '<div class="row"><strong id="outcome">' +
        esc(result) +
        "</strong></div>" +
        jsonBlock(sandbox),
    ) +
    "</div><div>" +
    box(
      "Recorded cases",
      empty(
        "Compare sanitized snapshots from your profile. These are fixture comparisons, not live API calls.",
      ) +
        cases
          .map((c, i) =>
            row(
              badge(c.status, c.status === "fail" ? "hot" : ""),
              esc(c.name),
              button("Inspect case", "case", String(i)),
            ),
          )
          .join("") +
        (picked
          ? "<h3>" +
            esc(picked.name) +
            "</h3>" +
            '<label>Request JSON<textarea id="fixtureRequest" spellcheck="false">' +
            esc(JSON.stringify(picked.request, null, 2)) +
            "</textarea></label>" +
            button("Replay fixture", "fixture") +
            '<div id="fixtureResult" role="status"></div>' +
            jsonBlock({
              expected: picked.expected,
              observed: picked.observed,
            })
          : empty(
              "Add cases to the review profile to inspect your own request and response examples.",
            )),
    ) +
    "</div></div>"
  );
}
function coach() {
  const fb = state.feedback,
    c = latestCheckpoint(),
    ratings = fb.counts;
  const lessons = {
    performance:
      "Measure the slow path and count round trips before editing. Compare the same workload after the change.",
    contract:
      "Test the old client against the new response, then reverse the rollout.",
    tests: "Add a regression test that fails on the original revision.",
  };
  const habits = fb.recurring
    .map((h) =>
      row(
        badge(h.count + " signals", "alt"),
        "<strong>" +
          esc(h.topic) +
          "</strong><p>" +
          esc(
            lessons[h.topic] ||
              "Turn the repeated failure into a focused regression check before the next change.",
          ) +
          "</p>",
      ),
    )
    .join("");
  const proposals = active()
    .filter((e) => e.kind === "proposal")
    .reverse()
    .map((p) => {
      const verdict = active().find(
        (e) => e.kind === "verdict" && e.ref === p.id,
      );
      return row(
        badge(verdict ? verdict.outcome : "pending"),
        describe(p) +
          (verdict
            ? "<small>" +
              esc(verdict.actor + " · " + verdict.reason) +
              "</small>"
            : ""),
        verdict ? "" : button("Review proposal", "verdict", p.id),
      );
    })
    .join("");
  const misses = mine("miss")
    .slice(-5)
    .reverse()
    .map((e) =>
      row(
        badge(e.topic, "hot"),
        describe(e) + "<p>" + esc(e.evidence) + "</p>",
      ),
    )
    .join("");
  const history = fb.rated
    .slice()
    .reverse()
    .slice(0, 6)
    .map((e) => row(badge(e.outcome), describe(e)))
    .join("");
  return (
    '<div class="hero"><div><span class="small">PERSONAL COACH · LOCAL ONLY</span><h1>' +
    esc(state.user) +
    "’s review journal</h1><p>Across your local features · Latest rating per finding</p></div>" +
    button(
      valley() ? "Disable Silicon Valley mode" : "Enable Silicon Valley mode",
      "toggleFun",
    ) +
    "</div>" +
    '<div class="grid"><div>' +
    box(
      "How useful was Pied Piper?",
      stats([
        ["useful", ratings.useful || 0],
        ["dismissed", ratings.dismissed || 0],
        ["incorrect", ratings.incorrect || 0],
        ["missed", fb.misses],
      ]) +
        empty(
          "Dismissals are tracked separately from false positives. Unrated findings are excluded.",
        ) +
        history +
        misses,
      button("Report a miss", "miss"),
    ) +
    box(
      "Proposed review rules",
      empty(
        "A person must review each proposal. Approval records a local decision only. A maintainer still reviews and merges any shared rule change.",
      ) + proposals,
      button("Propose a rule", "proposal"),
    ) +
    "</div><div>" +
    box(
      "End of day",
      c
        ? describe(c) +
            "<h3>Next step</h3>" +
            empty(c.nextStep) +
            "<h3>Open at checkpoint</h3>" +
            empty(c.open.join(" · ") || "None") +
            "<h3>Recent progress</h3>" +
            empty(c.progress.join(" · ") || "None") +
            (valley() ? empty("The servers can sleep. So can you.") : "")
        : empty("Capture progress, open questions and tomorrow’s first step."),
      button("Save checkpoint", "checkpoint"),
    ) +
    box(
      "Patterns to watch",
      habits ||
        empty(
          "Coaching appears after two useful findings or reported misses in the same topic.",
        ),
    ) +
    "</div></div>"
  );
}
function customAction(act, id) {
  if (act === "roast") {
    labState.roast = !labState.roast;
    render();
    return;
  }
  if (act === "fixture") {
    const result = $("fixtureResult");
    try {
      const req = JSON.parse($("fixtureRequest").value);
      const matches = state.report.cases.filter((c) =>
        sameJson(c.request, req),
      );
      result.innerHTML =
        matches.length === 1
          ? badge(matches[0].name) + jsonBlock(matches[0].observed)
          : empty(
              matches.length
                ? "Multiple recorded cases match. Pick a unique request."
                : "No fixture matches this request. No network call was made.",
            );
    } catch {
      result.textContent = "Enter valid request JSON.";
    }
    return;
  }
  if (act === "simulate") {
    labState.version = $("version").value;
    labState.policy = $("policy").value;
    render();
    return;
  }
  if (act === "case") {
    labState.selected = Number(id);
    render();
    return;
  }
  if (!["rateFinding", "toggleFun"].includes(act)) return;
  let item = { feature: state.feature };
  if (act === "toggleFun") {
    const mode = valley() ? "plain" : "valley";
    item = { ...item, kind: "preference", mode };
    modal(
      "Personal style",
      empty(
        mode === "valley"
          ? "Add occasional jokes to your private desk. Reviews stay plain unless you choose Roast my PR."
          : "Return to a plain desk.",
      ),
      "Save preference",
    );
  } else {
    const f = state.report.findings.find((x) => x.key === id);
    if (!f) return;
    item = {
      ...item,
      kind: "rating",
      topic: f.topic,
      key: f.key,
      text: f.text,
    };
    modal(
      "Rate this finding",
      empty(f.text) +
        '<label>Outcome<select name="outcome"><option>useful</option><option>dismissed</option><option>incorrect</option></select></label><label>What happened?<textarea required maxlength="1500" name="reason"></textarea></label>',
      "Save rating",
    );
  }
  $("editor").onsubmit = async (e) => {
    e.preventDefault();
    if ($("submit").disabled) return;
    $("submit").disabled = true;
    try {
      await api("/record", {
        ...item,
        ...Object.fromEntries(new FormData($("editor"))),
      });
      $("modal").close();
      await refresh();
    } catch (e) {
      $("warning").textContent = e.message;
    } finally {
      $("submit").disabled = false;
    }
  };
}
