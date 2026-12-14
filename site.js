const $ = (id) => document.getElementById(id);
const repo = "https://github.com/solanki-aman/developer-workflow";
const cases = [
  [
    "Plan",
    "grape",
    "Should a failed save retry?",
    "The ticket says to retry automatically. But what if a teammate saved a newer version? Start with the outcome you need and challenge the proposed fix.",
    "Use Pied Piper to challenge automatic retries for stale saves. Ask me which changes must survive before proposing a solution.",
    "debate.png",
    "A developer challenging a ticket assumption",
  ],
  [
    "Explore",
    "sky",
    "Give the user a way out.",
    "Compare “Save a copy” with “Reload latest.” Sketch both paths, label AI suggestions and decide which one protects the draft.",
    "Open a Pied Piper canvas. Sketch two recovery flows for a rejected save and identify the existing components we can reuse.",
    "canvas-branches.png",
    "A different sample board showing branches for a delayed chart",
  ],
  [
    "Build",
    "lime",
    "Two edits. One handler.",
    "Team Pulse surfaces overlapping work on the save handler. Find the other developer, agree on the response contract and record the decision.",
    "Run the Pied Piper Team Desk demo. Who else is changing the save handler and what do we need to agree on?",
    "team-pulse.png",
    "Team Pulse showing overlapping work and a failed check",
  ],
  [
    "Review",
    "pink",
    "One save could erase a teammate’s edit.",
    "Two tabs edited the same title. The server accepted a stale draft with HTTP 200 instead of rejecting it with 412. Follow the save into the unchanged client to see where a retry could overwrite the newer title.",
    "Run the Pied Piper review demo. Which test proves the newer title survives? Trace the extra database call and check the latency budget.",
    null,
    null,
  ],
  [
    "Explain",
    "sun",
    "Make the decision reviewable.",
    "Give the reviewer a failing example, a request and response, and the order of events. Say what remains untested. You decide when to publish.",
    "Use Pied Piper to draft a private PR for the stale-save fix. Include the sequence diagram, proof that newer edits survive and the rollback risk.",
    "reviewer.png",
    "Reviewer prompts in the coding agent",
  ],
];
const pad = (n) => String(n).padStart(2, "0");
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
function button(parent, label, action) {
  const el = document.createElement("button");
  el.textContent = label;
  el.onclick = action;
  $(parent).append(el);
  return el;
}
// Polygon geometry adapted from EvilCharts b-isometric-bar-chart.tsx (evilcharts-MIT.txt).
function latencyChart() {
  const DX = 20,
    DY = 10,
    DIRECTION = "right";
  function bar(bx, bh, label, front, side, top, index) {
    const by = 181 - bh,
      bw = 84;

    const dx = DIRECTION === "left" ? -DX : DX;
    const sideX = DIRECTION === "left" ? bx : bx + bw;
    const topPoints = `${bx},${by} ${bx + bw},${by} ${bx + bw + dx},${by - DY} ${bx + dx},${by - DY}`;
    const sidePoints = `${sideX},${by} ${sideX + dx},${by - DY} ${sideX + dx},${by + bh - DY} ${sideX},${by + bh}`;

    return `<g stroke="#304980" stroke-width="1.6" stroke-linejoin="round" class="iso" style="animation-delay:${index * 0.08}s">
 <rect x="${bx}" y="${by}" width="${bw}" height="${bh}" fill="${front}"/>
 <polygon points="${topPoints}" fill="${top}"/><polygon points="${sidePoints}" fill="${side}"/></g>
 <g text-anchor="middle" fill="#213c71" font-size="18" font-weight="700"><text x="${bx + 52}" y="${by - 20}">${bh} ms</text><text x="${bx + 52}" y="210">${label}</text></g>`;
  }
  return `<svg viewBox="0 0 400 225" role="img" aria-label="Before 82 ms. After 134 ms.">
 <path stroke="#c1cee8" stroke-dasharray="4 5" d="M10 61H390M10 101H390M10 141H390M10 181H390"/>
 ${bar(58, 82, "Before", "#85dcc1", "#51afaa", "#c1f4da", 0)}${bar(237, 134, "After", "#ffad92", "#d97571", "#ffdab3", 1)}</svg>`;
}
const sky = document.querySelector(".screen");
sky.append(landscape());
const hero = document.querySelector(".hero");
hero.onpointermove = (e) => {
  if (reduced.matches || e.pointerType === "touch") return;
  sky.style.setProperty("--pan", (e.clientX / innerWidth - 0.5) * 32 + "px");
};
hero.onpointerleave = () => sky.style.setProperty("--pan", "0px");
let current = 0;
cases.forEach(([label, tone], i) => {
  const pick = button("fan", "", () => {
    show(i);
    $("story").scrollIntoView();
    $("caseTitle").focus({ preventScroll: true });
  });
  pick.className = "print";
  const n = i - 2;
  pick.style.cssText =
    "--paint:var(--" +
    tone +
    ");--pen:" +
    "var(--ink)" +
    ";--n:" +
    n +
    ";--d:" +
    n * n +
    ";z-index:" +
    (5 - Math.abs(n));
  const num = document.createElement("span"),
    title = document.createElement("strong");
  num.className = "num";
  num.textContent = pad(i + 1);
  title.textContent = label;
  let art = engraving(i);
  if (i === 2) {
    art = new Image();
    art.src = "piper.png";
    art.alt = "";
  }
  pick.append(num, art, title);
  pick.onpointermove = (e) => {
    if (reduced.matches || e.pointerType === "touch") return;
    const box = pick.getBoundingClientRect();
    pick.style.setProperty(
      "--rx",
      (0.5 - (e.clientY - box.top) / box.height) * 16 + "deg",
    );
    pick.style.setProperty(
      "--ry",
      ((e.clientX - box.left) / box.width - 0.5) * 16 + "deg",
    );
  };
  button("steps", label, () => show(i));
});
$("caseTitle").tabIndex = -1;
function show(i) {
  current = (i + cases.length) % cases.length;
  const [label, tone, title, desc, prompt, img, alt] = cases[current];
  $("count").textContent = pad(current + 1) + " / 05";
  $("caseTitle").textContent = title;
  $("intro").textContent = desc;
  $("prompt").textContent = prompt;
  $("figure").replaceChildren();
  if (img) {
    const shot = new Image();
    shot.src = img;
    shot.alt = alt;
    shot.loading = "lazy";
    $("figure").append(shot);
  } else {
    $("figure").innerHTML =
      '<div class="trace"><span class="key">Demo · 100 two-tab saves</span><h3>p95 latency rose 63%</h3>' +
      latencyChart() +
      "<p><strong>52 ms slower · 5 ms allowed</strong><br>Database calls doubled from one to two per save. Check the trace to see how much time the extra call added.</p></div>";
  }
  const link = document.createElement("a");
  link.href = [
    repo + "/tree/main/examples/conflict",
    "canvas.html",
    repo + "#what-needs-my-attention",
    "review-context.png",
    repo + "/tree/main/examples/workspace",
  ][current];
  link.textContent =
    [
      "Inspect the sample conflict",
      "Open the interactive canvas",
      "Try Team Pulse",
      "See the review evidence",
      "Read the sample PR",
    ][current] + " ↗";
  link.target = "_blank";
  link.rel = "noopener";
  $("figure").append(link);
  Array.from($("steps").children).forEach((b, k) =>
    b.setAttribute("aria-pressed", k === current),
  );
  animate($("case"));
}
function animate(el) {
  el.classList.remove("swap");
  void el.offsetWidth;
  el.classList.add("swap");
}
$("prev").onclick = () => show(current - 1);
$("next").onclick = () => show(current + 1);
show(3);
let timer;
async function copy(el) {
  try {
    await navigator.clipboard.writeText(el.textContent);
    $("status").textContent = "Copied ✓";
    if (!reduced.matches)
      beUI.confetti({
        origin: el === $("code") ? $("copyCode") : $("try"),
        count: 34,
        power: 0.75,
        colors: ["#008057", "#ff815d", "#a78ef7", "#ffc148"],
      });
  } catch {
    const r = document.createRange();
    r.selectNodeContents(el);
    getSelection().removeAllRanges();
    getSelection().addRange(r);
    $("status").textContent = "Text selected. Use your device’s Copy command.";
  }
  clearTimeout(timer);
  timer = setTimeout(() => ($("status").textContent = ""), 3000);
}
$("try").onclick = () => copy($("prompt"));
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
  $("docs").textContent = caption + " ↗";
  $("copyCode").textContent = i < 2 ? "Copy commands" : "Copy repository URL";
  Array.from($("clients").children).forEach((b, k) =>
    b.setAttribute("aria-pressed", i === k),
  );
  animate(document.querySelector(".guide"));
}
setups.forEach(([name], i) => button("clients", name, () => setup(i)));
setup(0);
$("copyCode").onclick = () => copy($("code"));

