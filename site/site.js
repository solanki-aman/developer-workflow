const $ = (id) => document.getElementById(id);
const repo = "https://github.com/solanki-aman/developer-workflow";
function button(parent, label, action) {
  const el = document.createElement("button");
  el.textContent = label;
  el.onclick = action;
  $(parent).append(el);
  return el;
}
// Polygon geometry adapted from EvilCharts b-isometric-bar-chart.tsx (evilcharts-MIT.txt).
function latencyChart() {
  const DX = 9,
    DY = 5,
    DIRECTION = "right";
  function bar(bx, bh, label, front, side, top, index) {
    const by = 181 - bh,
      bw = 84;

    const dx = DIRECTION === "left" ? -DX : DX;
    const sideX = DIRECTION === "left" ? bx : bx + bw;
    const topPoints = `${bx},${by} ${bx + bw},${by} ${bx + bw + dx},${by - DY} ${bx + dx},${by - DY}`;
    const sidePoints = `${sideX},${by} ${sideX + dx},${by - DY} ${sideX + dx},${by + bh - DY} ${sideX},${by + bh}`;

    return `<g stroke="#455e76" stroke-width="1.6" stroke-linejoin="round" class="iso" style="animation-delay:${index * 0.08}s">
 <rect x="${bx}" y="${by}" width="${bw}" height="${bh}" fill="${front}"/>
 <polygon points="${topPoints}" fill="${top}"/><polygon points="${sidePoints}" fill="${side}"/></g>
 <g text-anchor="middle" fill="var(--ink)" font-size="18" font-weight="700"><text x="${bx + 52}" y="${by - 20}">${bh} ms</text><text x="${bx + 52}" y="210">${label}</text></g>`;
  }
  return `<svg viewBox="0 0 400 225" role="img" aria-label="Before 82 ms. After 134 ms.">
 <path stroke="var(--line)" stroke-dasharray="4 5" d="M10 61H390M10 101H390M10 141H390M10 181H390"/>
 ${bar(58, 82, "Before", "#8aa6bc", "#59738c", "#c8d6e1", 0)}${bar(237, 134, "After", "#30977f", "#126451", "#74c3b2", 1)}</svg>`;
}
const findings = [
  [
    "Stale draft accepted",
    "The sample trace shows 200 instead of 412. A stale save can replace a newer edit.",
  ],
  [
    "Check retry behavior",
    "An earlier incident involved a retry. Check whether this revision keeps the original version after rejection.",
  ],
  [
    "Preserve the local draft",
    "Verify that the dashboard offers a comparison before replacing the user’s text.",
  ],
  [
    "Missing checkout · unchanged caller",
    "No agent checkout supplied. Provide its revision and inspect tools.py before ruling out a silent retry.",
  ],
];
const examples = repo + "/tree/main/examples/";
const skills = repo + "/tree/main/plugins/pied-piper/skills/";
const desk = skills + "team-desk/";
const tour = {
  brainstorm: [
    [
      "Canvas",
      "Choose how Leo gets his work back.",
      "The API rejected an outdated draft. Retrying could erase a newer title. Choose a branch to see it travel through the timeline and the sample pull request.",
      "Use Pied Piper to open a canvas. Branch from “What if someone else saved first?” Compare an inline warning with saving a separate copy. Ask me to choose and record why.",
      "recovery.webp",
      "Two-tab saves with branches for an inline warning and a separate copy",
      "Open canvas",
      "canvas.html",
    ],
    [
      "Think Aloud",
      "Explain the bug in private.",
      "Open Think aloud in Space or directly from a failed check in Team Desk. Work through it privately. Write a separate question when you’re ready to involve someone else.",
      "Use Pied Piper for a private self-review. My question is “Can a retry erase a teammate’s edit?” Show me the smallest failing example. Do not post anything.",
      "think-aloud.png",
      "Private Think Aloud in Claude Code",
      "See what leaves the scratchpad",
      examples + "workspace",
    ],
    [
      "Debate a ticket",
      "Defend the opposite choice.",
      "Override a Jira assumption and explain your reasoning. Piper can ask you to defend the other side, look for an existing solution and record the tradeoff. Your ticket stays unchanged.",
      "Use Pied Piper to challenge this ticket. It asks for automatic retries. Hear my reasoning first, then have me argue for the opposite approach. Find an existing conflict handler before suggesting new code.",
      "debate.png",
      "A developer responding to a challenge in Debate",
      "Read the decision",
      examples + "conflict#decision",
    ],
    [
      "Design handoff",
      "Can the API support this screen?",
      "A side-by-side comparison needs the saved text. This rejection only returns a version number. Give design the response, reusable components, event order and open questions in Markdown and JSON.",
      "Use Pied Piper to prepare a design handoff. Trace the save response, find reusable components and show which recovery states need another API call. Leave the UX decision open.",
      "canvas.png",
      "A handoff opened on the canvas with API and component cards",
      "Read a sample design handoff",
      examples + "handoff",
    ],
    [
      "UX research",
      "What would someone click first?",
      "Compare an inline warning with a separate copy. Run a first-action study with consenting participants. Review the choices, time, confidence and uncertainty before picking a design.",
      "Use Pied Piper to draft a first-action study for recovering a rejected save. Compare “Keep as draft” and “Save a copy”. Keep the success criteria separate from the participant instructions.",
      "study.png",
      "First-action study for a rejected save",
      "Try the study with your team",
      examples + "research#test-a-first-action",
    ],
  ],
  team: [
    [
      "Channels",
      "Try a save in two tabs.",
      "Save Maya’s title, then Leo’s. Compare both versions and keep a copy. Test a silent retry to see which edit gets lost. Pin the fix as a decision and attach a follow-up check.",
      "Start a Pied Piper Space for the save conflict. Help me invite a teammate and put the API question on our shared canvas. Explain who can see each channel.",
      "space.webp",
      "Scripted Space with the team discussing a rejected save beside the running example",
      "Open the interactive sample",
      "canvas.html?space=demo",
    ],
    [
      "Secure Space",
      "Send one decision across time zones.",
      "Pair two devices, compare a code and send only the cards you choose in an encrypted file. If both teammates edit a decision, review both versions. An approved private route also lets you share the full canvas and new messages live.",
      "Help me start an offline secure Space. Ask for my Jira ticket key or feature name first. Show me how to pair one teammate and share a selected card. Keep my chat local and leave live networking off.",
      "secure.webp",
      "Two test devices connected over loopback with Maya and Aman discussing a shared decision",
      "Set up a secure Space",
      desk + "secure.md",
    ],
    [
      "Shared canvas",
      "Keep the decision next to the discussion.",
      "Pin decisions, questions and actions from chat. Teammates can preview their local apps and attach test evidence to the same decision. Link a feature ID to sync cards and evidence with the host’s Team Desk. Everyone in a Space can read all channels.",
      "Help me host a Pied Piper Space for a teammate. Explain how to share the private link, pin a reply, open a local preview and save our decisions before stopping.",
      "space-canvas.webp",
      "Channel, conversation and shared canvas shown side by side",
      "Host a live Space",
      repo + "#start-a-space",
    ],
    [
      "Incubator",
      "Choose a second perspective.",
      "Describe a teammate in your own words. Keep a private note per feature or share just the profile through a Git review. Invite a named teammate into an ordinary Space with an approved model.",
      "Help me create an Incubator teammate named Anton. Ask me what assumptions to challenge and how direct to be. Keep my feature notes private.",
      "incubator.webp",
      "Two personal AI teammates in the Incubator",
      "Explore the Incubator",
      desk + "team.md",
    ],
    [
      "Team Pulse",
      "Catch two edits to the same file.",
      "Team Pulse brings recorded work, failing checks and requests for help into one view. See who is touching the save handler and agree on a contract before writing two fixes.",
      "Run the Pied Piper Team Desk demo. Who else is changing the save handler? Show the failing check and draft a question for that teammate. Wait before sending.",
      "pulse.webp",
      "Team Desk showing overlapping work and a failing check for sample Jira ticket JIRA-203",
      "Explore Team Pulse",
      repo + "#what-needs-my-attention",
    ],
    [
      "Git coaching",
      "Practice the decision you keep making.",
      "In a private feature session, Piper can sample your own recent commits in trusted checkouts. If retries keep coming up, expect a harder question. Correct its interpretation, ask for a hint or skip.",
      "Start a private Pied Piper feature session. Look for recurring decisions in my own recent commits. Ask me one question about failure handling and let me answer before you suggest a solution.",
      "retryExample",
      null,
      "Read how coaching works",
      desk + "coaching.md",
    ],
    [
      "Resume",
      "What changed while you were away?",
      "Pick up a checkpoint, see which checkouts changed and read the decisions your teammates pinned. Play the timeline or step through the decisions to see which alternatives the team rejected and why.",
      "Use Pied Piper to resume my last feature. Show changes since my last visit, tell me which evidence is missing, and ask one question before we continue.",
      "resume.webp",
      "Team Desk showing the latest decisions and the next check",
      "Try Resume",
      repo + "#resume-a-feature",
    ],
  ],
  understand: [
    ["Resume","What changed since yesterday?","Step through the ticket, the failed retry and your decision. The last event shows the test a reviewer should ask for.","Resume this feature with Pied Piper. Show the last decision, changed repositories and the next check.", "resume.webp","A feature checkpoint and the next check","Explore feature history",desk+"journey.md"],
    ["Watches","Choose what deserves a second look.","Watch a path, a failing check or a missing review. Local rules prepare a question while the watcher runs. You decide when to investigate.","Preview a watch for API changes and help me identify the first unchanged caller.", "dots.webp","Personal watches with local evidence","Set up a watch",desk+"dots.md"],
    ["Outcomes","Measure what mattered.","Record review minutes saved against a baseline, defects caught, context recoveries and onboarding time. These private, self-reported observations stay separate from test results.","Help me log an outcome for this feature. Ask for the baseline and evidence first.", "outcomes.webp","Sample outcome records with supporting evidence","Read the measurement guide",desk+"team.md"],
  ],
  review: [
    [
      "Cross-repo review",
      "Follow the change beyond the diff.",
      "Give Piper the checkouts and a comparison base for each. Select a file to see a finding, a question or a missing checkout. This example maps four repos. The agent’s retry behavior is still unknown.",
      "Use Pied Piper to review the save change privately across my API, client, UI and agent repos. Confirm the comparison bases, trace unchanged callers and list missing checkouts separately from verified findings.",
      "mapExample",
      null,
      "See the review evidence",
      "review.webp",
    ],
    [
      "Impact explorer",
      "Trace a change from API to screen.",
      "Select a changed file, follow its mapped consumers and check which repositories are missing. Ask your coding agent to challenge the path from architecture, performance, reliability and UX perspectives.",
      "Open the Pied Piper Team Desk demo. Under Resume, show Impact. Trace the changed save handler through the editor and dashboard, then challenge the weakest assumption from four perspectives.",
      "impact.webp",
      "Team Desk showing a save handler connected to two downstream consumers and missing runtime evidence",
      "Explore the workflow",
      repo + "#resume-a-feature",
    ],
    [
      "Contract checks",
      "One letter can break a refresh.",
      "Map the producer and consumer fields once in a trusted profile. Run the check manually or wire it into an optional hook. Try matching the event names here to see exactly what a pass covers.",
      "Run the Pied Piper contract example. Show the producer and consumer JSON pointers, how to map them to my checkouts and which runtime behaviors still need tests.",
      "contractExample",
      null,
      "Inspect the setup and profile",
      repo + "/tree/main/checks#configure-a-feature",
    ],
    [
      "Private self-review",
      "Try to break your own fix.",
      "Challenge the failure path before opening a PR. Look for a forgotten caller, a duplicate helper, a vague name or a comment that leaves instructions for another agent. Keep findings in your session.",
      "Run a private Pied Piper self-review on this branch. Show a counterexample, its file and line, and the smallest test that would catch it. Check reuse and naming. Do not post comments.",
      "self-review.png",
      "Self-review inside Claude Code",
      "See the self-review checklist",
      skills + "self-review",
    ],
    [
      "Performance",
      "What did the extra call cost?",
      "Compare supplied measurements for the same workload. In this sample, database calls doubled and p95 grew by 52 ms against a 5 ms budget. Inspect the trace before assigning a cause.",
      "Run the Pied Piper review demo. Compare p95 latency, database calls, memory and tokens against their budgets. Separate the measured changes from suspected causes.",
      "latency",
      null,
      "Inspect the sample measurements",
      desk + "assets/sample.json",
    ],
    [
      "Event order",
      "Does the user see events in order?",
      "A slow chart can arrive first and appear last. Compare API arrival, meaningful content on screen and screen reader announcements. A final screenshot alone can hide the problem.",
      "Use Pied Piper to review the ordered block trace. Compare arrival, visible content and announcements for a slow chart followed by fast text. Tell me which evidence is missing.",
      "orderExample",
      null,
      "See how to check event order",
      repo + "#preserve-the-order-people-experience",
    ],
    [
      "Reviewer questions",
      "Ask for the test the PR is missing.",
      "Review someone else’s change from a pinned revision. Find the two files worth reading first, test the strongest counterexample and draft a precise question for the author.",
      "Use Pied Piper to review this PR. Which two files should I read first? Show the smallest counterexample and draft one evidence-backed question. Keep the review private.",
      "retryExample",
      null,
      "Read the runnable retry probe",
      examples + "conflict#reproduce-from-the-repository-root",
    ],
  ],
  ship: [
    [
      "Pull request",
      "Show reviewers where to start.",
      "Open Ship in Team Desk. Review your linked Space and see verified, failed and untested behavior together. Download the PR draft, then add screenshots, sanitized API examples and the sequence diagram.",
      "Use Pied Piper to draft a private PR. Include a reading order across repos, a sequence diagram, sanitized HTTP examples, screenshots where available, test evidence and remaining risks. Do not publish.",
      "prExample",
      null,
      "Read the sample PR",
      examples + "conflict",
    ],
    [
      "Rollout",
      "Decide what needs its own flag.",
      "Compare existing controls, audiences and rollback needs. Test both paths, name an owner and set a removal condition. Keep required coverage until the team approves a change.",
      "Use Pied Piper to review rollout. Which existing flag covers this change? Show the independent rollback case, both test paths and the condition for retiring the flag.",
      "flagExample",
      null,
      "Read the rollout checks",
      desk + "practice.md",
    ],
    [
      "Annotated demo",
      "Give teammates a short walkthrough.",
      "Keep screenshots in the PR. Use approved captures to render a silent 1080p video with captions and focus highlights. Keep the MP4 in the separate showcase under the feature ID.",
      "Use Pied Piper to draft a 30-second storyboard for the two-tab save. Mark missing captures. If approved images are available, render a silent annotated MP4 locally.",
      "demoExample",
      null,
      "See how to render a demo",
      skills + "prepare-pr/video/",
    ],
    [
      "Executive slide",
      "Explain the outcome to leadership.",
      "Download a leadership brief from the same decisions and outstanding checks. Explain the user benefit and the next risk to resolve. Render the editable slide separately and store it with the demo in the showcase repo.",
      "Use Pied Piper to draft a one-slide executive brief. Explain the user problem, what changed and what the simulation proves. Label untested outcomes. Keep the brief separate from the PR.",
      "briefExample",
      null,
      "See the slide requirements",
      skills + "prepare-pr/assets/showcase.md#executive-slide",
    ],
    [
      "After release",
      "Connect a regression to the decision.",
      "Link an incident to the original decision or test. Keep the failure visible until a regression check has evidence. The next developer can see how the team reached the fix.",
      "Use Pied Piper to find the decision behind this regression. Help me record a sanitized incident reference and identify the smallest regression test. Leave it open until we have proof.",
      "timeline.webp",
      "Timeline showing earlier decisions and checks",
      "Read the incident workflow",
      desk + "journey.md",
    ],
  ],
};
function selectFile(i) {
  const nodes = document.querySelectorAll(".network button");
  nodes.forEach((node, k) => node.setAttribute("aria-pressed", i === k));
  $("finding").textContent = findings[i][0];
  $("reason").textContent = findings[i][1];
}
function illustrate(figure, img, alt) {
  if (alt) {
    const shot = new Image();
    shot.src = img;
    shot.alt = alt;
    shot.loading = "lazy";
    const zoom = document.createElement("a");
    zoom.href = img;
    zoom.target = "_blank";
    zoom.rel = "noopener";
    zoom.append(shot);
    figure.append(zoom);
    return;
  }
  if (img === "latency") {
    figure.innerHTML =
      '<div class="trace"><span class="key">Demo · 100 two-tab saves</span><h4>p95 latency rose 63%</h4>' +
      latencyChart() +
      "<p>Before &nbsp; 1 database call &nbsp; · &nbsp; After &nbsp; 2 calls</p></div>";
    return;
  }
  figure.append($(img).content.cloneNode(true));
  if (img === "mapExample") {
    figure
      .querySelectorAll(".network button")
      .forEach((node, i) => (node.onclick = () => selectFile(i)));
    selectFile(0);
  }
  if (img === "contractExample") {
    const control = $("matchEvent");
    const result = figure.querySelector(".verdict");
    const original = result.textContent;
    control.onclick = () => {
      const matched = $("eventName").textContent === "canvas_update";
      $("eventName").textContent = matched ? "canvas_updated" : "canvas_update";
      result.textContent = matched
        ? "Identifiers match. Event delivery, refresh and draft retention still need runtime tests."
        : original;
      control.textContent = matched ? "Restore mismatch" : "Match the UI event";
    };
  }
}

