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
 <g text-anchor="middle" fill="#213c71" font-size="18" font-weight="700"><text x="${bx + 52}" y="${by - 20}">${bh} ms</text><text x="${bx + 52}" y="210">${label}</text></g>`;
  }
  return `<svg viewBox="0 0 400 225" role="img" aria-label="Before 82 ms. After 134 ms.">
 <path stroke="#c1cee8" stroke-dasharray="4 5" d="M10 61H390M10 101H390M10 141H390M10 181H390"/>
 ${bar(58, 82, "Before", "#8aa6bc", "#59738c", "#c8d6e1", 0)}${bar(237, 134, "After", "#30977f", "#126451", "#74c3b2", 1)}</svg>`;
}
const findings = [
  [
    "Stale draft accepted",
    "Expected HTTP 412. The API returned 200, risking an overwrite of a newer edit.",
  ],
  [
    "Check retry behavior",
    "Does the client keep the original version when it retries a rejected save?",
  ],
  [
    "Preserve the local draft",
    "Verify that the dashboard offers a comparison before replacing the user’s text.",
  ],
  [
    "Inspect the unchanged caller",
    "Does the agent report the conflict or quietly repeat the write?",
  ],
];
const nodes = [...document.querySelectorAll(".network button")];
function selectFile(i) {
  nodes.forEach((node, k) => node.setAttribute("aria-pressed", i === k));
  $("finding").textContent = findings[i][0];
  $("reason").textContent = findings[i][1];
}
nodes.forEach((node, i) => (node.onclick = () => selectFile(i)));
selectFile(0);
$("reviewLink").onclick = () => show(3);
let current = 0;
cases.forEach(([label, tone], i) => {
  const pick = button("fan", "", () => {
    show(i);

    $("caseTitle").focus({ preventScroll: true });
  });
  const title = document.createElement("strong");
  title.textContent = label;
  const sub = document.createElement("span");
  sub.textContent = [
    "Challenge assumptions",
    "Compare designs",
    "Coordinate edits",
    "Check dependencies",
    "Prepare the PR",
  ][i];
  pick.append(engraving(7 + i), title, sub);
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
    ][current] + " →";
  link.target = "_blank";
  link.rel = "noopener";
  $("figure").append(link);
  Array.from($("fan").children).forEach((b, k) =>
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
      "Start a space",
      "Bring teammates and Piper into one conversation. Turn a reply into a canvas card.",
      "start-a-space",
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
const stages = Array.from(document.querySelectorAll("#features button"));
function explore(index) {
  stages.forEach((button, i) =>
    button.setAttribute("aria-pressed", i === index),
  );
  $("stops").replaceChildren(
    ...guide[index].map(([title, description, anchor]) => {
      const link = document.createElement("a");
      link.href = anchor === "canvas" ? "canvas.html" : repo + "#" + anchor;
      const heading = document.createElement("strong");
      heading.textContent = title + " →";
      link.append(heading, document.createTextNode(description));
      return link;
    }),
  );
  animate($("stops"));
}
stages.forEach((button, i) => (button.onclick = () => explore(i)));
explore(0);
// Keep the example connected while a visitor rearranges it.
const scene = document.querySelector(".scene"),
  pieces = [...scene.querySelectorAll(".piece")];
function connect() {
  const centers = pieces.map((el) => [
    ((el.offsetLeft + el.offsetWidth / 2) * 600) / scene.clientWidth,
    ((el.offsetTop + el.offsetHeight / 2) * 500) / scene.clientHeight,
  ]);
  const paths = scene.querySelectorAll(".links path");
  [
    [0, 1],
    [0, 2],
    [3, 2],
  ].forEach(([i, j], k) => {
    const [x, y] = centers[i],
      [u, v] = centers[j],
      mid = (x + u) / 2;
    paths[k].setAttribute(
      "d",
      k === 1
        ? "M" +
            x +
            " " +
            y +
            "C" +
            x +
            " " +
            v +
            " " +
            mid +
            " " +
            v +
            " " +
            u +
            " " +
            v
        : "M" +
            x +
            " " +
            y +
            "C" +
            mid +
            " " +
            y +
            " " +
            mid +
            " " +
            v +
            " " +
            u +
            " " +
            v,
    );
  });
}
new ResizeObserver(connect).observe(scene);
pieces.forEach((el, i) => {
  if (i < 3) el.querySelector("small").prepend(engraving([1, 5, 6][i]));
  let drag = null,
    moved = false;
  el.ondragstart = (e) => e.preventDefault();
  el.onpointerdown = (e) => {
    if (e.button !== 0) return;
    moved = false;
    drag = { x: e.clientX, y: e.clientY, l: el.offsetLeft, t: el.offsetTop };
    el.setPointerCapture(e.pointerId);
  };
  el.onpointermove = (e) => {
    if (!drag || !el.hasPointerCapture(e.pointerId)) return;
    const dx = e.clientX - drag.x,
      dy = e.clientY - drag.y;
    if (!moved && Math.hypot(dx, dy) < 5) return;
    moved = true;
    const limit = (pos, max, size) =>
      (Math.min(Math.max(0, pos), max - size) * 100) / max + "%";
    el.style.left = limit(drag.l + dx, scene.clientWidth, el.offsetWidth);
    el.style.top = limit(drag.t + dy, scene.clientHeight, el.offsetHeight);
    connect();
  };
  el.onlostpointercapture = () => {
    drag = null;
  };
  el.onclick = (e) => {
    if (moved && e.detail) e.preventDefault();
  };
});
