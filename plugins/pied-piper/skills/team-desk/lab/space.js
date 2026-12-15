(() => {
  const demo =
    !config.space &&
    new URLSearchParams(location.search).get("space") === "demo";
  if (!demo && !config.space) {
    $("spaceToggle").hidden = false;
    $("spaceToggle").textContent = "Start a space";
    $("spaceToggle").onclick = () => $("startSpace").showModal();
    $("closeSpace").onclick = () => $("startSpace").close();
    $("copyStart").onclick = async () => {
      const text = $("spacePrompt").textContent;
      try {
        await navigator.clipboard.writeText(text);
        $("copyStart").textContent = "Copied ✓";
      } catch {
        prompt("Copy this into your coding agent", text);
      }
    };
    return;
  }
  const panel = $("spacePanel"),
    thread = $("thread"),
    say = $("say"),
    join = $("joinSpace");
  $("featureName").textContent = demo ? "Two-tab saves" : config.title;
  const sid = uid(),
    key = location.hash.slice(1);
  const enabled = demo || config.space !== "People only";
  const agent = demo
    ? "Scripted preview"
    : enabled
      ? config.space + " · @piper to ask"
      : "People only";
  let name = "You",
    revision = -1,
    messages = [],
    queue = [],
    working = false,
    timerId,
    typingUntil = 0,
    backup,
    cardRef = "",
    unread = 0;
  function el(tag, text, cls = "") {
    const e = document.createElement(tag);
    e.textContent = text;
    e.className = cls;
    return e;
  }
  function status(text) {
    $("spaceStatus").textContent = text;
  }
  let channel = "general",
    view = demo ? "run" : "canvas";
  const drafts = new Map();
  const compact = matchMedia("(max-width: 999px)");
  const stageRoot = document.querySelector("main");
  const views = document.querySelectorAll("[data-view]");
  const icons = {
    canvas: "M3 3h7v7H3zM14 5h7v7h-7zM6 14h7v7H6z",
    run: "M5 4l15 8-15 8z",
    files: "M4 3h10l6 6v12H4zM14 3v6h6M8 13h8m-8 4h6",
  };
  for (const button of views) {
    const kind = button.dataset.view;
    button.insertAdjacentHTML(
      "afterbegin",
      '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true"><path d="' +
        icons[kind] +
        '"/></svg>',
    );
    button.onclick = () => openView(kind);
  }
  function layout() {
    const chatting = !panel.hidden;
    const small = compact.matches;
    const active = chatting ? !small && view : view || "canvas";
    document.body.dataset.view = active || "closed";
    $("rail").hidden = !chatting || small;
    $("workspace").hidden = !active || (!chatting && active === "canvas");
    $("run").hidden = active !== "run";
    $("files").hidden = active !== "files";
    stageRoot.inert = active !== "canvas";
    panel.setAttribute("role", active === "canvas" ? "region" : "main");
    stageRoot.setAttribute("aria-label", "Shared canvas");
    $("workspace").setAttribute("role", chatting ? "region" : "main");
    $("workHeading").hidden = chatting;
    views.forEach((btn) =>
      btn.setAttribute("aria-pressed", String(active === btn.dataset.view)),
    );
    $("spaceToggle").textContent = chatting
      ? "Full screen"
      : "← Chat" + (unread ? " · " + unread : "");
    $("spaceToggle").setAttribute("aria-expanded", String(chatting));
    positionNote();
  }
  function openView(next) {
    view = next;
    toggle(!compact.matches);
  }
  function toggle(open) {
    panel.hidden = !open;
    document.body.classList.toggle("inSpace", open);
    if (open) unread = 0;
    layout();
    if (open) thread.scrollTop = thread.scrollHeight;
  }
  compact.addEventListener("change", () => {
    if (
      !compact.matches &&
      view !== "canvas" &&
      panel.hidden &&
      document.body.hasAttribute("data-view")
    )
      toggle(true);
    else layout();
  });
  $("closePane").onclick = () => {
    view = "";
    toggle(true);
  };
  $("returnChat").onclick = () => toggle(true);
  $("startCanvas").onclick = () => openView("canvas");
  for (const label of ["general", "implementation", "review"]) {
    const button = el("button", label);
    button.dataset.channel = label;
    button.onclick = () => switchChannel(label);
    $("channels").append(button);
    $("channelSelect").add(new Option(label, label));
  }
  function switchChannel(next) {
    if (say.disabled) {
      $("channelSelect").value = channel;
      return;
    }
    drafts.set(channel, { text: say.value, ref: cardRef });
    channel = next;
    $("channelSelect").value = channel;
    $("channelTitle").textContent = channel;
    $("channels")
      .querySelectorAll("button")
      .forEach((b) =>
        b.setAttribute("aria-pressed", String(b.dataset.channel === channel)),
      );
    typingUntil = 0;
    say.value = drafts.get(channel)?.text || "";
    say.placeholder = "Message #" + channel;
    cardRef = drafts.get(channel)?.ref || "";
    $("quote").hidden = !cardRef;
    $("quote").querySelector("span").textContent = cardRef;
    $("activity").textContent = "";
    if (messages.length) showMessages(messages);
    thread.scrollTop = thread.scrollHeight;
  }
  $("channelSelect").onchange = (e) => switchChannel(e.target.value);
  switchChannel(channel);

  function artifacts() {
    $("artifactCount").textContent = board.cards.length;
    const cards = board.cards.map((card, i) => {
      const link = el("button", "");
      link.append(
        el("small", String(i + 1).padStart(2, "0") + "  /  " + badge(card)),
        el("span", card.text),
      );
      link.onclick = () => {
        openView("canvas");
        if (!editor.hidden) return announce("Finish your open card first.");
        select(card.id);
        fit();
      };
      return link;
    });
    $("artifacts").replaceChildren(
      ...(cards.length
        ? cards
        : [
            el(
              "p",
              "Pin a message or create a canvas card to add an artifact.",
            ),
          ]),
    );
    $("downloadNotes").disabled = !cards.length;
  }
  $("downloadNotes").onclick = () => {
    const note = [
      "# " + board.title,
      ...board.cards.map(
        (c) =>
          "## " +
          badge(c) +
          "\n\n" +
          c.text
            .split("\n")
            .map((line) => "    " + line)
            .join("\n"),
      ),
    ].join("\n\n");
    const url = URL.createObjectURL(
      new Blob([note], { type: "text/markdown" }),
    );
    saveURL(url, "feature-notes.md");
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  };
  function resetDemo() {
    let version = 7;
    const log = $("requestLog"),
      tabs = document.querySelector(".tabsDemo");
    log.replaceChildren();
    tabs.replaceChildren();
    $("serverTitle").textContent = "Launch plan";
    $("versionNo").textContent = "v7";
    function record(text, style) {
      const row = el("div", "", style);
      row.append(el("span", "PATCH /title"), el("strong", text));
      log.querySelector("p")?.remove();
      log.prepend(row);
      if (log.childElementCount > 5) log.lastChild.remove();
    }
    ["Maya", "Leo"].forEach((user, i) => {
      let current = version;
      const form = el("form", ""),
        field = el("input", ""),
        label = el("label", user + "’s tab"),
        send = el("button", "Save"),
        info = el("small", "Draft · v7");
      field.id = "draftTab" + i;
      label.htmlFor = field.id;
      field.required = true;
      field.maxLength = 60;
      field.value = i ? "Launch checklist" : "Launch plan — Q4";
      form.append(label, info, field, send);
      form.onsubmit = (e) => {
        e.preventDefault();
        if (current !== version) {
          info.textContent = "Conflict · draft kept";
          form.dataset.state = "conflict";
          record("412  Stale version", "conflict");
          send.textContent = "Compare";
          send.type = "button";
          send.onclick = () => {
            info.textContent = "Compare with server below";
            send.textContent = "Use latest";
            send.onclick = () => {
              field.value = $("serverTitle").textContent;
              current = version;
              info.textContent = "Loaded v" + version;
              send.textContent = "Save";
              send.onclick = null;
              form.dataset.state = "";
              setTimeout(() => (send.type = "submit"), 0);
            };
          };
          return;
        }
        current = ++version;
        $("serverTitle").textContent = field.value;
        $("versionNo").textContent = "v" + version;
        info.textContent = "Saved · v" + version;
        form.dataset.state = "success";
        record("200  Saved v" + version, "success");
      };
      tabs.append(form);
    });
    log.append(el("p", "Save a draft to see the response."));
  }
  $("simulation").hidden = !demo;
  $("appHost").hidden = demo;
  if (demo) {
    resetDemo();
    $("restart").onclick = resetDemo;
  } else {
    $("runLabel").textContent = "Local preview";
    $("restart").textContent = "Disconnect";
    $("restart").onclick = () => $("frameMount").replaceChildren();
    $("appForm").onsubmit = (e) => {
      e.preventDefault();
      const url = new URL($("appUrl").value);
      if (
        url.protocol !== "http:" ||
        !["localhost", "127.0.0.1"].includes(url.hostname) ||
        url.username ||
        url.password ||
        url.origin === location.origin
      ) {
        $("appHint").textContent =
          "Use an HTTP app on localhost or 127.0.0.1, separate from this Space.";
        return;
      }
      const frame = document.createElement("iframe");
      frame.title = "Local app";
      frame.sandbox = "allow-scripts";
      frame.referrerPolicy = "no-referrer";
      frame.src = url.href;
      $("frameMount").replaceChildren(frame);
      $("appHint").textContent =
        "Local only. Apps that block frames or require sign-in may need their own tab.";
    };
  }
  function face(n) {
    const b = el("span", Array.from(n)[0].toUpperCase(), "face");
    b.title = n;
    return b;
  }
  function people(state) {
    const names = state.people.map((p) => p.name);
    $("faces").replaceChildren(...names.slice(0, 5).map(face));
    $("who").textContent = names.join(", ");
    $("who").title = names.join(", ");
    const members = [...names, ...(enabled ? ["Piper"] : [])];
    const key = JSON.stringify(members);
    if ($("roster").dataset.list !== key) {
      $("roster").dataset.list = key;
      $("roster").replaceChildren(
        ...members.map((n) => {
          const person = el("div", "");
          if (n === "Piper") {
            const icon = new Image(24, 24);
            icon.src = logo;
            icon.alt = "";
            icon.dataset.piper = "";
            person.append(icon, el("span", n), el("small", "AI"));
          } else person.append(face(n), el("span", n));
          return person;
        }),
      );
    }
    const typing = state.people
      .filter((p) => p.typing && !p.me && p.channel === channel)
      .map((p) => p.name);
    $("activity").textContent = [
      state.busy ? "Piper is thinking…" : "",
      typing.length ? typing.join(", ") + " typing…" : "",
    ]
      .filter(Boolean)
      .join(" · ");
  }
  // Track local pins without adding conversation metadata to a shared canvas.
  const pinned = new Map();
  function showMessages(rows) {
    const end =
      thread.scrollHeight - thread.scrollTop - thread.clientHeight < 55;
    if (panel.hidden && rows.length && messages.length) {
      unread++;
      $("spaceToggle").textContent = "← Chat · " + unread;
    }
    messages = rows;
    rows = rows.filter((row) => (row.channel || "general") === channel);
    const content = [];
    if (!rows.length)
      content.push(
        el(
          "p",
          "Start with a question, share a card or tell everyone what you’re working on.",
          "welcome",
        ),
      );
    for (const row of rows) {
      const item = el("article", "", row.role);
      if (row.role === "notice") {
        item.textContent = row.text;
        content.push(item);
        continue;
      }
      const ai = row.role === "ai";
      if (ai) {
        const img = new Image(32, 32);
        img.src = logo;
        img.alt = "";
        item.append(img);
      } else item.append(face(row.name));
      const body = el("div", "");
      const from = rows.find((r) => r.id === row.request);
      body.append(
        el("strong", ai ? "Piper · AI" : row.name),
        el(
          "time",
          new Date(row.time).toLocaleTimeString([], {
            hour: "numeric",
            minute: "2-digit",
          }),
        ),
      );
      if (from)
        body.append(
          el(
            "div",
            "↳ " +
              from.name +
              " · " +
              (from.text.length > 45
                ? from.text.slice(0, 42).trimEnd() + "…"
                : from.text),
            "notice",
          ),
        );
      const message = el("p", "");
      for (const part of row.text.split(/(@piper\b)/gi))
        message.append(
          part.toLowerCase() === "@piper"
            ? el("mark", part)
            : document.createTextNode(part),
        );
      body.append(message);
      const pin = el(
        "button",
        row.text.length > 850 ? "Edit excerpt for canvas" : "Pin to canvas",
      );
      const pinIcon = document.createElementNS(
        "http://www.w3.org/2000/svg",
        "svg",
      );
      pinIcon.setAttribute("width", "13");
      pinIcon.setAttribute("height", "13");
      pinIcon.setAttribute("viewBox", "0 0 24 24");
      pinIcon.setAttribute("aria-hidden", "true");
      pinIcon.innerHTML =
        '<path d="M14 3l7 7-3 1-4 4-1 5-9-9 5-1 4-4zM8 16l-6 6" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" fill="none"/>';
      const linked = () =>
        board.cards.find((c) => c.id === pinned.get(String(row.id)));
      if (linked()) pin.textContent = "View on canvas";
      pin.dataset.messageId = row.id;
      pin.prepend(pinIcon);
      pin.onclick = () => {
        if (!editor.hidden) {
          status("Finish your open card first.");
          return;
        }
        openView("canvas");
        const card = linked();
        if (card) {
          select(card.id);
          fit();
          announce("Selected " + card.kind.toLowerCase() + " on canvas.");
          return;
        }
        if (row.text.length > 850) {
          openNote("Comment");
          draft.value = row.text.slice(0, 850);
          aiDraft = ai;
          $("draftMark").textContent = ai ? "✦ AI" : "";
          announce("Review this excerpt before placing it.");
          return;
        }
        const count = board.cards.length;
        add(ai ? "Idea" : "Comment", row.text, ai);
        if (board.cards.length > count) {
          pinned.set(String(row.id), board.cards.at(-1).id);
          pin.replaceChildren(pinIcon, "View on canvas");
        }
      };
      body.append(pin);
      item.append(body);
      content.push(item);
    }
    thread.replaceChildren(...content);
    if (end || rows.at(-1)?.name === name)
      thread.scrollTop = thread.scrollHeight;
  }
  onCanvasDraw = () => {
    for (const action of thread.querySelectorAll("button[data-message-id]")) {
      const id = pinned.get(action.dataset.messageId);
      if (id)
        action.lastChild.textContent = board.cards.some((c) => c.id === id)
          ? "View on canvas"
          : "Pin to canvas";
    }
    artifacts();
    cardOptions();
  };
  function cardOptions() {
    $("refer").replaceChildren(new Option("+ Card", ""));
    for (const c of board.cards)
      $("refer").add(new Option(c.kind + " · " + c.text.slice(0, 40), c.id));
    $("refer").disabled = !board.cards.length;
  }
  function diff(before, after) {
    const a = new Map(before.map((c) => [c.id, c])),
      b = new Map(after.map((c) => [c.id, c]));
    return [...new Set([...a.keys(), ...b.keys()])]
      .filter((id) => JSON.stringify(a.get(id)) !== JSON.stringify(b.get(id)))
      .map((id) => ({
        id,
        before: a.get(id) || null,
        after: b.get(id) || null,
      }));
  }
  function applyCards(cards) {
    board.cards = cards;
    historyStack.length = 0;
    select(null);
    if (!manualView) fit();
  }
  function preserve() {
    backup = structuredClone(board);
    $("recovery").hidden = false;
    toggle(true);
  }
  $("backup").onclick = () => {
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(backup)], { type: "application/json" }),
    );
    saveURL(url, "unsynced.canvas.json");
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  };
  $("dismissConflict").onclick = () => {
    $("recovery").hidden = true;
    backup = null;
  };
  function next(delay = 0) {
    clearTimeout(timerId);
    timerId = setTimeout(sync, delay);
  }
  async function sync() {
    if (working || demo) return;
    working = true;
    let wait = 850;
    const action = queue[0];
    const payload = {
      sid,
      name,
      channel,
      revision,
      last: messages.at(-1)?.id,
      typing: Date.now() < typingUntil,
      ...action,
    };
    try {
      const r = await fetch("/sync", {
        method: "POST",
        headers: { "X-Space": key, "Content-Type": "application/json" },
        body: JSON.stringify(payload),
        signal: AbortSignal.timeout(6500),
      });
      if (!r.ok) throw Error(String(r.status));
      const state = await r.json();
      if (action) queue.shift();
      if (join.open) {
        join.close();
        toggle(true);
        showMessages([]);
      }
      if (state.messages) showMessages(state.messages);
      people(state);
      if (state.conflict) {
        preserve();
        queue = queue.filter((e) => !e.changes);
      }
      const deferred =
        !editor.hidden || Konva.isDragging() || queue.some((e) => e.changes);
      if (state.cards && !deferred) {
        applyCards(state.cards);
        revision = state.revision;
      }
      if (action?.message) {
        say.value = "";
        say.disabled = false;
        $("sendLine").disabled = false;
        clearRef();
        say.focus();
      }
      status(
        state.cards && deferred
          ? "Canvas updates waiting for your edit"
          : agent,
      );
      if (queue.length) wait = 0;
    } catch (err) {
      if (join.open) {
        $("joinError").textContent =
          "Couldn’t join. Check the link and display name.";
        return;
      }
      if (action?.message) {
        queue.shift();
        say.disabled = false;
        $("sendLine").disabled = false;
        status("Delivery uncertain. Check the discussion before retrying.");
      } else if (err.message === "400" && action?.changes) {
        preserve();
        queue = queue.filter((e) => !e.changes);
        revision = -1;
        status("Change rejected. Save your copy.");
      } else status("Reconnecting… Keep this tab open.");
      wait = 2500;
    } finally {
      working = false;
    }
    next(wait);
  }
  function enqueue(action) {
    queue.push(action);
    next();
  }
  function clearRef() {
    cardRef = "";
    $("quote").hidden = true;
  }
  $("quote").querySelector("button").onclick = clearRef;
  $("refer").onchange = () => {
    const c = board.cards.find((c) => c.id === $("refer").value);
    if (!c) return;
    cardRef = (c.ai ? "AI · " : "") + c.kind + " — " + c.text.slice(0, 180);
    $("quote").querySelector("span").textContent = cardRef;
    $("quote").hidden = false;
    $("refer").value = "";
    say.focus();
  };
  $("askPiper").disabled = !enabled;
  $("askPiper").onclick = () => {
    if (!say.value.toLowerCase().includes("@piper"))
      say.value = "@piper " + say.value;
    say.focus();
  };
  say.oninput = () => {
    typingUntil = say.value ? Date.now() + 3200 : 0;
  };
  say.onkeydown = (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      $("speak").requestSubmit();
    }
  };
  $("speak").onsubmit = (e) => {
    e.preventDefault();
    if (say.disabled) return;
    const message = (cardRef ? "↳ " + cardRef + "\n" : "") + say.value.trim();
    if (!message.trim()) return;
    if (message.length > 1200) {
      status("Shorten your message to 1,200 characters.");
      return;
    }
    typingUntil = 0;
    if (demo) {
      showMessages([
        ...messages,
        {
          name,
          channel,
          role: "human",
          text: message,
          time: Date.now(),
          id: uid(),
        },
      ]);
      say.value = "";
      clearRef();
      if (message.toLowerCase().includes("@piper"))
        status("Preview only · Start a hosted space for live AI.");
    } else {
      say.disabled = true;
      $("sendLine").disabled = true;
      enqueue({
        channel,
        message: say.value.trim() || "Thoughts?",
        reference: cardRef,
      });
    }
  };
  $("spaceToggle").hidden = false;
  $("spaceToggle").onclick = () => toggle(panel.hidden);
  $("fold").onclick = () => {
    view = "canvas";
    toggle(false);
  };
  $("invite").onclick = async () => {
    if (demo) {
      window.open(
        "https://github.com/solanki-aman/developer-workflow#start-a-space",
        "_blank",
        "noopener",
      );
      return;
    }
    if (
      !confirm(
        "Anyone with the link can read and edit this space" +
          (enabled ? " and use the host’s AI model" : "") +
          ". Share only with trusted teammates.",
      )
    )
      return;
    try {
      await navigator.clipboard.writeText(location.href);
      $("invite").textContent = "Copied ✓";
      setTimeout(() => ($("invite").textContent = "Invite +"), 2500);
    } catch {
      prompt("Copy the private link", location.href);
    }
  };
  if (demo) {
    $("invite").textContent = "Host a space";
    board.title = "Two-tab saves";
    board.cards = [
      ["Question", "What if we both edit the same title?"],
      ["API", "PATCH /title\nIf-Match: 7\n412 if stale"],
      ["Decision", "Keep the draft. Let the author compare both versions."],
    ].map(([kind, text], i) => ({
      id: "example" + i,
      parent: i ? "example0" : null,
      kind,
      text,
      source: "Context",
      ai: false,
      x: i ? 310 : 0,
      y: i ? (i - 1) * 208 : 104,
    }));
    draw();
    toggle(true);
    fit();
    people({ people: [{ name: "Maya" }, { name: "Leo" }, { name: "You" }] });
    showMessages(
      [
        [
          "Maya",
          "What if I save my title while Leo is still editing his copy?",
        ],
        [
          "Leo",
          "I can keep the draft in the UI. @piper what should the API return?",
        ],
        [
          "Piper",
          "Return 412 if the version is stale. Keep Leo’s text locally and offer a comparison before he retries.",
        ],
        ["Maya", "I’ll take the API. Leo, can you test the two-tab flow?"],
      ].map(([name, text], i) => ({
        name,
        text,
        role: i === 2 ? "ai" : "human",
        time: Date.now() - (4 - i) * 60000,
        id: String(i),
        request: i === 2 ? "1" : null,
      })),
    );
    status("Scripted preview · Only this tab · No live AI");
  } else {
    $("load").hidden = true;
    $("undo").hidden = true;
    $("joinTitle").textContent = config.title;
    $("disclosure").textContent =
      "Everyone here sees the conversation and canvas. " +
      (enabled
        ? "Mention @piper to share the last 12 messages in this channel and 12 most recently added cards with the host’s " +
          config.space +
          " model."
        : "The host hasn’t enabled AI.") +
      " Display names are unverified.";
    if (location.hostname === "127.0.0.1")
      $("invite").textContent = "Local link";
    $("joinForm").onsubmit = (e) => {
      e.preventDefault();
      name = $("nickname").value.trim();
      if (!name || ["piper", "space"].includes(name.toLowerCase())) {
        $("joinError").textContent = "Choose a different display name.";
        return;
      }
      sync();
    };
    join.oncancel = (e) => e.preventDefault();
    join.showModal();
    spaceChange = (before, after) => {
      const changes = diff(before, after);
      if (changes.length) enqueue({ changes });
    };
    window.addEventListener("beforeunload", (e) => {
      if (queue.length) {
        e.preventDefault();
        e.returnValue = true;
      }
    });
  }
})();