// All examples use fixed, fictional content. The choice lives only in this tab.
let decision=0;
const options=[
  {name:"Compare versions",copy:"Keep Leo’s draft open beside Maya’s saved title. Let Leo decide what to submit.",test:"A rejected save must show both titles before the next write."},
  {name:"Keep a separate copy",copy:"Preserve Leo’s draft in a private copy and show Maya’s title in the editor.",test:"Leo must be able to reopen his copy without changing Maya’s title."},
];
function recoveryCanvas(choice) {
  const cards = [
    ["Idea", "Protect both editors when a stale save is rejected."],
    ["API", "PATCH /title with If-Match 7 returns 412 when the server has version 8."],
    ["Decision", choice.name + " · " + choice.copy],
    ["Action", choice.test],
  ].map(([kind, text], i) => ({
    id: "step-" + i, parent: i ? "step-" + (i - 1) : null,
    kind, text, x: (i % 2) * 340, y: Math.floor(i / 2) * 240,
    source: "Context", ai: false,
  }));
  return { version: 1, title: "JIRA-203 · " + choice.name, cards };
}
function drawStory(){
 const choice=options[decision];
 document.querySelectorAll("[data-choice]").forEach(b=>b.setAttribute("aria-pressed",String(+b.dataset.choice===decision)));
 document.querySelectorAll("[data-plan]").forEach(el=>el.textContent=choice[el.dataset.plan]);
}
function story(figure,id){
 if(id==="brainstorm"){
  figure.innerHTML=`<div class="forkDemo">
   <div class="ticket"><small>JIRA-203 &nbsp; / &nbsp; Original request</small><strong>Retry automatically if a save fails.</strong></div>
   <svg aria-hidden="true" viewBox="0 0 400 52" preserveAspectRatio="none"><path d="M200 0V10Q200 26 182 26H114Q96 26 96 42V52M200 0V10Q200 26 218 26H286Q304 26 304 42V52"/></svg>
   <div class="alternatives"><button data-choice="0"><small>01 &nbsp; / &nbsp; In place</small>Compare versions</button><button data-choice="1"><small>02 &nbsp; / &nbsp; New draft</small>Keep a separate copy</button></div>
   <p aria-live="polite" data-plan="copy"></p>
   <small>Download this plan to open it in Canvas. The test starts as untested.</small>
  </div>`;
  for(const b of figure.querySelectorAll("[data-choice]"))b.onclick=()=>{
   decision=+b.dataset.choice;
   drawStory();
   PiperMotion.enter(figure.querySelector("[data-plan]"));
  };
 }else if(id==="understand"){
  figure.innerHTML=`<div class="scrub"><div class="scrubMarks"><span>Ticket</span><span>Trace</span><span>Decision</span><span>Check</span></div>
    <input type="range" min="0" max="3" value="2" step="1" aria-label="Replay sample feature"/>
    <div class="scrubTools"><button aria-label="Earlier step">←</button><button aria-label="Later step">→</button><small>Sample history</small></div>
    <div class="moment" aria-live="polite"><strong></strong><p></p></div></div>`;
  const slider=figure.querySelector("input"),[prev,next]=figure.querySelectorAll("button");
  const update=()=>{
   const n=Number(slider.value),moment=figure.querySelector(".moment");
   prev.disabled=n===0;next.disabled=n===3;
   const [name,body]=[
    ["Make saves reliable","The ticket suggests retrying any failed save."],
    ["The retry overwrites Maya’s title","Leo retries with version 8, even though he only saw version 7."],
    ["name","copy"],["Regression test","test"]
   ][n];
   for(const [el,key] of [[moment.firstChild,name],[moment.lastChild,body]]){
    if(Object.hasOwn(options[0],key))el.dataset.plan=key;
    else{delete el.dataset.plan;el.textContent=key}
   }
   slider.setAttribute("aria-valuetext",["Ticket","Trace","Decision","Check"][n]);
   drawStory();
   PiperMotion.enter(moment);
  };
  slider.oninput=update;
  prev.onclick=()=>{slider.stepDown();update()};
  next.onclick=()=>{slider.stepUp();update()};
  update();
 }else return false;
 drawStory();
 return true;
}

