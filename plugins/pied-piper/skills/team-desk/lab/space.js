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
  let audience = "",
    draftAudience = "";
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
    divider.hidden=!chatting||small||!active;
    if(!divider.hidden)resizeWorkspace(split);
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
  const divider=$("splitGrip");
  let split=44;
  try {split=Number(localStorage.getItem("piper.spaceSplit"))||44;}catch{}
  function resizeWorkspace(percent,persist=false){
    const maximum=100*(innerWidth-$("rail").offsetWidth-402)/innerWidth;
    const min=100*Math.min(410,innerWidth*.40)/innerWidth;
    const width=Math.max(min,Math.min(maximum,percent));
    document.body.style.setProperty("--pane",width+"vw");
    divider.setAttribute("aria-valuenow",Math.round(width));
    if(persist){
      split=width;
      try{localStorage.setItem("piper.spaceSplit",String(width));}catch{}
    }
    positionNote();
  }
  divider.onpointerdown=e=>{divider.setPointerCapture(e.pointerId);document.body.classList.add("sizing")};
  divider.onpointermove=e=>{if(divider.hasPointerCapture(e.pointerId))resizeWorkspace(100-e.clientX*100/innerWidth)};
  divider.onpointerup=e=>{resizeWorkspace(100-e.clientX*100/innerWidth,true)};
  divider.onlostpointercapture=()=>document.body.classList.remove("sizing");
  divider.ondblclick=()=>resizeWorkspace(44,true);
  divider.onkeydown=e=>{
    if(!["ArrowLeft","ArrowRight","Home"].includes(e.key))return;
    e.preventDefault();
    resizeWorkspace(e.key==="Home"?44:split+(e.key==="ArrowLeft"?3:-3),true);
  };
  window.addEventListener("resize",()=>resizeWorkspace(split));
  const selectionBar=$("excerptTools");
  let excerpt,drag;
  function selectedExcerpt(){
    const s=getSelection();
    if(!s?.rangeCount||s.isCollapsed)return null;
    const node=s.anchorNode;
    const p=(node?.nodeType===1?node:node?.parentElement)?.closest("#thread .richMessage");
    if(!p||!p.contains(s.focusNode))return null;
    const text=s.toString().trim();
    const id=p.closest("article").dataset.message;
    const author=messages.find(row=>String(row.id)===id)?.name||"Message";
    return text?{text,author,ai:p.closest("article").classList.contains("ai"),rect:s.getRangeAt(0).getBoundingClientRect()}:null;
  }
  function markExcerpt(){
    const value=selectedExcerpt();
    if(!value) return;
    excerpt=value;
    selectionBar.hidden=false;
    selectionBar.style.left=Math.max(6,Math.min(innerWidth-selectionBar.offsetWidth-6,value.rect.left))+"px";
    selectionBar.style.top=Math.max(4,value.rect.top-46)+"px";
  }
  function closeExcerpt(){selectionBar.hidden=true;excerpt=null;}
  thread.addEventListener("pointerup",()=>setTimeout(markExcerpt,0));
  thread.addEventListener("keyup",markExcerpt);
  thread.addEventListener("scroll",closeExcerpt);
  document.addEventListener("pointerdown",e=>{if(!selectionBar.contains(e.target))closeExcerpt()});
  document.addEventListener("keydown",e=>{if(e.key==="Escape")closeExcerpt()});
  selectionBar.onclick=e=>{
    const action=e.target.dataset.excerpt;
    if(!action||!excerpt)return;
    const {text,ai,author}=excerpt;
    closeExcerpt();
    if(action==="reply"){
      if(say.disabled||say.readOnly)return;
      if(!say.value&&!cardRef)draftAudience=audience;
      cardRef=(author.slice(0,40)+(ai?" · AI":"")+" — "+text.slice(0,180)).replace(/\s+/g," ");
      $("quote").querySelector("span").textContent=cardRef;
      $("quote").hidden=false;
      say.focus();
      return;
    }
    if(action==="think")return think(text);
    if(!editor.hidden)return announce("Finish your open card first.");
    openView("canvas");
    openNote(action);
    draft.value=text.slice(0,850);
    aiDraft=ai;
    $("draftMark").textContent=ai?"AI":"";
    draft.focus();
    if(text.length>850)announce("Trimmed to 850 characters. Review before sharing.");
  };
  function decorateMessage(row,item,message,pinKind,pin){
    message.className="richMessage";
    if(row.text.includes("```")){
      message.replaceChildren();
      row.text.split("```").forEach((part,i)=>{
        message.append(i%2?el("pre",part.replace(/^[\w-]*\n/,"")):document.createTextNode(part));
      });
    }
    const previous=messages.filter(r=>(r.channel||"general")===channel);
    const prior=previous[previous.indexOf(row)-1];
    if(prior?.name===row.name&&prior.role===row.role&&prior.audience===row.audience&&row.time-prior.time<180000&&!row.request)item.classList.add("continuation");
    item.dataset.message=row.id;
    const grip=el("button","⠿","dragMessage");
    grip.setAttribute("aria-label","Move message to canvas");
    grip.title="Drag onto the canvas or click to pin";
    grip.onclick=()=>pin.click();
    grip.draggable=true;
    grip.ondragstart=e=>{
      if(!editor.hidden||row.text.length>850||pinned.has(String(row.id))||config.secure){e.preventDefault();return}
      drag={id:uid(),row,kind:pinKind.value};
      e.dataTransfer.setData("application/x-piper-message",drag.id);
      e.dataTransfer.effectAllowed="copy";
      openView("canvas");
    };
    grip.ondragend=()=>{drag=null;clearDrop()};
    if(!config.secure&&row.text.length<=850)item.querySelector(".messageActions").append(grip);
  }
  area.addEventListener("dragover",e=>{
    if(!drag||!e.dataTransfer.types.includes("application/x-piper-message"))return;
    e.preventDefault();
    area.classList.add("dragging");
    const pos=snapDrop(e);
    const ghost=$("ghost");
    ghost.hidden=false;
    ghost.style.left=stage.x()+(pos.x+W/2)*stage.scaleX()+"px";
    ghost.style.top=stage.y()+(pos.y+H/2)*stage.scaleY()+"px";
  });
  area.addEventListener("drop",e=>{
    if(!drag||e.dataTransfer.getData("application/x-piper-message")!==drag.id||!editor.hidden)return;
    e.preventDefault();
    const {row,kind}=drag;drag=null;clearDrop();
    const added=appendPin(kind,row.text,row.role==="ai",null,snapDrop(e));
    if(added){pinned.set(String(row.id),added.id);onCanvasDraw();}
  });
  function openView(next) {
    view = next;
    toggle(!compact.matches);
    PiperMotion.enter(next==="canvas"?stageRoot:$(next),10,0);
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
    closeExcerpt();
    if (say.disabled) {
      $("channelSelect").value = channel;
      return;
    }
    drafts.set(channel, { text: say.value, ref: cardRef, draftAudience });
    channel = next;
    if (revision >= 0 && !demo && !config.secure && !join.open) scheduleSync();
    $("channelSelect").value = channel;
    $("channelTitle").textContent = channel;
    $("channels")
      .querySelectorAll("button")
      .forEach((b) =>
        b.setAttribute("aria-pressed", String(b.dataset.channel === channel)),
      );
    typingUntil = 0;
    say.value = drafts.get(channel)?.text || "";
    draftAudience =
      say.value || drafts.get(channel)?.ref
        ? drafts.get(channel).draftAudience
        : audience;
    if (!config.secure) say.placeholder = "Message #" + channel;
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
    const shortcuts = $("cardJump");
    shortcuts.hidden = true;
    for (const button of shortcuts.querySelectorAll("[data-jump]")) {
      const kind = button.dataset.jump;
      const matches = board.cards.filter(c => c.kind === kind);
      button.hidden = !matches.length;
      if (!matches.length) continue;
      shortcuts.hidden = false;
      button.textContent = matches.length + " " + kind.toLowerCase() + (matches.length === 1 ? "" : "s");
      button.title = "Go to the next " + kind.toLowerCase() + " on the canvas";
      button.onclick = () => {
        if (!editor.hidden) return announce("Finish your open card first.");
        const index = (matches.findIndex(c => c.id === selected) + 1) % matches.length;
        openView("canvas");
        select(matches[index].id);
        fit();
        announce(kind + " " + (index+1) + " of " + matches.length);
      };
    }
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
      const block = el("div", "", "artifactItem");
      block.append(link);
      if (["Decision", "Action"].includes(card.kind)) {
        const tool = el(
          "button",
          card.kind === "Decision"
            ? "+ Follow-up action"
            : PiperFlow.status(card.result) + " · Record check",
          "cardTool",
        );
        tool.onclick = () =>
          editAction(
            card.kind === "Action" ? card : null,
            card.kind === "Decision"
              ? card
              : board.cards.find((c) => c.id === card.parent),
          );
        block.append(tool);
      }
      if (card.proof) block.append(el("p", card.proof));
      return block;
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
    updateReport();
    $("downloadNotes").disabled = !cards.length;
  }
  $("downloadNotes").onclick = () => {
    const note = [
      PiperFlow.markdown(report()),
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
  const observations = new Map();
  const copies = [];
  function think(context) {
    PiperFlow.think(context, "Draft in chat", (question) => {
      say.value += (say.value ? "\n" : "") + question;
      if (panel.hidden) toggle(true);
      say.focus();
      status("Unsent · Review your question before sending.");
    });
  }
  $("quiet").onclick = () => think(board.title + " · #" + channel);
  function previewChecks() {
    const checks = [];
    if (demo) {
      for (const [id, text] of [
        ["save", "Save a current draft"],
        ["guard", "Reject an older version and keep the draft"],
        ["retry", "Try a silent retry with the latest version"],
      ])
        checks.push(observations.get(id) || { status: "Untested", text });
      checks.push({
        status: "Untested",
        text: "Real clients, persistence and concurrent writes",
      });
    }
    return checks;
  }
  function report() {
    const checks = [...PiperFlow.actionRows(board.cards, true), ...previewChecks()];
    const cards = (kind) =>
      board.cards
        .filter((c) => c.kind === kind)
        .map((c) => (c.ai ? "AI suggestion · " : "") + c.text);
    const data = PiperFlow.summary(
      board.title,
      cards("Decision"),
      cards("Question"),
      checks,
      demo
        ? "Simulation only · Save feature includes these checks and shared cards."
        : "Shared actions are participant reports. Confirm evidence before publishing.",
    );
    data.simulation = demo;
    return data;
  }
  function updateReport() {
    $("featureReport").replaceChildren(PiperFlow.overview(report(), report));
  }
  function observe(id, status, text) {
    observations.set(id, { status, text });
    updateReport();
  }
  function appendPin(kind, text, ai = false, parent = null, point = null) {
    if (!editor.hidden) {
      status("Finish your open card first.");
      return;
    }
    select(parent);
    placement=point;
    const count = board.cards.length;
    add(kind, text, ai);
    return board.cards.length > count ? board.cards.at(-1) : null;
  }
  function editAction(card, parent) {
    const popup = PiperFlow.dialog(card ? "Record check" : "+ Action");
    const action = el("textarea", "");
    action.placeholder = "What must be verified? Include the owner if known.";
    action.maxLength = 850;
    action.setAttribute("aria-label", "Action");
    action.value = card?.text || "";
    const outcome = el("select", "");
    outcome.setAttribute("aria-label", "Result");
    for (const [name, id] of [
      ["Untested", ""],
      ["Reported pass", "pass"],
      ["Failed", "fail"],
    ])
      outcome.add(new Option(name, id));
    outcome.value = card?.result || "";
    const proof = el("textarea", "");
    proof.maxLength = 350;
    proof.value = card?.proof || "";
    proof.placeholder = "Test, observation or evidence link";
    proof.setAttribute("aria-label", "Evidence");
    const save = el("button", "Save shared action", "flowPrimary");
    const error = el("p", "");
    error.setAttribute("role", "alert");
    function change() {
      proof.hidden = !outcome.value;
      save.disabled =
        !action.value.trim() || (!!outcome.value && !proof.value.trim());
    }
    change();
    action.oninput = proof.oninput = outcome.onchange = change;
    const before = JSON.stringify(card);
    save.onclick = () => {
      if (!editor.hidden) {
        error.textContent = "Finish your open canvas card first.";
        return;
      }
      if (
        (card &&
          JSON.stringify(board.cards.find((c) => c.id === card.id)) !==
            before) ||
        (parent && !board.cards.some((c) => c.id === parent.id))
      ) {
        error.textContent =
          "The card changed. Reopen it to review the latest version.";
        return;
      }
      if (card) {
        snapshot();
        const current = board.cards.find((c) => c.id === card.id);
        current.text = action.value.trim();
        current.edited = true;
        delete current.result;
        delete current.proof;
        if (outcome.value)
          Object.assign(current, {
            result: outcome.value,
            proof: proof.value.trim(),
          });
        draw();
      } else {
        const added = appendPin("Action", action.value, false, parent?.id);
        if (!added) {
          error.textContent = "Canvas full. Save or remove a card first.";
          return;
        }
        if (outcome.value)
          Object.assign(added, {
            result: outcome.value,
            proof: proof.value.trim(),
          });
        draw();
      }
      popup.close();
    };
    popup.append(
      el(
        "p",
        parent
          ? "For “" + parent.text + "”"
          : "Visible on the shared canvas. Reported passes and failures require evidence. Team Desk tracks local runs separately.",
      ),
      action,
      outcome,
      proof,
      error,
      save,
    );
    popup.showModal();
    action.focus();
  }
  $("addCheck").onclick = () => editAction();
  $("saveFeature").onclick = () => {
    const checks = previewChecks();
    if (board.cards.length + checks.length > 100) {
      alert(
        "Make room for four preview checks or use Save on the canvas to export just your cards.",
      );
      return;
    }
    const top = Math.min(
      49000,
      Math.max(0, ...board.cards.map((c) => c.y)) + 210,
    );
    const cards = checks.map(({ text, status }, i) => ({
      id: uid(),
      parent: null,
      kind: "Action",
      ai: false,
      source: "Context",
      text: "Simulation only · " + text,
      x: 295 * (i % 2),
      y: top + 210 * Math.floor(i / 2),
      ...(status === "Untested"
        ? {}
        : {
            result: status === "Verified" ? "pass" : "fail",
            proof: "Scripted preview in Space",
          }),
    }));
    saveBoard({ ...board, cards: [...board.cards, ...cards] });
  };
  $("reviewResults").onclick = () => openView("files");
  $("probeRetry").onclick = () => {
    const results = PiperFlow.retryProbe();
    const ask = el("button", "Think aloud");
    ask.onclick = () => think(results[1]);
    $("probeResult").replaceChildren(
      el("strong", "Isolated example · No live writes"),
      ...results.map((s) => el("p", s)),
      ask,
    );
    PiperMotion.enter($("probeResult"));
    observe("retry", "Failed", results[1] + " (simulated unsafe client)");
  };
  function preserveDraft(user, field, current) {
    const copy = { user, text: field.value, current };
    if (
      copies.some(
        (c) => c.user === user && c.text === copy.text && c.current === current,
      )
    )
      return;
    copies.push(copy);
    $("copies").hidden = false;
    const row = el("div", "", "flowBar");
    const download = el("button", "Download copy");
    download.hidden = !!config.secure;
    download.onclick = () => PiperFlow.download(copy.text, "draft.txt");
    row.append(
      el("span", user + " · v" + current + " · " + copy.text),
      download,
    );
    $("copyList").prepend(row);
  }
  function resetDemo() {
    let version = 7, sequence = 0;
    const log = $("requestLog"),
      tabs = document.querySelector(".tabsDemo");
    observations.clear();
    $("probeResult").replaceChildren();
    log.replaceChildren();
    tabs.replaceChildren();
    $("serverTitle").textContent = "Launch plan";
    $("versionNo").textContent = "v7";
    function record(user, text, style) {
      const row = el("div", "", style);
      row.append(el("span", ++sequence + " · " + user + " · PATCH /title"), el("strong", text));
      log.querySelector("p")?.remove();
      log.append(row);
      if (log.childElementCount > 5) log.firstElementChild.remove();
    }
    ["Maya", "Leo"].forEach((user, i) => {
      let current = version,
        compared;
      const form = el("form", ""),
        field = el("input", ""),
        label = el("label", user + "’s tab"),
        send = el("button", "Save"),
        info = el("small", "Draft · v7"),
        comparison = el("div", "", "compareBox");
      comparison.hidden = true;
      field.id = "draftTab" + i;
      label.htmlFor = field.id;
      field.required = true;
      field.maxLength = 60;
      field.value = i ? "Launch checklist" : "Launch plan — Q4";
      function setAction(action) {
        send.textContent = action;
        send.setAttribute("aria-label", action + " · " + user + "’s tab");
      }
      setAction("Save");
      form.append(label, info, field, send, comparison);
      function compare() {
        compared = version;
        comparison.hidden = false;
        const keep = el("button", "Keep a copy");
        keep.type = "button";
        keep.onclick = () => {
          preserveDraft(user, field, current);
          info.textContent = "Private copy kept";
        };
        comparison.replaceChildren(
          el("strong", "Saved · v" + version),
          el("span", $("serverTitle").textContent),
          el("strong", "Your draft · v" + current),
          el("span", field.value),
          el(
            "p",
            "Use latest keeps a private copy in this tab before replacing your draft. This demo has both titles. A 412 alone gives only the version.",
          ),
          keep,
        );
        setAction("Use latest");
      }
      field.oninput = () => {
        if (!comparison.hidden)
          comparison.querySelectorAll("span")[1].textContent = field.value;
        else if (current === version) info.textContent = "Draft · v" + current;
      };
      form.onsubmit = (e) => {
        e.preventDefault();
        if (!comparison.hidden) {
          if (compared !== version) {
            compare();
            info.textContent = "Changed again · compare v" + version;
            return;
          }
          preserveDraft(user, field, current);
          field.value = $("serverTitle").textContent;
          current = version;
          info.textContent = "Copy kept · loaded v" + version;
          comparison.hidden = true;
          comparison.replaceChildren();
          setAction("Save");
          form.dataset.state = "";
          return;
        }
        if (form.dataset.state === "conflict") {
          compare();
          return;
        }
        if (current !== version) {
          info.textContent = "Conflict · draft kept";
          form.dataset.state = "conflict";
          record(user, "412  Stale version", "conflict");
          observe(
            "guard",
            "Verified",
            "Simulated stale save · 412, draft retained at v" + current,
          );
          setAction("Compare");
          return;
        }
        current = ++version;
        $("serverTitle").textContent = field.value;
        $("versionNo").textContent = "v" + version;
        info.textContent = "Saved · v" + version;
        form.dataset.state = "success";
        record(user, "200  Saved v" + version, "success");
        observe(
          "save",
          "Verified",
          "Simulated current save · 200, version " + version,
        );
      };
      tabs.append(form);
    });
    log.append(el("p", "Save a draft to see the response."));
    updateReport();
  }
  $("simulation").hidden = !demo;
  $("appHost").hidden = demo;
  if (demo) {
    resetDemo();
    $("restart").onclick = () => {
      if (
        confirm(
          "Reset both tabs and test results? Download any drafts you need first. Private copies stay in this tab.",
        )
      )
        resetDemo();
    };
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
    const members = [...names, ...(enabled ? ["Piper", ...(config.handles || [])] : [])];
    const key = JSON.stringify(members);
    if ($("roster").dataset.list !== key) {
      $("roster").dataset.list = key;
      $("roster").replaceChildren(
        ...members.map((n) => {
          const person = el("div", "");
          if (n === "Piper" || config.handles?.includes(n)) {
            const icon = new Image(24, 24);
            icon.src = logo;
            icon.alt = "";
            icon.dataset.piper = "";
            const mention=el("button",n);
            mention.title="Mention @"+n;
            mention.onclick=()=>{say.value="@"+n+" "+say.value; say.focus()};
            person.append(icon, mention, el("small", "AI"));
          } else person.append(face(n), el("span", n));
          return person;
        }),
      );
    }
    const typing = state.people
      .filter((p) => p.typing && !p.me && p.channel === channel)
      .map((p) => p.name);
    $("activity").textContent = [
      state.busy ? "AI is replying…" : "",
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
    const lastId = messages.filter(r => (r.channel || "general") === channel).at(-1)?.id;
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
        el("strong", ai ? row.name+" · AI" : row.name),
        el(
          "time",
          new Date(row.time).toLocaleTimeString([], {
            hour: "numeric",
            minute: "2-digit",
          }),
        ),
      );
      if (config.secure && row.audience)
        body.append(el("small", row.audience, "chatAudience"));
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
      for (const part of row.text.split(/(@[A-Za-z][A-Za-z0-9_]*\b)/gi))
        message.append(
          ["Piper",...(config.handles||[])].some(n=>part.toLowerCase()==="@"+n.toLowerCase())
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
      const pinKind = el("select", "", "pinKind");
      pinKind.ariaLabel = "Pin as";
      const choice = ai ? "Idea" : "Comment";
      pinKind.add(new Option("Pin as…", choice));
      for (const kind of ["Decision", "Question", "Action", "Comment", "Idea"])
        pinKind.add(new Option(kind, kind));
      pinKind.hidden = row.text.length > 850;
      const linked = () =>
        board.cards.find((c) => c.id === pinned.get(String(row.id)));
      if (linked()) {
        pin.textContent = "View on canvas";
        pinKind.hidden = true;
      }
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
          openNote(pinKind.value);
          draft.value = row.text.slice(0, 850);
          aiDraft = ai;
          $("draftMark").textContent = ai ? "✦ AI" : "";
          announce("Review this excerpt before placing it.");
          return;
        }
        const count = board.cards.length;
        appendPin(pinKind.value, row.text, ai);
        if (board.cards.length > count) {
          pinned.set(String(row.id), board.cards.at(-1).id);
          pin.replaceChildren(pinIcon, "View on canvas");
          pinKind.hidden = true;
        }
      };
      const tools=el("div","","messageActions");
      tools.append(pin, pinKind);
      body.append(tools);
      item.append(body);
      decorateMessage(row,item,message,pinKind,pin);
      content.push(item);
    }
    const distance=thread.scrollHeight-thread.scrollTop;
    const wasFocused=thread.contains(document.activeElement);
    const focusId=document.activeElement.closest("article")?.dataset.message;
    const focusClass=document.activeElement.className;
    thread.replaceChildren(...content);
    if(!end)thread.scrollTop=thread.scrollHeight-distance;
    if(wasFocused&&focusId)content.find(node=>node.dataset.message===focusId)?.querySelector(focusClass==="pinKind"?".pinKind":"button")?.focus({preventScroll:true});
    if (lastId && lastId !== rows.at(-1)?.id && end) PiperMotion.enter(thread.lastElementChild);
    if (end || rows.at(-1)?.name === name)
      thread.scrollTop = thread.scrollHeight;
  }
  onCanvasDraw = () => {
    for (const action of thread.querySelectorAll("button[data-message-id]")) {
      const id = pinned.get(action.dataset.messageId);
      if (id && action.nextElementSibling)
        action.nextElementSibling.hidden = board.cards.some((c) => c.id === id);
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
    if (config.secure) {
      const popup = PiperFlow.dialog("Unsynced copy");
      popup.append(el("pre", JSON.stringify(backup?.cards, null, 2)));
      popup.showModal();
      return;
    }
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
  // Notifications carry only a cursor. The single sync loop owns all state changes.
  let listening = false, pendingUpdate = false, typingTimer;
  async function listen(sequence) {
    if (listening || demo || config.secure || !Number.isSafeInteger(sequence)) return;
    listening = true;
    try {
      const response = await fetch("/updates", {
        method: "POST",
        headers: { "X-Space": key, "Content-Type": "application/json" },
        body: JSON.stringify({ sid, sequence }),
        signal: AbortSignal.timeout(8000),
      });
      if (!response.ok) return;
      const update = await response.json();
      if (update.sequence !== sequence) {
        if (working) pendingUpdate = true;
        else scheduleSync();
      } else if (!working) scheduleSync();
    } catch {
      // The normal heartbeat recovers from proxies that drop long polls.
    } finally {
      listening = false;
    }
  }
  function scheduleSync(delay = 0) {
    clearTimeout(timerId);
    timerId = setTimeout(sync, delay);
  }
  async function sync() {
    if (demo) return;
    if (working) { pendingUpdate = true; return; }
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
      if (config.secure) {
        audience = state.session;
        if (!say.value && !cardRef) draftAudience = audience;
        $("say").placeholder = state.mode.startsWith("Live")
          ? "Send to " + state.mode.slice(7) + "…"
          : state.mode === "Connecting"
            ? "Waiting for connection…"
            : "Write a local note…";
        $("say").readOnly = state.mode === "Connecting";
        $("sendLine").ariaLabel = state.mode.startsWith("Live")
          ? "Send to paired device"
          : "Save local note";
        $("invite").textContent = state.conflicts
          ? "Devices (" + state.conflicts + ")"
          : "Devices";
      }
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
        draftAudience = audience;
        say.disabled = false;
        $("sendLine").disabled = false;
        clearRef();
        say.focus();
      }
      status(
        state.cards && deferred
          ? "Canvas updates waiting for your edit"
          : config.secure
            ? state.mode +
              (state.conflicts
                ? " · " + state.conflicts + " conflicts · Open Devices"
                : " · Encrypted locally")
            : (config.feature ? config.feature + " · Synced · " : "") + agent,
      );
      if (!config.secure && Number.isSafeInteger(state.sequence)) {
        listen(state.sequence);
        if (!deferred) wait = 5500;
      }
      if (queue.length || pendingUpdate) wait = 0;
      pendingUpdate = false;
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
    scheduleSync(wait);
  }
  function enqueue(action) {
    queue.push(action);
    scheduleSync();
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
    if (!say.value && !cardRef) draftAudience = audience;
    const wasTyping = Date.now() < typingUntil;
    typingUntil = say.value ? Date.now() + 3200 : 0;
    if (!demo && !config.secure) {
      clearTimeout(typingTimer);
      if (wasTyping !== !!typingUntil) scheduleSync();
      if (typingUntil) typingTimer = setTimeout(() => scheduleSync(), 3250);
    }
  };
  say.onkeydown = (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      $("speak").requestSubmit();
    }
  };
  $("speak").onsubmit = (e) => {
    e.preventDefault();
    if (say.disabled || say.readOnly) return;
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
      if (message.split("\n").slice(message.startsWith("↳ ")?1:0).join(" ").toLowerCase().includes("@piper"))
        status("Preview only · Start a hosted space for live AI.");
    } else {
      if (
        config.secure &&
        audience &&
        draftAudience !== audience &&
        !confirm(
          "This draft was written before the current live session. Share it with the connected teammate?",
        )
      )
        return;
      say.disabled = true;
      $("sendLine").disabled = true;
      enqueue({
        channel,
        ...(config.secure ? { session: audience } : {}),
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
    if (config.secure) return;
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
    if (config.feature)
      $("saveFeature").parentElement.nextElementSibling.textContent =
        "Linked to Team Desk · " +
        config.feature +
        ". Shared cards sync automatically. Save feature downloads an extra copy.";
    $("disclosure").textContent =
      (config.feature
        ? "Linked to " +
          config.feature +
          ". The host retains shared cards, their history and editor names. "
        : "") +
      "Everyone here sees the conversation and canvas. " +
      (enabled
        ? "Mention " + ["@piper",...(config.handles||[]).map(n=>"@"+n)].join(" or ") + " to share the last 12 messages in this channel and 12 most recently added cards with the host’s " +
          config.space +
          " model. An invited teammate’s profile is included when you mention it."
        : "The host hasn’t enabled AI.") +
      " Display names are unverified.";
    if (location.hostname === "127.0.0.1")
      $("invite").textContent = "Local link";
    $("joinForm").onsubmit = (e) => {
      e.preventDefault();
      name = $("nickname").value.trim();
      if (!name || ["piper", "space",...(config.handles||[]).map(n=>n.toLowerCase())].includes(name.toLowerCase())) {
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
