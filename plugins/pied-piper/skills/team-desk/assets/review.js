"use strict";
// Local review panes. All profile, Git and journal values are rendered as text.
const labState = { filter: "all", roast: false, version: "7", policy: "guard", selected: 0 };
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
    (state.dots.some(d=>d.status==="Ready") ?
      row(badge("Watches","alt"),esc(state.dots.filter(d=>d.status==="Ready").map(d=>d.name).join(" · ")),button("View watches","Dots")):"")+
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
    return sectionHead("Self-review",
      r?.error || "Checking the latest changes. Findings will appear automatically.",
      button("Inspect changes", "Diff"));
  const jokes = {
    performance: "Your performance budget just filed for Chapter 11.",
    contract: "The client and the API are in different meetings.",
    tests: "That one test got the whole stage. Bring back the ensemble.",
  };
  const rating = f => state.feedback.rated.find(x => x.key === f.key && x.feature === state.feature);
  const pending = r.findings.filter(f => !rating(f));
  const choices = [["all","All",r.findings.length],["open","Unrated",pending.length],
                   ["rated","Rated",r.findings.length-pending.length]];
  const filters = '<div class="reviewFilters" role="group" aria-label="Filter by rating">' +
    choices.map(([key,label,count]) => '<button type="button" data-act="reviewFilter" data-id="'+key+
      '" aria-pressed="'+(labState.filter===key)+'">'+label+' <b>'+count+'</b></button>').join("") + '</div>';
  const findings = r.findings
    .filter(f => labState.filter === "all" || Boolean(rating(f)) === (labState.filter === "rated"))
    .map((f) => {
      const rated = rating(f);
      return row(
        badge(f.topic, "hot"),
        (labState.roast
          ? "<strong>" +
            esc(jokes[f.topic] || "A plot twist in the diff.") +
            "</strong><br>"
          : "") +
          esc(f.text) +
          '<div class="findingActions">' +
          button("Think aloud", "think", f.key) +
          (f.case_index !== undefined
            ? button("Replay case", "reproduce", f.key)
            : "") +
          button("Track check", "recordTest", f.key) +
          "</div>" +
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
    '<div class="hero reviewIntro"><div><span class="small">' +
    esc(state.feature) +
    " · SELF-REVIEW</span><h1>" +
    (pending.length ? pending.length + (pending.length === 1 ? " unrated finding" : " unrated findings")
      : r.findings.length ? "All findings rated" : "No findings reported") +
    "</h1><p>" +
    r.files.length +
    (r.files.length === 1 ? " changed path · " : " changed paths · ") +
    r.routes.length +
    " downstream paths · " +
    r.gaps.length +
    " coverage gaps</p></div>" +
    '<div class="actions">' +
    button(labState.roast ? "Standard review" : "Roast my PR", "roast") +
    button("Prepare PR draft", "Ship", "", "primary") + "</div>" +
    "</div>" +
    '<div class="grid"><div>' +
    box(
      "Review findings",
      filters + '<small>Ratings record usefulness. Check fixes separately.</small>' +
        (findings || empty(r.findings.length ? "No findings match this filter." :
          "No configured check raised a finding. Check coverage below.")),
      button("Report a miss", "miss"),
    ) +
    box(
      "Verification",
      '<div id="releaseSummary"></div>',
      button("Continue to Ship", "Ship"),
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
    sectionHead("Test a retry policy",
      "Offline simulation · Maya saved version 8. Send version 7, then change the retry policy. No requests leave this desk.",
      button("Back to findings", "Review")) +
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
  if (["think", "reproduce", "recordTest", "detach"].includes(act))
    return handleFinding(act, id);
  if (act === "reviewFilter" && ["all","open","rated"].includes(id)) {
    labState.filter = id;
    render();
    document.querySelector('.reviewFilters [aria-pressed="true"]')?.focus({preventScroll:true});
    return;
  }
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
let importedCanvas, replayEvidence;
function currentRelease(stateOverride) {
  const source=stateOverride || state;
  const record = source.release;
  const checks = Object.entries(record.evidence).flatMap(([status, items]) =>
    items.map((text) => ({ status, text })),
  );
  if (replayEvidence?.snapshot === source.report?.snapshot && replayEvidence)
    checks.push({ status: "Failed", text: replayEvidence.text });
  const cards = importedCanvas?.cards || [];
  const texts = (kind) =>
    cards
      .filter((c) => c.kind === kind)
      .map((c) => (c.ai ? "AI suggestion · " : "") + c.text);
  const scope = [
    source.demo ? "Simulation only" : "Local checks and supplied evidence",
    source.report?.snapshot?.slice(0, 12),
    record.canvas,
    importedCanvas?.title,
  ].filter(Boolean);
  const data = PiperFlow.summary(
    state.feature,
    [...new Set([...record.decisions, ...texts("Decision")])],
    [...new Set([...record.questions, ...texts("Question")])],
    [...checks, ...PiperFlow.actionRows(cards, true)],
    scope.join(" · "),
  );
  data.simulation = source.demo;
  data.change = source.rows.find(r => r.feature === source.feature && r.kind === "feature")?.text || source.feature;
  data.repositories = source.repos.map(repo => {
    if (repo.error) return repo.repo + " · comparison unavailable";
    const count = repo.files.length;
    const scope = repo.truncated ? " · diff truncated" : "";
    return repo.repo + " · " + count + (count === 1 ? " changed file" : " changed files") + scope;
  });
  return data;
}
function shipping() {
  const data = currentRelease();
  const headline = data.Failed.length ? "Resolve failed checks" :
    data.Untested.length ? "Finish verification" :
    data.questions.length ? "Resolve open questions" :
    data.Verified.length ? "Review the PR draft" : "Add verification";
  const section = (title, items) =>
    box(
      title,
      items
        .map((t) =>
          row(badge(title === "Decisions" ? "Choice" : "Open"), esc(t)),
        )
        .join("") || empty("None recorded."),
    );
  return (
    '<div class="hero"><div><span class="small">' +
    esc(state.feature) +
    " · LOCAL PR DRAFT</span><h1>" + headline + "</h1><p>" +
    esc(data.change) + " · Nothing is posted to GitHub." +
    "</p></div>" +
    button("Review findings", "Review") +
    "</div>" +
    '<div class="grid"><div>' +
    box("Review first", '<p class="reviewFirst">' + esc(data.next) + '</p>', button("Record a check", "check")) +
    box("Evidence", '<div id="releaseSummary"></div>') +
    box("Repository scope", data.repositories.map(repo => row("", esc(repo))).join("") ||
      empty("No repositories connected."), button("Inspect changes", "Diff")) +
    "</div><div>" +
    section("Decisions", data.decisions) +
    section("Open questions", data.questions) +
    box(
      "Bring in a saved canvas",
      empty(
        "Import decisions, questions and actions for this tab. The journal stays unchanged. Review the feature name before combining evidence.",
      ) +
        '<input type="file" accept=".json" aria-label="Import canvas" id="receiveBoard">' +
        (importedCanvas ? button("Detach canvas", "detach") : ""),
    ) +
    "</div></div>"
  );
}
function mountRelease() {
  if ($("releaseSummary"))
    $("releaseSummary").replaceChildren(PiperFlow.overview(currentRelease(), async()=>currentRelease(await api("/release"))));
  if (!$("receiveBoard")) return;
  $("receiveBoard").onchange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      if (file.size > 1000000) throw Error();
      const data = JSON.parse(await file.text());
      if (
        data.version !== 1 ||
        typeof data.title !== "string" ||
        data.title.length > 160 ||
        !Array.isArray(data.cards) ||
        data.cards.length > 100
      )
        throw Error();
      const ids = new Set();
      for (const c of data.cards) {
        if (
          !c ||
          typeof c.text !== "string" ||
          !c.text.trim() ||
          c.text.length > 850 ||
          typeof c.id !== "string" ||
          ids.has(c.id) ||
          (c.parent !== null && !ids.has(c.parent)) ||
          typeof c.ai !== "boolean" ||
          c.ai !== (c.source === "AI")
        )
          throw Error();
        PiperFlow.readCheck(c.kind, c.result, c.proof);
        ids.add(c.id);
      }
      if (
        !confirm(
          "Combine “" +
            data.title +
            "” with " +
            state.feature +
            " in this tab? This replaces any previous tab import. Only decisions, questions and action checks enter release drafts.",
        )
      )
        return;
      importedCanvas = data;
      render();
    } catch {
      alert(
        "Could not read this canvas. Choose a saved Pied Piper canvas JSON.",
      );
    }
  };
}
function handleFinding(act, id) {
  const finding = state.report?.findings?.find((f) => f.key === id);
  if (act === "detach") {
    importedCanvas = null;
    render();
    return;
  }
  if (act === "think") {
    const context = finding
      ? finding.source + " · " + finding.text
      : find(id)?.text || state.feature;
    PiperFlow.think(context, "Draft a local question", (question) => {
      edit("question");
      $("fields").querySelector('[name="text"]').value = question;
    });
    return;
  }
  if (!finding) return;
  if (act === "recordTest") {
    edit("check");
    $("fields").querySelector('[name="text"]').value =
      finding.source + " · " + finding.text;
    return;
  }
  const dialog = PiperFlow.dialog("Reproduce finding");
  const el = PiperFlow.element,
    record = state.report.cases[finding.case_index];
  dialog.append(el("p", finding.source + " · " + finding.text));
  if (record) {
    const same = sameJson(record.expected, record.observed);
    dialog.append(
      el(
        "strong",
        same
          ? "Recorded comparison passed"
          : "Mismatch reproduced from recorded data",
      ),
      el("pre", JSON.stringify(record, null, 2)),
    );
  }
  dialog.append(
    el(
      "p",
      "Local only. No network requests or code from the profile are executed.",
    ),
  );
  if (state.demo && record) {
    const test = el("button", "Run silent retry", "flowPrimary");
    test.onclick = () => {
      const results = PiperFlow.retryProbe();
      replayEvidence = {
        snapshot: state.report.snapshot,
        text: results[1] + " · simulated retry",
      };
      test.replaceWith(el("pre", results.join("\n\n")));
      dialog.append(
        el(
          "p",
          "This unsafe client policy loses work in the simulation. Check real callers before drawing conclusions.",
        ),
      );
      mountRelease();
    };
    dialog.append(test);
  }
  dialog.showModal();
}
