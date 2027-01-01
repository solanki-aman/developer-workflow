"use strict";
const $ = (id) => document.getElementById(id);
const esc = (x) =>
  String(x ?? "").replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
const pages = [
  "Settings","Incubator","Outcomes",
  "Brief",
  "Resume",
  "Dots",
  "Arena",
  "Diff",
  "Review",
  "Playground",
  "Coach",
  "Memory",
  "Replay",
  "Room",
  "Ship",
];
const token = location.hash.slice(1);
const titles = {
  incident: "Link a production incident",
  lesson: "Record a regression fix",
  rejected: "Reject an alternative",
  miss: "Report a miss",
  proposal: "Propose a rule",
  verdict: "Review proposal",
  checkpoint: "Save checkpoint",
  question: "Ask for a decision",
  review: "Request a review",
  check: "Record a check",
  answer: "Resolve request",
  decision: "Record a decision",
  claim: "Claim a file or contract",
  release: "Release a claim",
  activity: "Add a progress caption",
  fork: "Fork this discussion",
  note: "Reply in this fork",
  trial: "Record benchmark results",
  choose: "Choose this result",
  usage: "Record model usage",
  chat: "Local team note",
  say: "Send a human message to the room",
};
const fields = {
  incident: ["text", "evidence"],
  lesson: ["text", "evidence"],
  rejected: ["text", "reason"],
  miss: ["text", "topic", "evidence"],
  proposal: ["text", "reason"],
  verdict: ["outcome", "reason"],
  checkpoint: ["text", "nextStep"],
  question: ["text", "owner"],
  review: ["text", "owner"],
  check: ["text", "status"],
  answer: ["text"],
  decision: ["text", "reason"],
  claim: ["text"],
  release: ["text"],
  activity: ["text"],
  fork: ["text"],
  note: ["text"],
  trial: ["text", "workload", "p95", "tests", "complexity", "reuse"],
  choose: ["reason"],
  usage: ["tokens", "cost", "used", "window"],
  chat: ["text"],
  say: ["text"],
};
const labels = {
  topic: "Topic (performance, contract, tests or your own)",
  evidence: "Reviewer evidence or regression reference",
  nextStep: "Tomorrow’s first step",
  owner: "Assigned to",
  reason: "Why this choice? What would change your mind?",
  workload: "Workload and conditions",
  p95: "p95 latency in milliseconds",
  tests: "Test results",
  complexity: "Complexity",
  reuse: "Existing code reused",
  tokens: "Additional tokens used",
  cost: "Estimated additional USD",
  used: "Current context tokens",
  window: "Context window size",
};
let state,
  signature = "",
  timer;
let page = pages.includes(sessionStorage.getItem("tab"))
  ? sessionStorage.getItem("tab")
  : "Brief";
const button = (label, action, id = "", cls = "") =>
  '<button type="button" class="' +
  cls +
  '" data-act="' +
  esc(action) +
  '" data-id="' +
  esc(id) +
  '">' +
  esc(label) +
  "</button>";
const badge = (s, cls = "") =>
  '<span class="tag ' + cls + '">' + esc(s) + "</span>";
const box = (title, body, extra = "") =>
  '<section class="panel"><div class="bar"><h2>' +
  esc(title) +
  '</h2><span class="spacer"></span>' +
  extra +
  "</div>" +
  body +
  "</section>";
const row = (tag, body, extra = "") =>
  '<div class="row">' +
  tag +
  '<div class="body">' +
  body +
  "</div>" +
  extra +
  "</div>";
const stamp = (e) =>
  esc(e.actor) +
  " · " +
  esc(e.feature) +
  " · " +
  new Date(e.at).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
const find = (id) => state.rows.find((e) => e.id === id);
const active = () => state.rows.filter((e) => e.feature === state.feature);
const stats = (items) =>
  '<div class="stats">' +
  items
    .map(
      ([key, n]) =>
        "<div><strong>" +
        esc(n) +
        "</strong><small>" +
        esc(key) +
        "</small></div>",
    )
    .join("") +
  "</div>";
const empty = (s) => "<p>" + esc(s) + "</p>";
const actions = (names) =>
  '<div class="actions">' +
  names.map((k) => button(titles[k], k)).join("") +
  "</div>";