function renderChapter(id, entries) {
  const mount = $(id).querySelector(".explorer");
  const choices = document.createElement("div");
  choices.className = "choices";
  choices.setAttribute("role", "group");
  choices.setAttribute("aria-labelledby", $(id).querySelector("h2").id);
  const panel = document.createElement("div");
  panel.id = id + "-case";
  panel.className = "example";
  panel.innerHTML =
    '<div class="explain"><div aria-live="polite"><h3></h3><p></p></div><div class="ask"><span class="key">Try in your coding agent</span><blockquote></blockquote><button type="button">Copy prompt</button></div></div><div class="evidence"><div class="visual"></div><a class="source" target="_blank" rel="noopener"></a></div>';
  mount.append(choices, panel);
  const ask=panel.querySelector(".ask");
  const expand=document.createElement("details");
  const summary=document.createElement("summary");
  summary.textContent="View prompt";
  ask.querySelector(".key").remove();
  expand.append(summary,ask.querySelector("blockquote"));
  ask.prepend(expand);
  const quote = panel.querySelector("blockquote");
  panel.querySelector("button").onclick = () => copy(quote);
  const source = panel.querySelector(".source");
  const figure = panel.querySelector(".visual");
  const download = document.createElement("a");
  download.className = "download";
  download.textContent = "Download editable canvas ↓";
  download.href = "recovery.json";
  download.onclick = event => {
    event.preventDefault();
    const plan = recoveryCanvas(options[decision]);
    PiperFlow.download(JSON.stringify(plan, null, 2), "recovery.json");
  };
  download.download = "recovery.json";
  const routes = entries.map(
    ([label]) =>
      "#" + id + "/" + label.toLowerCase().replace(/[^a-z0-9]+/g, "-"),
  );
  function choose(i) {
    const [label, title, desc, prompt, img, alt, caption, url] = entries[i];
    panel.dataset.item=i;
    Array.from(choices.children).forEach((b, k) =>
      b.setAttribute("aria-pressed", k === i),
    );
    panel.querySelector("h3").textContent = title;
    panel.querySelector("p").textContent = desc;
    quote.textContent = prompt;
    source.textContent = caption;
    const arrow = document.createElement("span");
    arrow.className = "external";
    arrow.setAttribute("aria-hidden", "true");
    source.append(arrow);
    if (img === "recovery.webp") source.after(download);
    else download.remove();
    source.href = url;
    figure.replaceChildren();
    if(i!==0||!story(figure,id))illustrate(figure,img,alt);
    drawStory();
    animate(panel);
  }
  entries.forEach(([label], i) => {
    const item = document.createElement("button");
    item.textContent = label;
    item.setAttribute("aria-controls", panel.id);
    item.onclick = () => {
      choose(i);
      history.replaceState(null, "", routes[i]);
    };
    choices.append(item);
  });
  function followLink() {
    const index = routes.indexOf(location.hash);
    if (index >= 0) {
      choose(index);
      $(id).scrollIntoView({ behavior: "instant" });
    } else if (location.hash === "#" + id) choose(0);
  }
  choose(0);
  addEventListener("hashchange", followLink);
  if (routes.includes(location.hash))
    addEventListener("load", followLink, { once: true });
}
Object.entries(tour).forEach(([id, entries]) => renderChapter(id, entries));
function animate(el) { PiperMotion.enter(el); }
let timer;
async function copy(el) {
  try {
    await navigator.clipboard.writeText(el.textContent);
    $("status").textContent = "Copied ✓";
  } catch {
    if (el.closest("details")) el.closest("details").open = true;
    const r = document.createRange();
    r.selectNodeContents(el);
    getSelection().removeAllRanges();
    getSelection().addRange(r);
    $("status").textContent = "Text selected. Use your device’s Copy command.";
  }
  clearTimeout(timer);
  timer = setTimeout(() => ($("status").textContent = ""), 3000);
}
const setups = [
  [
    "Claude Code",
    "Run in your terminal with Claude Code installed. This adds the marketplace and installs the plugin for your user. Open a new session.",
    "claude plugin marketplace add " +
      repo +
      ".git &&\nclaude plugin install pied-piper@pied-piper-tools",
    "https://code.claude.com/docs/en/discover-plugins",
    "Claude Code plugin guide",
  ],
  [
    "Codex",
    "Run in your terminal with the Codex CLI installed. This registers the marketplace and installs Pied Piper. Start a new session.",
    "codex plugin marketplace add " +
      repo +
      ".git &&\ncodex plugin add pied-piper@pied-piper-tools",
    "https://developers.openai.com/codex/plugins/",
    "Codex plugin guide",
  ],
  [
    "ChatGPT",
    "Workspace admin? Open Plugins in the Admin Console. Choose Add → Import marketplace. Paste this repository URL, leave Path empty and review the import. For local tools use the Codex option.",
    repo,
    "https://admin.openai.com/",
    "Open Admin Console",
  ],
  [
    "Cursor",
    "In the team dashboard, open Settings → Plugins → Team Marketplaces → Import. Paste this GitHub URL, review the catalog and make Pied Piper available to your team.",
    repo,
    "https://cursor.com/dashboard",
    "Open Cursor dashboard",
  ],
];
function setup(i) {
  const [name, desc, code, url, caption] = setups[i];
  $("tool").textContent = name;
  $("instruction").textContent = desc;
  $("code").textContent = code;
  $("docs").href = url;
  $("docs").textContent = caption + " →";
  $("copyCode").textContent = i < 2 ? "Copy commands" : "Copy repository URL";
  Array.from($("clients").children).forEach((b, k) =>
    b.setAttribute("aria-pressed", i === k),
  );
  animate(document.querySelector(".guide"));
}
setups.forEach(([name], i) => button("clients", name, () => setup(i)));
setup(0);
$("copyCode").onclick = () => copy($("code"));

