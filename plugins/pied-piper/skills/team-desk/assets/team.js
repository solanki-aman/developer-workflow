"use strict";
const groups = {
  Home: ["Brief", "Resume", "Memory", "Replay", "Coach"],
  Spaces: ["Room", "Arena"],
  Review: ["Review", "Diff", "Playground"],
  Incubator: ["Incubator"],
  Ship: ["Ship"],
  Settings: ["Settings", "Dots", "Outcomes"],
};
const pageTitle = (k) =>
  ({
    Brief: "Brief",
    Dots: "Watches",
    Room: "Overview",
    Settings: "Preferences",
    Review: "Findings",
  })[k] || k;
const sectionIcons = {
  Home: "M3 10l9-7 9 7v11h-7v-7h-4v7H3Z",
  Spaces: "M3 4h18v12H9l-6 5ZM7 9h10m-10 3h5",
  Review: "M11 4a7 7 0 1 0 0 14 7 7 0 1 0 0-14M16 16l5 5M8 11l2 2 4-4",
  Incubator: "M9 3h6M10 3v7L4 20h16l-6-10V3M8 14h8",
  Ship: "M12 16V3m-6 6 6-6 6 6M4 15v6h16v-6",
  Settings: "M3 7h7m4 0h7M3 17h12m4 0h2M10 4h4v6h-4zM15 14h4v6h-4z",
};
function navigation() {
  const current = Object.keys(groups).find((k) => groups[k].includes(page));
  const top = Object.entries(groups)
    .map(([k, v]) => `<button type="button" title="${k}" aria-label="${k}" data-act="${v[0]}" class="${k===current?"active":""}"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="${sectionIcons[k]}"/></svg><span>${k}</span></button>`)
    .join("");
  const sub = groups[current];
  return (
    '<div class="topNav">' +
    top +
    "</div>" +
    (sub.length > 1
      ? '<div class="subNav">' +
        sub
          .map((k) => button(pageTitle(k), k, "", k === page ? "selected" : ""))
          .join("") +
        "</div>"
      : "")
  );
}
function sectionHead(title, copy, action = "") {
  return (
    '<div class="bar sectionHead"><div><h1>' +
    esc(title) +
    "</h1><p>" +
    esc(copy) +
    '</p></div><span class="spacer"></span>' +
    action +
    "</div>"
  );
}
function incubator() {
  const { personal, shared, notes } = state.team;
  const tile = (m, local) =>
    box(
      "@" + m.name,
      "<p>" +
        esc(m.instructions) +
        "</p>" +
        (notes[m.name]
          ? '<p class="privateNote">Private note · ' +
            esc(notes[m.name]) +
            "</p>"
          : "") +
        '<div class="actions">' +
        button("Work together", "teamUse", m.name, "primary") +
        button("Memory", "teamNote", m.name) +
        (local
          ? button("Edit", "teamEdit", m.name) +
            button("Export", "teamExport", m.name) +
            button("Remove", "teamRemove", m.name)
          : "") +
        "</div>",
      badge(local ? "Personal · AI" : "Team · AI"),
    );
  return (
    sectionHead(
      "Incubator",
      "Describe who you want beside you. Choose when to bring them into a feature.",
      button("Create teammate", "teamNew", "", "primary"),
    ) +
    '<div class="peopleGrid">' +
    personal.map((m) => tile(m, true)).join("") +
    shared.map((m) => tile(m, false)).join("") +
    (!personal.length && !shared.length
      ? box(
          "Who would you like to work with?",
          '<p>Try a colleague who questions assumptions, explains trade-offs and remembers why you chose an approach.</p><div class="actions">' +
            button("Start with Anton", "teamExample") +
            "</div>",
          badge("Example"),
        )
      : "") +
    "</div>" +
    '<p class="fine">Memory is private to this feature. Only the name and instructions travel with an exported profile. ' +
    (state.demo
      ? "Sample workspace · Profiles stay in the demo."
      : "Team profiles come from your approved Git snapshot.") +
    "</p>"
  );
}
const metrics = {
  review: "Review minutes saved",
  defects: "Defects caught",
  resumes: "Context recoveries",
  onboarding: "Onboarding minutes",
};
function outcomes() {
  const records = state.team.outcomes;
  return (
    sectionHead(
      "Outcomes",
      "Self-reported for " +
        state.feature +
        " · Local estimates, separate from verified checks.",
      button("Log outcome", "teamOutcome", "", "primary"),
    ) +
    '<div class="peopleGrid metricGrid">' +
    Object.entries(metrics)
      .map(([k, label]) => {
        let matches = records.filter((r) => r.metric === k);
        return box(
          label,
          "<h2>" +
            (matches.length
              ? matches.reduce((sum, r) => sum + r.value, 0).toLocaleString()
              : "—") +
            "</h2><p>" +
            matches.length +
            (matches.length === 1 ? " entry</p>" : " entries</p>"),
        );
      })
      .join("") +
    "</div>" +
    box(
      "Evidence",
      records.length
        ? records
            .slice()
            .reverse()
            .map((r) =>
              row(
                badge(r.date),
                esc(metrics[r.metric] + " · " + r.value + " — " + r.evidence),
              ),
            )
            .join("")
        : "<p>Record a comparison or a link to a finding. Empty metrics have no observations yet.</p>",
      records.length ? button("Undo latest", "teamUndo") : "",
    )
  );
}
function preferences() {
  const { context: c, digest } = state.team;
  const list = (lines) => lines.map((t) => "<p>" + esc(t) + "</p>").join("");
  return (
    sectionHead(
      "Settings",
      "Manage your local preferences and the team guidance Piper uses.",
    ) +
    '<div class="peopleGrid">' +
    box(
      c.team || "Team setup",
      digest
        ? "<p>Approved snapshot · " +
            esc(digest.slice(0, 12)) +
            "</p>" +
            list([...c.required, ...c.guidance, ...c.repositories]) +
            '<div class="actions">' +
            button("View guidance", "teamContext") +
            button("Disconnect", "teamDisconnect") +
            "</div>"
        : '<p>Preview your team’s Git configuration from a trusted checkout. Review it before applying.</p><div class="actions">' +
            button("Setup instructions", "teamSetup") +
            "</div>",
    ) +
    box(
      "How Piper works with you",
      list([
        c.preferences.style || "Default writing style",
        c.preferences.coaching || "Default coaching",
      ]) +
        '<div class="actions">' +
        button("Edit preferences", "teamPrefs") +
        "</div>",
    ) +
    box(
      "Local data",
      "<p>Your ordinary journal, notes and outcomes live in local SQLite. Secure Spaces use separate storage. No profile runs in the background.</p>",
    ) +
    "</div>"
  );
}
async function teamAction(act, id) {
  if (act === "teamSpace") {
    const popup = window.open("about:blank", "_blank");
    if (!popup) throw Error("Allow the local Space to open in a new tab.");
    popup.opener = null;
    try {
      popup.location.replace((await api("/space", {})).url);
    } catch (err) {
      popup.close();
      throw err;
    }
    return;
  }
  const t = state.team,
    m = [...t.personal, ...t.shared].find((x) => x.name === id);
  const input = (label, name, v = "", max = 160, optional = false) =>
    "<label>" +
    label +
    '<input name="' +
    name +
    '" maxlength="' +
    max +
    '" value="' +
    esc(v) +
    '" ' +
    (optional ? "" : "required") +
    "></label>";
  const note = (v) =>
    "<label>Private memory for " +
    esc(state.feature) +
    '<textarea name="note" maxlength="1000" rows="4">' +
    esc(v) +
    "</textarea></label><p>Clear this field to forget. Never included in exports or shared Space requests.</p>";
  const save = async (data) => {
    await api("/team", data);
    $("modal").close();
    await refresh();
  };
  const form = (title, body, submit, build) => {
    modal(title, body, submit);
    $("editor").onsubmit = (e) => {
      e.preventDefault();
      if (build)
        save(build(Object.fromEntries(new FormData(e.target)))).catch(
          (err) => ($("warning").textContent = err.message),
        );
    };
  };
  if (["teamNew", "teamEdit", "teamExample"].includes(act)) {
    const seed = act === "teamExample";
    form(
      m ? "Edit teammate" : "Create teammate",
      (m
        ? "<p>@" + esc(id) + "</p>"
        : input("Name for @mentions", "name", seed ? "Anton" : "", 28)) +
        '<label>How should they work with you?<textarea name="instructions" required maxlength="1000" rows="5" placeholder="Describe their perspective, expertise and communication style.">' +
        esc(
          m?.instructions ||
            (seed
              ? "Think like a principal engineer. Ask me to defend the simplest approach. Look for evidence that would change my mind. Be direct and kind."
              : ""),
        ) +
        "</textarea></label><p>Use a single paragraph. Keep private details in Memory.</p>",
      "Save teammate",
      (v) => ({
        action: "save",
        edit: !!m,
        member: { name: id || v.name, instructions: v.instructions },
      }),
    );
  } else if (act === "teamNote")
    form("Memory · @" + id, note(t.notes[id]), "Save memory", (v) => ({
      action: "note",
      name: id,
      ...v,
    }));
  else if (act === "teamRemove" || act === "teamDisconnect") {
    form(
      m ? "Remove @" + id : "Disconnect team",
      "<p>Stop using this profile or team snapshot. Private feature notes remain on this device. Clear them in Memory first if needed.</p>",
      "Confirm",
      () => ({ action: m ? "remove" : "disconnect", name: id }),
    );
  } else if (act === "teamExport") {
    form(
      "Share @" + id,
      "<p>Review the instructions for private details. Add this object to the incubator list in piper.json through a team PR.</p><pre>" +
        esc(JSON.stringify(m, null, 2)) +
        "</pre>" +
        button("Download profile", "teamDownload", id),
    );
  } else if (act === "teamDownload")
    PiperFlow.download(JSON.stringify(m, null, 2), id + ".json");
  else if (act === "teamUse") {
    const brief = [
      m.instructions,
      "Feature: " + state.feature,
      "Current priority: " + state.story.next,
      t.notes[id] ? "Private memory: " + t.notes[id] : "",
    ]
      .filter(Boolean)
      .join("\n");
    form(
      "Work with @" + id,
      '<p>Review this private brief before pasting into your approved coding assistant.</p><textarea id="personBrief" rows="7">' +
        esc(brief) +
        "</textarea>" +
        button("Copy brief", "teamCopy") +
        (state.demo
          ? "<p>Open a real feature to invite a saved teammate.</p>"
          : "<h3>Invite to a Space</h3><p>Ask your coding assistant to run this from the plugin scripts folder. Substitute an approved local model. Anyone in this Space can mention @" +
            esc(id) +
            ". The host sends its instructions, recent conversation and cards to that model.</p><pre>python3 -I lab.py canvas --space --feature " +
            esc(
              /^[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}$/.test(state.feature)
                ? state.feature
                : "FEATURE",
            ) +
            " --model MODEL --teammate " +
            esc(id) +
            "</pre><p>Use the same --home and --user as Team Desk. Secure Spaces cannot invite AI.</p>"),
    );
  } else if (act === "teamCopy") {
    await navigator.clipboard.writeText($("personBrief").value);
    $("warning").textContent = "Copied";
  } else if (act === "teamPrefs")
    form(
      "Personal preferences",
      input("Writing style", "style", t.prefs.style, 160, true) +
        input("Coaching", "coaching", t.prefs.coaching, 160, true),
      "Save preferences",
      (v) => ({ action: "preferences", ...v }),
    );
  else if (act === "teamOutcome")
    form(
      "Log outcome",
      '<label>Measure<select name="metric">' +
        Object.entries(metrics)
          .map(([k, v]) => '<option value="' + k + '">' + v + "</option>")
          .join("") +
        '</select></label><label>Amount<input required name="value" type="number" min="1" max="100000"></label>' +
        input("Evidence or baseline", "evidence", "", 400),
      "Save outcome",
      (v) => ({ action: "outcome", ...v, value: Number(v.value) }),
    );
  else if (act === "teamUndo")
    form(
      "Undo latest entry",
      "<p>Remove the latest self-reported outcome for this feature?</p>",
      "Remove entry",
      () => ({ action: "undo" }),
    );
  else if (act === "teamContext")
    form(
      "Effective guidance",
      "<pre>" + esc(JSON.stringify(t.context, null, 2)) + "</pre>",
    );
  else if (act === "teamSetup")
    form(
      "Team setup",
      "<p>Ask Piper to preview your trusted local team checkout. Run from the installed scripts directory.</p><pre>python3 -I desk.py --setup /path/to/piper-config</pre><p>Review the result. Repeat with --approve and the exact digest. Include --project /path/to/repo for project defaults in both commands. Reopen your ordinary Desk using the same user and home. The sample workspace stays separate.</p>",
    );
}