function describe(e) {
  const parent = find(e.ref);
  return (
    "<strong>" +
    esc(e.text || e.kind) +
    "</strong>" +
    (parent ? "<p>↳ " + esc(parent.text) + "</p>" : "") +
    (e.reason ? "<p>" + esc(e.reason) + "</p>" : "") +
    (e.status ? "<p>" + esc(e.status) + "</p>" : "") +
    "<small>" +
    stamp(e) +
    "</small>"
  );
}
function collisions() {
  return state.collisions
    .map((e) =>
      row(
        badge("Overlap", "hot"),
        "<strong>" +
          esc(e.text) +
          "</strong><p>" +
          esc(e.actor) +
          " · " +
          esc(e.feature) +
          "</p>",
        button("Coordinate", "Room"),
      ),
    )
    .join("");
}
function usage() {
  let entries = active().filter((e) => e.kind === "usage"),
    last = entries.at(-1);
  function total(name, vals, c) {
    if (!vals.length) return "";
    return (
      "<p>" +
      esc(name) +
      "</p>" +
      stats([
        ["tokens", vals.reduce((n, v) => n + v.tokens, 0).toLocaleString()],
        [
          "estimated USD",
          "$" + vals.reduce((n, v) => n + v.cost, 0).toFixed(3),
        ],
        [
          "context",
          c?.window ? Math.round((100 * c.used) / c.window) + "%" : "Unknown",
        ],
      ])
    );
  }
  let local = total("Recorded for this feature", entries, last);
  let chats = state.peer.stats || [],
    remote = total(
      "Shared channel · all chats",
      chats
        .filter((c) => c.usage)
        .map((c) => ({ tokens: c.usage.totalTokens, cost: c.usage.cost })),
      chats[0]?.context,
    );
  return box(
    "Model usage",
    (local + remote || empty("No usage reported yet.")) +
      (remote
        ? empty(
            "Context refers to the first chat. Totals are separate to avoid double counting.",
          )
        : ""),
    button("Log usage", "usage"),
  );
}
function brief() {
  const entries = state.inbox
    .filter((e) => state.mine.includes(e.id))
    .sort(
      (a, b) =>
        Number(state.mine.includes(b.id)) - Number(state.mine.includes(a.id)),
    );
  let list = entries
    .map((e) =>
      row(
        badge(
          e.kind === "check" ? e.status : e.kind,
          e.kind === "check" ? "hot" : "alt",
        ),
        "<strong>" +
          esc(e.text) +
          "</strong><p>" +
          esc(e.feature) +
          " · " +
          esc(e.owner || e.actor) +
          "</p>",
        button(
          e.kind === "check" ? "Update" : "Resolve",
          e.kind === "check" ? "check" : "answer",
          e.id,
        ) +
          (e.kind === "check" && e.feature === state.feature
            ? button("Think aloud", "think", e.id)
            : ""),
      ),
    )
    .join("");
  const recent = active()
    .filter((e) => e.kind === "activity")
    .slice(-3)
    .reverse();
  let feed =
    (state.peer.caption ? row(badge("Room"), esc(state.peer.caption)) : "") +
    recent.map((e) => row(badge("Update"), describe(e))).join("");
  return (
    '<div class="hero"><div><span class="small">' + esc(state.feature) + '</span><h1>' +
    esc(active()[0].text) + '</h1><p>'+esc(state.next[0])+'</p></div>' +
    button("Next step →",state.next[1]) +
    "</div>" +
    '<div class="grid"><div>' +
    box(
      "Needs you",
      row(
        badge("Resume"),
        esc(
          state.story.updates.length +
            " updates · " +
            state.story.changed.length +
            " changed checkouts",
        ),
        button("Catch me up", "Resume"),
      ) +
        reviewNudge() +
        collisions() +
        list || empty("No open requests."),
      button("Ask a question", "question"),
    ) +
    (state.inbox.some((e) => !state.mine.includes(e.id))
      ? box(
          "Waiting on others",
          state.inbox
            .filter((e) => !state.mine.includes(e.id))
            .map((e) =>
              row(
                badge(e.owner),
                describe(e),
                button("Resolve", "answer", e.id),
              ),
            )
            .join(""),
        )
      : "") +
    box(
      "Activity",
      feed || empty("Progress captions appear here."),
      button("Add update", "activity"),
    ) +
    "</div><div>" +
    box(
      "Working set",
      state.repos
        .map((r) =>
          row(
            badge(r.repo),
            r.error
              ? esc(r.error)
              : esc(
                  r.files.length +
                    (r.files.length === 1
                      ? " changed file · "
                      : " changed files · ") +
                    r.base,
                ),
            button("Diff", "Diff"),
          ),
        )
        .join("") ||
        empty("Launch with --repo ALIAS CHECKOUT BASE to watch a repository."),
      button("Claim", "claim"),
    ) +
    usage() +
    box(
      "Decisions",
      active()
        .filter((e) => ["decision", "choose"].includes(e.kind))
        .slice(-2)
        .reverse()
        .map((e) => row("", describe(e)))
        .join("") || empty("No decisions recorded."),
      button("Replay", "Replay"),
    ) +
    "</div></div>"
  );
}
function arena() {
  const rows = active(),
    forks = rows.filter((e) => e.kind === "fork"),
    trials = rows.filter((e) => e.kind === "trial");
  let warning =
    new Set(trials.map((e) => e.workload)).size > 1
      ? "Workloads differ. Re-run under the same conditions before comparing latency."
      : "Use the same workload for both approaches. Record real measurements and explain your decision.";
  let result = rows.filter((e) => e.kind === "choose").at(-1);
  let cards = forks
    .map((f) => {
      const context = rows
        .slice(0, rows.indexOf(f))
        .filter((e) => ["decision", "choose"].includes(e.kind));
      const notes = rows.filter((e) => e.ref === f.id && e.kind === "note");
      return box(
        f.text,
        "<p>From " +
          esc(find(f.ref).text) +
          "</p>" +
          context.map((e) => row(badge("At fork"), esc(e.text))).join("") +
          notes.map((e) => row(badge(e.actor), esc(e.text))).join("") +
          trials
            .filter((t) => t.ref === f.id)
            .map(
              (t) =>
                '<div class="row"><div class="body"><h3>' +
                esc(t.text) +
                "</h3><small>" +
                esc(t.workload) +
                "</small>" +
                stats([
                  ["p95", t.p95 + " ms"],
                  ["tests", t.tests],
                ]) +
                "<p>Complexity · " +
                esc(t.complexity) +
                "</p><p>Reuse · " +
                esc(t.reuse) +
                "</p></div>" +
                button("Choose", "choose", t.id) +
                "</div>",
            )
            .join("") +
          '<div class="actions">' +
          button("Discuss", "note", f.id) +
          button("Log trial", "trial", f.id) +
          "</div>",
      );
    })
    .join("");
  return (
    sectionHead("Compare approaches", warning,
      button("Fork discussion", "fork", rows[0].id, "primary")) +
    (result ? row(badge("Selected"), describe(result)) : "") +
    '<div class="grid">' +
    (cards ||
      empty("Fork the current discussion into two alternatives to start.")) +
    "</div>"
  );
}
function diff() {
  return (
    sectionHead("Changes across repositories",
      "Tracked files since the merge base. Patches stay local. Untracked files are excluded.",
      '<div class="actions">' + button("Claim a file", "claim") +
      button("Start self-review", "Review", "", "primary") + "</div>") +
    state.repos
      .map((r) =>
        box(
          r.repo,
          r.error
            ? empty(r.error)
            : "<p>Base " +
                esc(r.base) +
                " · " +
                r.files.length +
                " changed files</p>" +
                (r.truncated ? badge("Truncated at 96 KB", "hot") : "") +
                (r.diff
                  ? "<pre>" +
                    r.diff
                      .split("\n")
                      .map(
                        (l) =>
                          '<span class="' +
                          (l.startsWith("+")
                            ? "plus"
                            : l.startsWith("-")
                              ? "minus"
                              : "") +
                          '">' +
                          esc(l) +
                          "</span>",
                      )
                      .join("") +
                    "</pre>"
                  : empty("No tracked changes.")),
        ),
      )
      .join("") +
    (!state.repos.length
      ? empty("Connect a trusted checkout with --repo ALIAS CHECKOUT BASE.")
      : "")
  );
}
const historyKinds = [
  "decision",
  "choose",
  "question",
  "answer",
  "review",
  "trial",
  "check",
  "activity",
  "fork",
];
function history(replay) {
  const rows = state.rows.filter(
    (e) =>
      historyKinds.includes(e.kind) && (!replay || e.feature === state.feature),
  );
  if (!replay) rows.reverse();
  const list = rows
    .map((e) =>
      row(
        badge(e.kind),
        describe(e) +
          (e.kind === "trial"
            ? "<p>" +
              esc(e.workload) +
              " · " +
              e.p95 +
              " ms · " +
              esc(e.tests) +
              "</p>"
            : ""),
        e.feature === state.feature &&
          ["decision", "question", "review"].includes(e.kind)
          ? button("Fork", "fork", e.id)
          : "",
      ),
    )
    .join("");
  return sectionHead(replay ? "Decision history" : "Engineering memory",
    replay ? "Decisions, alternatives and evidence for " + state.feature + ". Conversations and branch notes stay private."
      : "Search local features, repositories, trade-offs and outcomes.",
    button("Record decision", "decision")) +
      '<input id="filter" placeholder="Search decisions, owners or ticket IDs" aria-label="Search history"><div id="history">' +
      (list || empty("No records yet.")) +
      "</div>";
}
function room() {
  const messages = state.peer.messages || [];
  const claims = new Map();
  for (const e of active())
    if (["claim", "release"].includes(e.kind))
      claims.set(e.actor + " " + e.text, e);
  return (
    sectionHead("Feature space",
      state.demo ? "Sample data. Open a local feature to work on a linked canvas."
        : "Cards stay on this device. The chat ends when you stop Team Desk.",
      state.demo ? button("Compare approaches", "Arena") :
        '<div class="actions">' + button("Open local Space", "teamSpace", "", "primary") +
        button("AI teammates", "Incubator") + "</div>") +
    box(
      "Team notes",
      empty(
        "Local notes stay on this machine. Shared messages go to the selected channel without invoking an agent. Channel history can be read by agents later.",
      ) +
        '<div class="actions">' +
        button("Local note", "chat") +
        (state.peer.status === "Live"
          ? button("Send to the room", "say")
          : "") +
        "</div>",
    ) +
    '<div class="grid"><div>' +
    box(
      "Local notes",
      active()
        .filter((e) => e.kind === "chat")
        .reverse()
        .map((e) => row(badge(e.actor), esc(e.text)))
        .join("") || empty("No local notes."),
    ) +
    box(
      "Room · " + (state.peer.channel || "Disconnected"),
      messages
        .slice()
        .reverse()
        .map((e) => row(badge(e.actor), esc(e.text)))
        .join("") ||
        empty(
          "No human messages. Start with --channel CHANNEL_ID to follow a room.",
        ),
    ) +
    "</div><div>" +
    box(
      "Working on",
      collisions() +
        [...claims.values()]
          .filter((e) => e.kind === "claim")
          .map((e) =>
            row(
              badge(e.actor),
              esc(e.text),
              e.actor === state.user ? button("Release", "release", e.id) : "",
            ),
          )
          .join("") +
        actions(["claim", "release"]) +
        empty(
          "For team visibility, send /claim api:save.py or /release api:save.py to the room. Local claims stay local.",
        ),
    ) +
    "</div></div>"
  );
}
function render() {
  let filter = $("filter")?.value || "";
  const old = [...document.querySelectorAll("pre")].map((el) => [
    el.scrollTop,
    el.scrollLeft,
  ]);
  $("mode").textContent = state.demo
    ? "Sample data"
    : state.peer.channel
      ? "Room · " + state.peer.status
      : "Local only";
  $("nav").innerHTML = navigation();
  document.body.dataset.page = page;
  document.title = pageTitle(page) + " · " + state.feature + " · Pied Piper";
  $("nav").querySelector(".stageActive")?.setAttribute("aria-current", "step");
  $("nav").querySelectorAll(".active,.selected").forEach(el=>{
    el.setAttribute("aria-current","page");
    const bar=el.parentElement;
    if(el.offsetLeft + el.offsetWidth > bar.clientWidth) bar.scrollLeft=el.offsetLeft-bar.clientWidth/2;
  });
  $("content").innerHTML = {
    Settings:preferences,Incubator:incubator,Outcomes:outcomes,
    Brief: brief,
    Resume: catchUp,
    Dots: dotsView,
    Review: reviewLab,
    Playground: playground,
    Coach: coach,
    Arena: arena,
    Diff: diff,
    Memory: () => history(false),
    Replay: () => history(true),
    Room: room,
    Ship: shipping,
  }[page]();
  mountRelease();
  mountJourney();
  if ($("filter")) {
    $("filter").oninput = () => {
      for (let el of document.querySelectorAll("#history .row"))
        el.hidden = !el.textContent
          .toLowerCase()
          .includes($("filter").value.toLowerCase());
    };
    $("filter").value = filter;
    $("filter").oninput();
  }
  document.querySelectorAll("pre").forEach((el, i) => {
    if (old[i]) el.scrollTo(old[i][1], old[i][0]);
  });
}
async function api(path, body) {
  const res = await fetch(path, {
    method: body ? "POST" : "GET",
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type": "application/json",
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json();
  if (!res.ok)
    throw Error(
      data.error || "Reopen the private desk URL from your terminal.",
    );
  return data;
}
let seq = 0;
async function refresh() {
  clearTimeout(timer);
  const request = ++seq;
  try {
    const data = await api("/state");
    if (request !== seq) return;
    $("error").textContent = "";
    let next = JSON.stringify(data);
    if (
      signature !== next &&
      !["filter", "fixtureRequest", "version", "policy"].includes(
        document.activeElement?.id,
      )
    ) {
      state = data;
      const focused = document.activeElement;
      const restore = focused?.closest("main") && focused.dataset.act
        ? [focused.dataset.act, focused.dataset.id] : null;
      render();
      signature = next;
      if (restore) {
        const button = [...document.querySelectorAll("main [data-act]")].find(
          el => el.dataset.act === restore[0] && el.dataset.id === restore[1]
        );
        button?.focus({ preventScroll: true });
      }
    }
  } catch (e) {
    $("error").textContent =
      "Desk disconnected. Last view may be stale. " + e.message;
  } finally {
    if (request === seq) timer = setTimeout(refresh, 2000);
  }
}
function modal(title, content, submit) {
  $("heading").textContent = title;
  $("fields").innerHTML = content;
  $("warning").textContent = "";
  $("submit").hidden = !submit;
  $("submit").textContent = submit || "";
  if (!$("modal").open) $("modal").showModal();
  $("fields").querySelector("input,textarea,select,button")?.focus();
}
function palette(addOnly = false) {
  let commands = Object.keys(fields)
    .filter(
      (k) =>
        ![
          "incident",
          "lesson",
          "answer",
          "choose",
          "trial",
          "note",
          "say",
          "verdict",
        ].includes(k),
    )
    .map((k) => [titles[k], k, k === "fork" ? active()[0].id : ""]);
  if (!addOnly)
    commands = [
      ...pages.map((k) => [k==="Dots"?"Watches":k, k]),
      ...commands,
      ...state.inbox.map((e) => [
        e.feature + " · " + e.text,
        e.kind === "check" ? "check" : "answer",
        e.id,
      ]),
    ];
  modal(
    addOnly ? "Record an update" : "Jump to a view or action",
    '<input id="query" placeholder="Type to filter" aria-label="Filter commands"><span role="status" id="commandHint"></span><div id="results"></div>',
  );
  const search = () => {
    $("commandHint").textContent="";
    $("results").innerHTML = commands
      .filter(([n]) => n.toLowerCase().includes($("query").value.toLowerCase()))
      .map((args) => button(...args))
      .join("");
  };
  $("query").oninput = search;
  $("query").onkeydown = (e)=>{
    if(!["ArrowUp","ArrowDown"].includes(e.key))return;
    e.preventDefault();
    const matches=[...$("results").children];
    if (!matches.length) return;
    const i=matches.findIndex(b=>b.classList.contains("cursor"));
    const next=e.key==="ArrowDown"?i+1:i<=0?matches.length-1:i-1;
    matches.forEach((b,j)=>b.classList.toggle("cursor",j===next%matches.length));
    const item=matches[next%matches.length];
    $("commandHint").textContent=item.textContent;
    item.scrollIntoView({block:"nearest"});
  };
  search();
  $("editor").onsubmit = (e) => {
    e.preventDefault();
    ($("results").querySelector(".cursor")||$("results").querySelector("button"))?.click();
  };
}
function edit(kind, id) {
  const parent = find(id) || state.story.events.find((e) => e.id === id);
  let prefix = parent
    ? "<p>" + esc(parent.feature) + " · " + esc(parent.text) + "</p>"
    : "";
  if (kind === "check") prefix += empty("Manual passes are reports. Run a trusted command with --verify for revision-specific evidence.");
  if (kind === "say")
    prefix = empty(
      "Destination · " +
        state.peer.channel +
        ". Shared with this channel. No agent invocation.",
    );
  let form = fields[kind]
    .map((k) => {
      let label =
        k === "text"
          ? {
              claim: "repo:path or contract:name",
              release: "repo:path or contract:name",
              check: "Check name",
              fork: "Alternative",
              trial: "Result name",
              answer: "Answer and rationale",
            }[kind] || "Summary"
          : labels[k] || k;
      let value =
        k === "owner"
          ? state.user
          : k === "text" && ["release", "check", "trial"].includes(kind)
            ? parent?.text
            : "";
      return (
        "<label>" +
        esc(label) +
        (k === "outcome"
          ? '<select name="outcome" required><option value="">Choose a verdict</option><option>approved</option><option>declined</option></select>'
          : k === "status"
            ? '<select name="status"><option>pending</option><option>pass</option><option>fail</option></select>'
            : ["text", "reason"].includes(k)
              ? '<textarea required maxlength="1500" name="' +
                k +
                '">' +
                esc(value) +
                "</textarea>"
              : '<input required name="' +
                k +
                '" value="' +
                esc(value) +
                '" ' +
                (["p95", "tokens", "cost", "window", "used"].includes(k)
                  ? 'type="number" min="0" step="any"'
                  : "") +
                ">") +
        "</label>"
      );
    })
    .join("");
  modal(
    titles[kind],
    prefix + form,
    kind === "say" ? "Send to the room" : "Save locally",
  );
  $("editor").onsubmit = async (e) => {
    e.preventDefault();
    if ($("submit").disabled) return;
    const fd = Object.fromEntries(new FormData($("editor")));
    const item = {
      ...fd,
      kind,
      feature: parent?.feature || state.feature,
      ref: id,
    };
    $("submit").disabled = true;
    try {
      if (kind === "say")
        await api("/say", { text: fd.text, channel: state.peer.channel });
      else await api("/record", item);
      $("modal").close();
      if (kind === "fork") go("Arena");
      await refresh();
    } catch (e) {
      $("warning").textContent = e.message;
    } finally {
      $("submit").disabled = false;
    }
  };
}
function setSidebar(folded) {
  document.body.classList.toggle("folded",folded);
  $("fold").setAttribute("aria-expanded",String(!folded));
}
try { setSidebar(localStorage.getItem("piper.folded")==="true"); } catch {}
$("fold").onclick=()=>{
  setSidebar(!document.body.classList.contains("folded"));
  try {localStorage.setItem("piper.folded",String(document.body.classList.contains("folded")));} catch {}
};
function go(name) {
  if (page !== name) labState.roast = false;
  if (page !== name && $("filter")) $("filter").value = "";
  page = name;
  sessionStorage.setItem("tab", page);
  render();
  const target = $("content").querySelector("h1") || $("content");
  target.tabIndex = -1;
  target.focus({ preventScroll: true });
  PiperMotion.enter($("content"));
  window.scrollTo(0, 0);
}
document.addEventListener("click", (e) => {
  const el = e.target.closest("[data-act]");
  if (!el || !state) return;
  const { act, id } = el.dataset;
  if (pages.includes(act)) {
    $("modal").close();
    go(act);
  } else if(act.startsWith("team")) {teamAction(act,id).catch(e=>$($("modal").open?"warning":"error").textContent=e.message);
  } else if (act.startsWith("dot")) {
    dotAction(act,id).catch(e => { $($("modal").open?"warning":"error").textContent=e.message });
  } else if (fields[act]) edit(act, id);
  else if (
    [
      "chapter",
      "latestEvent",
      "focusPath",
      "practiceResult",
      "shareCard",
      "ponder",
      "redTeam",
      "challengePath",
    ].includes(act)
  )
    journeyAction(act, id).catch((e) => ($("error").textContent = e.message));
  else customAction(act, id);
});
$("cancel").onclick = () => $("modal").close();
$("search").onclick = () => state && palette();
$("add").onclick = () => state && palette(true);
document.addEventListener("keydown", (e) => {
  if (state && (e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    if (!document.querySelector(".flowDialog[open]")) palette();
  }
});
refresh();