const points=[.28,.60,.39,.73,.51];
let step=0, playback;
const labels=["Draft","API","Client","Retry","Test"];
function traceSteps(){
  const [reject,retry]=PiperFlow.retryTrace($("strategy").value==="new");
  const lost=retry.saved!==8;
  const header=e=>"If-Match: "+e.version+" → "+e.status;
  return [
    ["web / editor.ts","Two tabs diverge","Leo presses Save. His draft still points to an older version of the document.","Draft v7   /   Server v8","v7"],
    ["api / save.py","The server says no","The version check works. The response also tells the caller which version is current.",header(reject),"412"],
    ["client / retry.ts",lost?"An untouched caller":"Same request, same guard",lost?"The client silently substitutes Maya’s version. Leo never saw her title.":"The client keeps the version that Leo actually edited. A repeated request still has to pass the original check.","If-Match: "+retry.version,"v"+retry.version],
    ["api / save.py",lost?"A successful overwrite":"The guard holds",lost?"The server accepts the retry. Maya’s edit disappears even though every version check passed.":"The retry fails again. Maya’s edit is safe. Leo still needs a way to reconcile his draft.",header(retry),String(retry.status)],
    ["tests / conflict.spec",lost?"Maya’s edit is gone":"Maya’s edit survives",lost?"Keep both drafts. Ask the author to compare versions before saving over a newer edit. Try the original version to compare.":"The regression check passes. A real client should offer a comparison instead of retrying in a loop.","assert saved.version == 8",lost?"Fail":"Pass"]
  ];
}
const reduced=matchMedia("(prefers-reduced-motion: reduce)");
function stopTrace(){clearInterval(playback);playback=null;}
function inspect(i,motion=true){
  step=i;
  const data=traceSteps(), row=data[i];
  $("stepCount").textContent=(i+1)+" / "+data.length;
  ["origin","traceTitle","traceCopy","wire"].forEach((k,j)=>$(k).textContent=row[j]);
  $("runTrace").textContent=playback?"Pause":i===4?"Replay":i===0?"Run trace":"Continue";
  $("backStep").disabled=i===0;
  $("nextStep").disabled=i===4;
  $("rails").dataset.result=i===4?row[4]:"";
  const nodes=[...$("stations").children];
  nodes.forEach((n,j)=>{
    n.setAttribute("aria-pressed",String(j===i));
    n.dataset.past=String(j<=i);
    n.lastChild.textContent=j<=i?data[j][4]:"";
  });
  [...$("filaments").children].forEach((g,j)=>{
    g.classList.toggle("ink",j<i);
    if(j===i-1&&motion) for(const path of g.children)PiperMotion.trace(path);
  });
  if(motion)PiperMotion.enter($("findingBody"),6,0);
}
function jump(i){stopTrace();inspect(i)}
function wires(){
 const svg=$("filaments"),ns=svg.namespaceURI;
 const pts=[...$("stations").children].map(n=>{const b=n.querySelector("i").getBoundingClientRect(),r=svg.getBoundingClientRect();return [b.x+b.width/2-r.x,b.y+b.height/2-r.y]});
 svg.replaceChildren();
 for(let j=1;j<pts.length;j++){
  const [x,y]=pts[j-1],[u,v]=pts[j],g=document.createElementNS(ns,"g");
  for(let k=-5;k<=5;k++){
   const path=document.createElementNS(ns,"path");
   path.setAttribute("d", "M"+x+" "+y+" C"+(x+k*7)+" "+(y+28)+" "+(u+k*7)+" "+(v-28)+" "+u+" "+v);
   path.setAttribute("pathLength","1");
   g.append(path);
  }
  g.classList.toggle("ink",j<=step);
  svg.append(g);
 }
}
points.forEach((x,i)=>{
 const n=button("stations","",()=>jump(i));
 n.innerHTML="<span>"+labels[i]+"</span><i style='left:"+(x*100)+"%'></i><b></b>";
});
new ResizeObserver(wires).observe($("rails"));
$("runTrace").onclick=()=>{
 if(playback)return jump(step);
 if(step===4)step=0;
 if(reduced.matches)return jump(4);
 playback=setInterval(()=>{if(step>=3)stopTrace();inspect(Math.min(4,step+1))},1900);
 if(step===3)stopTrace();inspect(step+1);
};
$("backStep").onclick=()=>jump(step-1);
$("nextStep").onclick=()=>jump(step+1);
$("restartTrace").onclick=()=>jump(0);
$("strategy").onchange=()=>jump(0);
reduced.addEventListener("change",()=>jump(step));
document.addEventListener("visibilitychange",()=>{if(document.hidden&&playback)jump(step)});
inspect(0,false);
