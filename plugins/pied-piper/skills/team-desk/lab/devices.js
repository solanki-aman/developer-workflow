(() => {
  "use strict";
  if (!config.secure) return;
  const { element: node, dialog } = PiperFlow;
  const invite = $("invite");
  invite.textContent = "Devices";
  document.body.classList.add("protectedSpace");
  $("nickname").value = config.device;
  $("nickname").readOnly = true;
  $("disclosure").textContent =
    "Encrypted on this device. No cloud AI, public link or automatic sharing. Open Devices to verify a teammate and choose what to send.";
  $("saveFeature").parentElement.nextElementSibling.textContent =
    "Cards stay encrypted here. Use Devices for a private handoff.";
  $("saveFeature").textContent = "Devices";
  $("joinForm").querySelector("button").textContent = "Open Space";
  $("backup").textContent = "Inspect unsynced copy";
  $("say").spellcheck = false;
  $("say").autocomplete = "off";
  $("menu").querySelector(".muted").textContent =
    "Changes are stored in the local encrypted Space.";
  $("say").placeholder = "Write a local note…";
  const cardText = (c, k) =>
    c
      ? (c.ai ? "AI · " : "") +
        c.kind +
        " · " +
        c.text +
        (c.proof ? " · " + c.result + " · " + c.proof : "")
      : "Deleted card · " + k.slice(0, 10);
  async function call(action, body = {}) {
    const r = await fetch("/devices", {
      method: "POST",
      headers: {
        "X-Space": location.hash.slice(1),
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ action, ...body }),
    });
    const result = await r.json();
    if (!r.ok) throw Error(result.error || "Couldn’t complete this request.");
    return result;
  }
  function devices() {
    const pane = dialog("Devices"),
      content = node("div", "", "deviceContent"),
      error = node("p", "");
    pane.classList.add("devices");
    error.setAttribute("role", "alert");
    pane.append(content, error);
    pane.showModal();
    const para = (text) => node("p", text);
    const heading = (text) => node("h3", text);
    const button = (label, handler, primary = false) => {
      const b = node("button", label, primary ? "flowPrimary" : "");
      b.type = "button";
      b.onclick = async () => {
        b.disabled = true;
        error.textContent = "";
        try {
          await handler();
        } catch (e) {
          error.textContent = e.message || "Check the update and try again.";
        } finally {
          b.disabled = false;
        }
      };
      return b;
    };
    const bar = (...children) => {
      const group = node("div", "", "flowBar");
      group.append(...children);
      return group;
    };
    const show = (...elements) => {
      content.replaceChildren(...elements);
      pane.scrollTop = 0;
      error.textContent = "";
    };
    const back = () => button("Back to devices", () => home());
    const field = (label, value = "") => {
      const area = node("textarea", "");
      area.setAttribute("aria-label", label);
      area.readOnly = !!value;
      area.value = value;
      area.placeholder = label;
      area.spellcheck = false;
      area.maxLength = 2048;
      return area;
    };
    const copy = (value) => {
      const area = field("Pairing text", value);
      const b = button("Copy", async () => {
        try {
          await navigator.clipboard.writeText(value);
          b.textContent = "Copied";
        } catch {
          area.select();
        }
      });
      return bar(area, b);
    };
    function compare(result) {
      const checkbox = node("input", "");
      checkbox.type = "checkbox";
      const label = node("label", "", "checkCard");
      label.append(
        checkbox,
        node(
          "span",
          "I compared the code with " +
            result.name +
            " using a separate trusted conversation.",
        ),
      );
      const accept = button(
        "Confirm device",
        async () => {
          await call("confirm", { code: result.match });
          await home("Device verified. No data has been sent.");
        },
        true,
      );
      accept.disabled = true;
      checkbox.onchange = () => (accept.disabled = !checkbox.checked);
      show(
        heading("Verify " + result.name),
        ...(result.token
          ? [para("Send your reply to the inviter first."), copy(result.token)]
          : []),
        para(
          "Both devices must show the same code. Names are self-reported. If anything differs, close this dialog.",
        ),
        node("output", result.match, "matchCode"),
        label,
        bar(back(), accept),
      );
    }
    async function create() {
      const { token } = await call("invite"),
        area = field("Paste their reply");
      show(
        heading("Invite one teammate"),
        para(
          "Share this single-use invitation through an approved channel. It expires in 15 minutes. Both devices must open the same feature ID.",
        ),
        copy(token),
        area,
        bar(
          back(),
          button(
            "Compare codes",
            async () => compare(await call("reply", { code: area.value })),
            true,
          ),
        ),
      );
    }
    function join() {
      const area = field("Paste invitation");
      show(
        heading("Accept an invitation"),
        para(
          "Only use an invitation you expected. It includes a device key and a display name.",
        ),
        area,
        bar(
          back(),
          button(
            "Create reply",
            async () => compare(await call("join", { code: area.value })),
            true,
          ),
        ),
      );
      area.focus();
    }
    function select(peer, state) {
      const list = node("div", "", "pickCards");
      for (const [key, c] of Object.entries(state.cards)) {
        const label = node("label", "", "checkCard"),
          check = node("input", "");
        check.type = "checkbox";
        check.value = key;
        check.disabled = Object.hasOwn(state.conflicts, key);
        label.append(check, node("span", cardText(c, key)));
        list.append(label);
      }
      const save = button(
        "Download encrypted update",
        async () => {
          const keys = [...list.querySelectorAll(":checked")].map(
            (i) => i.value,
          );
          const { file } = await call("export", {
            peer: peer.id,
            revision: state.revision,
            keys,
          });
          PiperFlow.download(file, "feature-update.piper");
          await home(
            "Encrypted for " +
              peer.name +
              ". Transfer the file through an approved company channel.",
          );
        },
        true,
      );
      save.disabled = true;
      list.onchange = () => (save.disabled = !list.querySelector(":checked"));
      show(
        heading("Send to " + peer.name + " · " + peer.fingerprint),
        para(
          "Choose cards and their evidence. No chat, private drafts or previous card text is included. Resolve conflicts before exporting.",
        ),
        list,
        bar(back(), save),
      );
    }
    function handoff(state) {
      const list = node("div", "", "pickCards");
      const review = button(
        "Preview local copy",
        async () => {
          const keys = [...list.querySelectorAll(":checked")].map(
            (i) => i.value,
          );
          const info = await call("previewDesk", {
            revision: state.revision,
            keys,
          });
          const contents = node("div", "", "pickCards");
          for (const e of info.entries)
            contents.append(node("div", e.kind + " · " + e.text, "checkCard"));
          const approve = node("input", "");
          approve.type = "checkbox";
          const consent = node("label", "", "checkCard");
          consent.append(
            approve,
            node(
              "span",
              "I approve copying this text to the unencrypted local Team Desk journal.",
            ),
          );
          const send = button(
            "Copy to Team Desk",
            async () => {
              if (!approve.checked) return;
              const r = await call("copyDesk", {
                token: info.token,
                consent: true,
              });
              await home(
                r.copied +
                  " new items copied to Team Desk. Existing items were skipped.",
              );
            },
            true,
          );
          send.disabled = true;
          approve.onchange = () => (send.disabled = !approve.checked);
          show(
            heading("Review local copy · " + info.feature),
            para(
              "Anyone with journal access can read this copy. It can appear in agent context and PR drafts. Revoking a device will not erase it.",
            ),
            contents,
            consent,
            bar(back(), send),
          );
        },
        true,
      );
      review.disabled = true;
      for (const [id, c] of Object.entries(state.cards)) {
        if (
          !c ||
          !["Decision", "Question", "Action"].includes(c.kind) ||
          Object.hasOwn(state.conflicts, id)
        )
          continue;
        const pick = node("input", "");
        pick.type = "checkbox";
        pick.value = id;
        const label = node("label", "", "checkCard");
        label.append(pick, node("span", c.kind + " · " + c.text));
        list.append(label);
      }
      list.onchange = () => (review.disabled = !list.querySelector(":checked"));
      show(
        heading("Hand off to Team Desk"),
        para(
          "Select up to 20 resolved decisions, questions or actions. Only their text and type are copied. Actions start untested. Chat, proof and device details stay here.",
        ),
        list.children.length
          ? list
          : para("Pin a decision, question or action first."),
        bar(back(), review),
      );
    }
    function receive() {
      const file = node("input", "");
      file.type = "file";
      file.accept = ".piper";
      file.setAttribute("aria-label", "Encrypted update");
      const inspect = button(
        "Review update",
        async () => {
          const item = file.files[0];
          if (!item || item.size > 2000000)
            throw Error("Select a .piper file up to 2 MB.");
          const preview = await call("inspect", { file: await item.text() });
          const list = node("div", "", "pickCards");
          for (const [k, c] of Object.entries(preview.rows))
            list.append(node("div", cardText(c, k), "checkCard"));
          show(
            heading(
              "Update from " + preview.name + " · " + preview.fingerprint,
            ),
            para(
              "Independent edits merge. You choose between competing versions.",
            ),
            list,
            bar(
              back(),
              button(
                "Apply update",
                async () => {
                  await call("apply", { id: preview.id });
                  await home("Update processed. Older revisions are ignored.");
                },
                true,
              ),
            ),
          );
        },
        true,
      );
      show(
        heading("Open encrypted update"),
        para("Verify the sender and preview the cards on this device."),
        file,
        bar(back(), inspect),
      );
    }
    function live(peer, state) {
      const [role, local, remote, port] = state.route;
      show(
        heading("Live with " + peer.name + " · " + peer.fingerprint),
        para(
          "Only continue if your company approved this route and audience. Both teammates must start the link.",
        ),
        node("pre", role + " · " + local + " ↔ " + remote + " · TCP " + port),
        para(
          "Shares the whole canvas, including previously imported cards, deletions, future edits, typing activity and new messages across all channels. Existing chat and Think Aloud notes stay here.",
        ),
        bar(
          back(),
          button(
            "Start live sharing",
            async () => {
              await call("start", { peer: peer.id, revision: state.revision });
              await home(
                "Waiting for the other device. Stops after 60 seconds without a connection.",
              );
            },
            true,
          ),
        ),
      );
    }
    async function home(message) {
      const state = await call("status");
      const top = node("div", "", "secureSummary");
      top.append(
        node("small", config.feature + "  /  " + state.mode),
        heading("Your encrypted Space"),
        para(
          message ||
            (state.route
              ? "Live sharing requires verification and consent on both devices."
              : "Offline by default. No live network route enabled."),
        ),
      );
      show(top);
      if (state.live)
        content.append(
          button(
            "Stop live sharing",
            async () => {
              await call("stop");
              await home("Live sharing stopped.");
            },
            true,
          ),
        );
      else
        content.append(
          bar(
            button("Invite teammate", create, true),
            button("Accept invitation", join),
            button("Open update", receive),
            button("Hand off to Team Desk", () => handoff(state)),
          ),
        );
      for (const [k, variants] of Object.entries(state.conflicts)) {
        content.append(
          heading("Choose a version"),
          para(
            "The first version is on your canvas. Your choice replaces the others. Share the result to reconcile devices.",
          ),
        );
        for (const [index, c] of variants.entries()) {
          content.append(
            node("div", cardText(c, k), "checkCard"),
            button("Keep version " + (index + 1), async () => {
              await call("resolve", {
                key: k,
                index,
                revision: state.revision,
              });
              await home("Version saved.");
            }),
          );
        }
      }
      content.append(heading("Verified devices"));
      if (!state.peers.length)
        content.append(
          para(
            "No devices paired. The address of this tab is private. Never send it to another person.",
          ),
        );
      for (const peer of state.peers) {
        const item = node("section", "", "peerCard");
        item.append(
          node("strong", peer.name),
          node("small", "Device · " + peer.fingerprint),
        );
        const actions = bar(button("Send update", () => select(peer, state)));
        if (state.route && !state.live)
          actions.append(button("Go live", () => live(peer, state)));
        actions.append(
          button("Revoke", async () => {
            if (
              confirm(
                "Disconnect " +
                  peer.name +
                  " and reject future updates? Copies they already received remain readable.",
              )
            ) {
              await call("revoke", { peer: peer.id });
              await home("Device removed.");
            }
          }),
        );
        item.append(actions);
        content.append(item);
      }
      content.append(button("Refresh status", () => home()));
    }
    home().catch(() => (error.textContent = "Unable to open device settings."));
  }
  invite.onclick = devices;
  $("saveFeature").onclick = devices;
})();
