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
    "forest",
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
    "The diff stops at the API. The risk travels.",
    "Follow the rejected save into the client, agent and UI. An unchanged caller could still retry. Check latency alongside correctness before approving the fix.",
    "Run the Pied Piper review demo. Trace the changed save contract across repos and compare p95 latency before and after.",
    null,
    null,
  ],
  [
    "Explain",
    "navy",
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
    ([1, 4].includes(i) ? "#fffefa" : "var(--ink)") +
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
      '<div class="trace"><span class="key">Demo data · p95 latency</span><h3>Save took 52 ms longer</h3>Before<div class="meter"><i style="--end:45%"></i>82 ms</div>After<div class="meter"><i style="--end:74%"></i>134 ms</div><p>Which call added time to the save path? Check the trace before assigning a cause.</p></div>';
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