const guide = [
  [
    [
      "Challenge a ticket",
      "Talk through your idea, reverse the argument and record where you disagree with Jira.",
      "use-it-during-a-feature",
    ],
    [
      "Sketch a few paths",
      "Branch ideas on the canvas. Choose which labeled AI suggestions to keep.",
      "canvas",
    ],
    [
      "Test the first click",
      "Run a first-action study and compare what participants do with what you expected.",
      "design-from-api-evidence",
    ],
    [
      "Hand off to design",
      "Give a designer reusable components, API examples and open questions in one packet.",
      "hand-a-feature-to-design",
    ],
  ],
  [
    [
      "Spot a collision",
      "Use Team Pulse to see when two people are working on the same files.",
      "what-needs-my-attention",
    ],
    [
      "Coordinate a handoff",
      "Find an owner on the board. Compare approaches in a room and record the choice.",
      "work-with-a-teammate",
    ],
    [
      "Practice the hard part",
      "Get a private question based on recurring patterns in your own Git history.",
      "learn-from-your-commits",
    ],
    [
      "Reuse what works",
      "Check existing helpers, flag coverage and rollback plans before adding another switch.",
      "decide-what-ships-together",
    ],
  ],
  [
    [
      "Follow a change across repos",
      "Trace untouched callers and compare supplied latency, query counts and response examples.",
      "trace-a-change-across-repositories",
    ],
    [
      "Catch events out of order",
      "Compare API arrival with what people see and what screen readers announce.",
      "preserve-the-order-people-experience",
    ],
    [
      "Interrogate a PR",
      "Challenge your own diff or ask for the smallest counterexample in a teammate’s PR.",
      "use-it-during-a-feature",
    ],
    [
      "Show what changed",
      "Draft a PR with screenshots and a sequence diagram, plus a demo storyboard and executive slide brief.",
      "add-optional-tools",
    ],
  ],
];
const islands = Array.from(document.querySelectorAll("#features button"));
function explore(index) {
  islands.forEach((button, i) =>
    button.setAttribute("aria-pressed", i === index),
  );
  $("stops").replaceChildren(
    ...guide[index].map(([title, description, anchor]) => {
      const link = document.createElement("a");
      link.href = anchor === "canvas" ? "canvas.html" : repo + "#" + anchor;
      const heading = document.createElement("strong");
      heading.textContent = title + " ↗";
      link.append(heading, document.createTextNode(description));
      return link;
    }),
  );
  animate($("stops"));
}
islands.forEach((button, i) => (button.onclick = () => explore(i)));
explore(0);
