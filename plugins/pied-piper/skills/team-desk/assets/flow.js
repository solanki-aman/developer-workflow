"use strict";
const PiperFlow = (() => {
  const groups = ["Verified", "Failed", "Untested"];
  function element(tag, text, name) {
    const node = document.createElement(tag);
    node.textContent = text;
    if (name) node.className = name;
    return node;
  }
  function download(text, filename) {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(
      new Blob([text], {
        type: filename.endsWith(".json") ? "application/json" : "text/markdown",
      }),
    );
    link.download = filename;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 10000);
  }
  function dialog(title) {
    const panel = element("dialog", "", "flowDialog");
    panel.setAttribute("aria-label", title);
    const bar = element("div", "", "flowBar");
    const close = element("button", "Close");
    close.type = "button";
    close.onclick = () => panel.close();
    bar.append(element("h2", title), close);
    panel.append(bar);
    document.body.append(panel);
    panel.addEventListener("close", () => panel.remove(), { once: true });
    return panel;
  }
  function think(context, label, accept) {
    const panel = dialog("Think Aloud");
    const notes = element("textarea", "");
    notes.id = "privateNotes";
    notes.setAttribute("aria-label", "Private notes");
    notes.placeholder = "Talk through the failure in your own words…";
    notes.autocomplete = "off";
    notes.spellcheck = false;
    const handoff = element("textarea", "");
    handoff.id = "handoffQuestion";
    handoff.maxLength = 750;
    handoff.setAttribute("aria-label", "Question to carry forward");
    handoff.placeholder = "Write just the question you want to carry forward.";
    const send = element("button", label, "flowPrimary");
    send.disabled = true;
    handoff.oninput = () => (send.disabled = !handoff.value.trim());
    send.onclick = () => {
      if (!handoff.value.trim()) return;
      const question = handoff.value.trim();
      panel.close();
      accept(question);
    };
    panel.addEventListener("close", () => {
      notes.value = "";
      handoff.value = "";
    });
    panel.append(
      element("p", context),
      element("strong", "Private scratchpad"),
      notes,
      element(
        "p",
        "Only in this dialog. Closing clears these notes. Nothing goes to Piper, the journal or the team.",
      ),
      element("strong", "Separate handoff"),
      handoff,
      send,
    );
    panel.showModal();
    notes.focus();
  }
  function status(result) {
    return result === "pass"
      ? "Verified"
      : result === "fail"
        ? "Failed"
        : "Untested";
  }
  function actionRows(cards, requireReceipt = false) {
    return cards
      .filter((c) => c.kind === "Action")
      .map((c) => {
        const parent = cards.find((p) => p.id === c.parent);
        return {
          status: requireReceipt && c.result === "pass" ? "Untested" : status(c.result),
          text:
            (requireReceipt && c.result === "pass" ? "Reported pass · " : "") +
            (c.ai ? "AI suggestion · " : "") +
            c.text +
            (c.proof ? " — " + c.proof : "") +
            (parent ? " · For " + parent.text : ""),
        };
      });
  }
  function summary(title, decisions, questions, checks, scope) {
    const data = { title, decisions, questions, scope };
    for (const key of groups)
      data[key] = [
        ...new Set(checks.filter((c) => c.status === key).map((c) => c.text)),
      ];
    const latest = decisions.at(-1);
    const blockers = [...data.Failed, ...data.Untested, ...questions];
    data.headline = latest || title;
    data.next =
      blockers[0] || (data.Verified.length
        ? "Confirm rollout and sign-off with the feature owner."
        : "Run a check against the current revision.");
    data.conclusion = data.Failed.length
      ? "Resolve failed checks before rollout."
      : blockers.length
        ? "Validation is still open."
        : data.Verified.length
          ? "Recorded checks passed. Confirm the release scope."
          : "No verification has been recorded.";
    return data;
  }
  function groupTitle(data, key) {
    return data.simulation && key === "Verified" ? "Simulated pass" : key;
  }
  function markdown(d, brief = false) {
    const clean = (value) =>
      String(value)
        .replace(/\s+/g, " ")
        .trim()
        .replace(/[\\`*_{}[\]()<>~|#!&]/g, "\\$&");
    const list = (title, items) =>
      "## " +
      title +
      "\n\n" +
      (items.length
        ? items.map((s) => "- " + clean(s)).join("\n")
        : "None recorded.");
    const blocks = [
      "# " +
        (brief ? "Leadership brief · " : d.change ? "Draft PR · " : "Feature review · ") +
        clean(d.title),
      clean(d.scope),
      clean(d.simulation ? "Simulation only. Verify the behavior in the actual repositories." : d.conclusion),
    ];
    if (brief)
      blocks.push(
        "## Decision\n\n" + clean(d.headline),
        "## Next step\n\n" + clean(d.next),
      );
    else {
      if (d.change) {
        blocks.push("## Summary\n\n" + clean(d.change),
          list("Repository scope", d.repositories),
          "## Review first\n\n" + clean(d.next));
      }
      blocks.push(list("Decisions", d.decisions));
    }
    for (const key of groups) {
      const items = d[key];
      blocks.push(
        list(
          groupTitle(d, key) + (brief ? " (" + items.length + ")" : ""),
          brief ? items.slice(0, 2) : items,
        ),
      );
    }
    blocks.push(
      list("Open questions", brief ? d.questions.slice(0, 2) : d.questions),
    );
    if (brief)
      blocks.push(
        "Selected highlights only. See the feature review for the full record.",
      );
    if (!brief && d.change) blocks.push(
      "## Before publishing\n\n" +
      "- [ ] Describe the implementation and any unchanged callers affected.\n" +
      "- [ ] Attach screenshots for UI changes or explain why they do not apply.\n" +
      "- [ ] Include the sequence diagram and sanitized request and response for API changes.\n" +
      "- [ ] Identify the rollout order, rollback trigger and owner."
    );
    return blocks.join("\n\n") + "\n";
  }
  function overview(data, refreshRelease) {
    const root = element("section", "", "flowSummary");
    root.setAttribute("aria-label", "Feature evidence");
    const counts = element("div", "", "flowCounts");
    for (const group of groups) {
      const cell = element("div", "", group.toLowerCase());
      cell.append(
        element("strong", data[group].length),
        element("span", groupTitle(data, group)),
      );
      counts.append(cell);
    }
    root.append(element("p", data.scope, "flowScope"), counts);
    const details = element("details", "");
    details.append(element("summary", "Inspect checks and open questions"));
    for (const [label, rows] of [
      ...groups.map((k) => [k, data[k]]),
      ["Open questions", data.questions],
    ]) {
      if (!rows.length) continue;
      const list = element("ul", "");
      for (const text of rows) list.append(element("li", text));
      details.append(element("strong", label), list);
    }
    root.append(details);
    const brief = element("button", "Leadership brief");
    const pr = element("button", data.change ? "Preview PR draft" : "Review for PR", "flowPrimary");
    for (const btn of [pr, brief])
      btn.onclick = async () => {
        const popup = dialog(btn.textContent);
        const loading = element("p", "Refreshing evidence…");
        loading.setAttribute("role", "status");
        popup.append(loading);
        popup.showModal();
        const render = async () => markdown(refreshRelease ? await refreshRelease() : data, btn === brief);
        let text;
        try {
          text = await render();
        } catch {
          loading.textContent = "Could not refresh evidence. Reconnect and try again.";
          return;
        }
        const save = element("button", "Download Markdown ↓", "flowPrimary");
        save.hidden = typeof config !== "undefined" && !!config.secure;
        const warning = element("p", "");
        warning.setAttribute("role", "alert");
        save.onclick = async () => {
          save.disabled = true;
          try {
            if (text !== await render()) {
              warning.textContent = "Evidence changed. Close this preview and review the updated draft.";
              save.disabled = true;
              return;
            }
            if (!popup.open) return;
            save.disabled = false;
            download(text, btn === brief ? "leadership-brief.md" : data.change ? "pr-draft.md" : "feature-review.md");
          } catch {
            save.disabled = false;
            warning.textContent = "Could not refresh evidence. Check the connection.";
          }
        };
        popup.append(
          element(
            "p",
            "Local draft · Check the evidence and remove sensitive details before sharing.",
          ),
          element("pre", text),
          warning,
          save,
        );
        loading.remove();
      };
    const bar = element("div", "", "flowBar");
    bar.append(pr, brief);
    root.append(bar);
    return root;
  }
  function retryTrace(adopt) {
    let saved=8;
    function request(version) {
      const status = saved === version ? 200 : 412;
      if (status===200) saved++;
      return {version,status,saved};
    }
    return [request(7), request(adopt?saved:7)];
  }
  function retryProbe() {
    return [false,true].map(adopt=>{
      const events=retryTrace(adopt);
      return [(adopt?"Silently adopt the new version":"Repeat the same request"),
        ...events.map(e=>"If-Match "+e.version+" → "+e.status),
        events[1].saved===8?"Title preserved":"Teammate’s title overwritten"].join(" · ");
    });
  }
  function readCheck(kind, result, proof) {
    if (result === undefined && proof === undefined) return {};
    if (
      kind !== "Action" ||
      !["pass", "fail"].includes(result) ||
      typeof proof !== "string" ||
      !proof.trim() ||
      proof.length > 350
    )
      throw Error("Invalid check");
    return { result, proof };
  }
  return {
    readCheck,
    element,
    dialog,
    download,
    think,
    status: result => result === "pass" ? "Reported pass" : status(result),
    actionRows,
    summary,
    markdown,
    overview,
    retryProbe,retryTrace,
  };
})();
