"use strict";
const triggers = {
  change: "Tracked files change",
  failure: "A check fails",
  stale: "An earlier run needs repeating",
  question: "A question is open",
  overlap: "A teammate claims the same path",
  gap: "Review coverage is missing",
};
const recipes = [
  [
    "API lookout",
    "change",
    "api:*",
    "Trace the changed contract to the first unchanged caller. Which test should we repeat?",
  ],
  [
    "Fresh eyes",
    "stale",
    "",
    "Identify the missing run and explain what changed since the last pass.",
  ],
  [
    "Pair up",
    "overlap",
    "",
    "Draft one question to coordinate with the teammate working on this path.",
  ],
];
function dotsView() {
  const ready = state.dots.filter((d) => d.status === "Ready").length;
  return (
    '<div class="hero journey"><div><span class="small">' +
    esc(state.feature) +
    " / " +
    esc(state.user) +
    "</span><h1>Watches</h1><p>" +
    ready +
    " ready · Local while the desk or watcher runs. Actions stay with you.</p></div>" +
    button("Create watch", "dotNew", "", "primary") +
    "</div>" +
    '<div class="grid dotGrid">' +
    state.dots
      .map((d) =>
        box(
          d.name,
          "<p>" +
            esc(d.goal) +
            "</p><small>" +
            esc(triggers[d.trigger]) +
            " · " +
            esc(d.path || "All tracked paths") +
            "</small>" +
            (d.matches.length
              ? '<p class="dotMatch">' +
                esc(d.matches[0]) +
                (d.count > 1 ? " + " + (d.count - 1) : "") +
                "</p>"
              : "") +
            '<div class="actions">' +
            (d.paused ? "" : button("Check now", "dotRun", d.name)) +
            button("Edit", "dotEdit", d.name) +
            button(
              d.paused ? "Resume watch" : "Pause",
              d.paused ? "dotResume" : "dotPause",
              d.name,
            ) +
            button("Remove", "dotRemove", d.name) +
            "</div>",
          badge(d.status, d.status === "Ready" ? "hot" : "alt"),
        ),
      )
      .join("") +
    "</div>" +
    box(
      "Start with a recipe",
      recipes
        .map(([name, trigger, path, goal], i) =>
          row(
            badge(name),
            esc(goal),
            button("Customize", "dotRecipe", String(i)),
          ),
        )
        .join("") +
        empty(
          "Watches match local signals. Review a prompt before using it in your coding agent. No model runs automatically.",
        ),
    )
  );
}
function dotResult(d) {
  return (
    "<p>" +
    esc(d.status) +
    " · " +
    d.count +
    " matches</p>" +
    d.matches.map((t) => '<p class="dotMatch">' + esc(t) + "</p>").join("") +
    (d.prompt
      ? '<label>Review before sharing<textarea readonly rows="6" id="dotPrompt">' +
        esc(d.prompt) +
        "</textarea></label>" +
        button("Copy prompt", "dotCopy")
      : "")
  );
}
function dotForm(current, editing) {
  const d = current || {};
  const label = (title, body) => "<label>" + title + body + "</label>";
  modal(
    editing ? "Edit watch" : "Create watch",
    label(
      "Name",
      '<input name="name" required maxlength="48" placeholder="API lookout" value="' +
        esc(d.name) +
        '" ' +
        (editing ? "readonly" : "") +
        ">",
    ) +
      label(
        "Watch for",
        '<select name="trigger">' +
          Object.entries(triggers)
            .map(
              ([key, v]) =>
                '<option value="' +
                key +
                '" ' +
                (key === d.trigger ? "selected" : "") +
                ">" +
                esc(v) +
                "</option>",
            )
            .join("") +
          "</select>",
      ) +
      label(
        "Limit to changed paths · optional",
        '<input name="path" maxlength="160" placeholder="api:*.py" value="' +
          esc(d.path) +
          '">',
      ) +
      label(
        "What should Piper help you do?",
        '<input name="goal" required maxlength="400" placeholder="Check whether clients can still retry." value="' +
          esc(d.goal) +
          '">',
      ) +
      "<p>Personal to " +
      esc(state.user) +
      " in " +
      esc(state.feature) +
      ". No shell commands or automatic sends.</p>" +
      button("Preview", "dotPreview") +
      '<div id="dotPreview" aria-live="polite"></div>',
    "Save watch",
  );
  const form = $("editor");
  form.oninput = () => {
    if ($("dotPreview")) $("dotPreview").replaceChildren();
  };
  form.onsubmit = async (e) => {
    e.preventDefault();
    $("submit").disabled = true;
    try {
      await api("/dots", {
        action: editing ? "edit" : "create",
        name: d.name,
        rule: Object.fromEntries(new FormData(form)),
      });
      $("modal").close();
      await refresh();
      go("Dots");
    } catch (err) {
      $("warning").textContent = err.message;
    } finally {
      $("submit").disabled = false;
    }
  };
}
async function dotAction(action, id) {
  const name = id;
  if (action === "dotNew") return dotForm();
  if (action === "dotRecipe") {
    const [name, trigger, path, goal] = recipes[Number(id)];
    return dotForm({ name, trigger, path, goal });
  }
  if (action === "dotEdit")
    return dotForm(
      state.dots.find((d) => d.name === id),
      true,
    );
  if (action === "dotPreview") {
    const out = $("dotPreview"),
      form = $("editor"),
      rule = Object.fromEntries(new FormData(form));
    const result = await api("/dots", { action: "preview", rule });
    if (
      out.isConnected &&
      JSON.stringify(rule) ===
        JSON.stringify(Object.fromEntries(new FormData(form)))
    ) {
      $("warning").textContent = "";
      out.innerHTML = dotResult(result);
    }
    return;
  }
  if (action === "dotCopy") {
    const area = $("dotPrompt");
    try {
      await navigator.clipboard.writeText(area.value);
      $("warning").textContent = "Copied.";
    } catch {
      area.focus();
      area.select();
    }
    return;
  }
  if (action === "dotRun") {
    const d = await api("/dots", { action: "run", name });
    modal(d.name, dotResult(d), d.status === "Ready" ? "Mark seen" : "");
    $("editor").onsubmit = async (e) => {
      e.preventDefault();
      if (d.status !== "Ready") return;
      try {
        await api("/dots", {
          action: "acknowledge",
          name,
          revision: d.revision,
        });
        $("modal").close();
        await refresh();
      } catch (err) {
        $("warning").textContent = err.message;
      }
    };
    return;
  }
  if (
    action === "dotRemove" &&
    !confirm("Remove " + name + " from this feature?")
  )
    return;
  await api("/dots", { action: action.slice(3).toLowerCase(), name });
  await refresh();
}
