// Canvas tools use the existing card model. No view state goes into exports.
const redoStack = [];
const overview = $("overviewMap");
function changeHistory(from, to) {
  if (config.space || !from.length || !editor.hidden) return;
  to.push(structuredClone(board));
  board = from.pop();
  dirty = true;
  select(null);
  fit();
}
$("undo").onclick = () => changeHistory(historyStack, redoStack);
$("redo").onclick = () => changeHistory(redoStack, historyStack);
$("versions").hidden = $("redo").hidden = !!config.space;
function viewButton(label, action) {
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = label;
  b.onclick = action;
  return b;
}
function studioPanel(title) {
  $("menu").open = false;
  const panel = PiperFlow.dialog(title);
  panel.classList.add("studioPanel");
  return panel;
}
function showHistory() {
  const panel = studioPanel("Canvas history");
  const slider = document.createElement("input");
  slider.type = "range";
  slider.min = 0;
  slider.max = historyStack.length;
  slider.value = slider.max;
  slider.setAttribute("aria-label", "Canvas revision");
  const summary = document.createElement("p");
  const report = document.createElement("div");
  const restore = viewButton("Restore this revision", () => {
    const prior = historyStack[+slider.value];
    if (!prior) return;
    const copy = structuredClone(prior);
    snapshot();
    board = copy;
    select(null);
    fit();
    panel.close();
    announce("Revision restored. Undo to go back.");
  });
  slider.oninput = () => {
    const version = +slider.value;
    const old = historyStack[version] || board;
    restore.disabled = old === board;
    summary.textContent =
      "Local session · " +
      (historyStack.length - version) +
      " edits back · " +
      old.cards.length +
      " cards";
    report.replaceChildren();
    const before = new Map(old.cards.map((c) => [c.id, c]));
    const now = new Map(board.cards.map((c) => [c.id, c]));
    for (const id of new Set([...before.keys(), ...now.keys()])) {
      const a = before.get(id),
        b = now.get(id);
      if (JSON.stringify(a) === JSON.stringify(b)) continue;
      const line = document.createElement("p");
      for (const [tag, c] of [
        ["del", a],
        ["ins", b],
      ])
        if (c) {
          const el = document.createElement(tag);
          el.textContent =
            (a && b && (a.x !== b.x || a.y !== b.y)
              ? c.x + ", " + c.y + "  "
              : "") +
            badge(c) +
            "  " +
            c.text;
          line.append(el);
        }
      report.append(line);
    }
    if (!report.childElementCount)
      report.textContent = "No differences from the current canvas.";
  };
  panel.append(slider, summary, report, restore);
  slider.oninput();
  panel.showModal();
}
$("versions").onclick = showHistory;
function focusCard(id) {
  const c = board.cards.find((item) => item.id === id);
  if (!c) return;
  select(c.id);
  manualView = true;
  const k = Math.min(1.3, (stage.width() - 48) / W, (stage.height() - 90) / H);
  scale(
    k,
    stage.width() / 2 - (c.x + W / 2) * k,
    stage.height() / 2 - (c.y + H / 2) * k,
  );
}
function mapView() {
  overview.hidden = board.cards.length < 4 || !editor.hidden;
  if (overview.hidden) return;
  const b = bounds();
  const k = Math.min(126 / b.w, 78 / b.h);
  overview.replaceChildren();
  for (const c of board.cards) {
    const node = viewButton("", () => focusCard(c.id));
    node.title = badge(c) + " · " + c.text.slice(0, 72);
    node.setAttribute("aria-label", node.title);
    Object.assign(node.style, {
      left: 6 + (126 - b.w * k) / 2 + (c.x - b.x) * k + "px",
      top: 6 + (78 - b.h * k) / 2 + (c.y - b.y) * k + "px",
      width: Math.max(3, W * k) + "px",
      height: Math.max(3, H * k) + "px",
      background: colors[c.kind],
      opacity: c.id === selected ? "1" : ".48",
    });
    overview.append(node);
  }
}
function tour(start, mode = "present") {
  if (!board.cards.length) return;
  const cards = structuredClone(board.cards);
  const panel = studioPanel(
    mode === "compare"
      ? "Compare branches"
      : mode === "sequence"
        ? "Card sequence"
        : board.title,
  );
  const view = document.createElement("div");
  const bar = document.createElement("div");
  bar.className = "flowBar";
  view.setAttribute("aria-live", "polite");
  let i = Math.max(
    0,
    cards.findIndex((c) => c.id === start),
  );
  const prev = viewButton("Previous", () => show(i - 1));
  const next = viewButton("Next", () => show(i + 1));
  const open = viewButton("Locate on canvas", () => {
    panel.close();
    focusCard(cards[i].id);
  });
  function panelCard(c) {
    const card = document.createElement("article");
    const label = document.createElement("small");
    label.textContent = badge(c);
    const p = document.createElement(c.kind === "API" ? "pre" : "p");
    p.textContent = c.text;
    card.append(label, p);
    return card;
  }
  function show(index) {
    i = Math.max(0, Math.min(index, cards.length - 1));
    const c = cards[i];
    const count = document.createElement("small");
    count.textContent = "Card " + (i + 1) + " of " + cards.length;
    const parent = cards.find((p) => p.id === c.parent);
    view.replaceChildren(count);
    if (parent)
      view.append(
        viewButton("From " + parent.text.slice(0, 42), () =>
          show(cards.indexOf(parent)),
        ),
      );
    view.append(panelCard(c));
    for (const child of cards.filter((n) => n.parent === c.id))
      view.append(
        viewButton("→ " + child.text.slice(0, 46), () =>
          show(cards.indexOf(child)),
        ),
      );
    prev.disabled = !i;
    next.disabled = i === cards.length - 1;
    PiperMotion.enter(view, 8, 0);
  }
  if (mode === "compare") {
    const root = cards[i];
    const alternatives = cards.filter((c) => c.parent === root.id);
    const subset =
      alternatives.length >= 2
        ? alternatives
        : cards.filter((c) => c.parent === root.parent);
    view.className = "branches";
    for (const c of subset) {
      const card = panelCard(c);
      card.append(
        viewButton("Follow branch", () => {
          panel.close();
          focusCard(c.id);
        }),
      );
      view.append(card);
    }
    if (subset.length < 2)
      view.prepend(
        "Link two cards to the same parent to compare alternatives.",
      );
  } else if (mode === "sequence") {
    view.className = "steps";
    cards.forEach((c, n) => {
      const parent = cards.findIndex((p) => p.id === c.parent);
      const link = viewButton(
        (parent >= 0 ? parent + 1 + " → " : "") +
          (n + 1) +
          "   " +
          badge(c) +
          "   " +
          c.text.slice(0, 90),
        () => {
          panel.close();
          focusCard(c.id);
        },
      );
      view.append(link);
      if (c.kind === "API") {
        const lines = document.createElement("ol");
        lines.className = "apiSteps";
        for (const part of c.text.split("\n")) {
          const step = document.createElement("li");
          const kind = document.createElement("span");
          kind.textContent =
            /^(GET|POST|PATCH|DELETE|PUT|HEAD|OPTIONS)\s/i.test(part)
              ? "Request →"
              : /^(HTTP\/\S+ )?[1-5]\d\d\b/.test(part)
                ? "← Response"
                : "";
          step.append(kind, document.createTextNode(part));
          lines.append(step);
        }
        view.append(lines);
      }
    });
  } else {
    bar.append(prev, open, next);
    panel.onkeydown = (e) => {
      if (e.key === "ArrowRight") show(i + 1);
      if (e.key === "ArrowLeft") show(i - 1);
    };
    show(i);
  }
  panel.append(view, bar);
  panel.showModal();
}
$("present").onclick = () => tour(selected);
$("sequence").onclick = () => tour(selected, "sequence");
$("compare").onclick = () => tour(selected, "compare");
function canvasMenu(c) {
  select(c.id);
  const panel = studioPanel(badge(c));
  const action = (title, run) =>
    viewButton(title, () => {
      panel.close();
      run();
    });
  const tools = document.createElement("div");
  tools.className = "steps";
  tools.append(
    action("Edit", () => editNote(c.id)),
    action("Link card", () => openNote("Idea", null, c.id)),
    action("Compare branches", () => tour(c.id, "compare")),
    action("Present from here", () => tour(c.id)),
    action("Delete card", () => $("remove").click()),
  );
  panel.append(tools);
  panel.showModal();
}
function alignCard(node, id) {
  const near = 7 / stage.scaleX();
  for (const axis of ["x", "y"]) {
    const closest = board.cards
      .filter((c) => c.id !== id)
      .reduce(
        (v, c) =>
          Math.abs(c[axis] - node[axis]()) < Math.abs(v - node[axis]())
            ? c[axis]
            : v,
        Infinity,
      );
    if (Math.abs(closest - node[axis]()) < near) node[axis](closest);
  }
}
document.addEventListener("keydown", (e) => {
  if (
    document.querySelector("dialog[open]") ||
    !editor.hidden ||
    document.querySelector("main").inert ||
    e.target.closest("input,textarea,select,#spacePanel,#workspace,#rail") ||
    e.isComposing
  )
    return;
  if (
    (e.ctrlKey || e.metaKey) &&
    e.key.toLowerCase() === "z" &&
    !config.space
  ) {
    e.preventDefault();
    $(e.shiftKey ? "redo" : "undo").click();
  } else if (!e.ctrlKey && !e.metaKey && !e.altKey && board.cards.length) {
    if (e.key === "f") fit();
    if (e.key === "p") tour(selected);
  }
});
