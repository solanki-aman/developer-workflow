// Apply the preference before the first paint, including in the offline canvas.
(() => {
  const key = "pied-piper.appearance";
  const media = matchMedia("(prefers-color-scheme: dark)");
  const icons = {
    system: "M3 4h18v13H3zM8 21h8m-4-4v4",
    light:
      "M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5M17.5 17.5 19 19M5 19l1.5-1.5M17.5 6.5 19 5",
    dark: "M21 14a9 9 0 0 1-11-11A9.15 9.15 0 1 0 21 14Z",
  };
  let preference;
  function apply(choice) {
    preference = Object.hasOwn(icons, choice) ? choice : "system";
    const scheme =
      preference === "system" ? (media.matches ? "dark" : "light") : preference;
    document.querySelectorAll("[data-mode]").forEach((button) => {
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.mode === preference),
      );
    });
    if (document.documentElement.dataset.theme === scheme) return;
    document.documentElement.dataset.theme = scheme;
    document
      .querySelector('meta[name="theme-color"]')
      ?.setAttribute("content", scheme === "dark" ? "#0b1730" : "#f6f9ff");
    window.dispatchEvent(new Event("piper-theme"));
  }
  try {
    preference = localStorage.getItem(key);
  } catch {}
  apply(preference);
  media.addEventListener("change", () => apply(preference));
  window.addEventListener("storage", (e) => {
    if (e.key === key || e.key === null) apply(e.newValue);
  });
  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".appearance").forEach((group) => {
      for (const [mode, path] of Object.entries(icons)) {
        const button = document.createElement("button");
        button.type = "button";
        button.dataset.mode = mode;
        button.title =
          mode === "system"
            ? "Use device theme"
            : mode === "dark"
              ? "Dark mode"
              : "Light mode";
        button.setAttribute("aria-label", button.title);
        button.innerHTML =
          '<svg width="17" height="17" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="' +
          path +
          '"/></svg>';
        button.onclick = () => {
          apply(mode);
          try {
            localStorage.setItem(key, mode);
          } catch {}
        };
        group.append(button);
      }
    });
    apply(preference);
  });
})();
function engraving(i) {
  const paths = [
    "M5 5h14M12 5v15m-3 0h6",
    "M9.3 9a2.9 2.9 0 1 1 4.6 2.3c-1.3.9-1.9 1.2-1.9 2.7m0 3h.01M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0",
    "M9 18h6m-5 3h4M8 15c0-3-3-3-3-7a7 7 0 0 1 14 0c0 4-3 4-3 7Z",
    "M12 2l4.5 4.5L12 11 7.5 6.5ZM6 9l4.5 4.5L6 18l-4.5-4.5ZM18 9l4.5 4.5L18 18l-4.5-4.5ZM9 18l3 3 3-3",
    "M5 4h14q2 0 2 2v10q0 2-2 2H9l-6 4V6q0-2 2-2ZM7 9h10M7 13h6",
    "M7 7l-5 5 5 5m10-10 5 5-5 5M14 4l-4 16",
    "M8 12l3 3 6-6M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0",
    "M5 4h14v17H5zM9 2h6v4H9zM9 11h6m-6 5h4",
    "M3 3h7v7H3zm11 0h7v7h-7zM3 14h7v7H3zm11 0h7v7h-7z",
    "M6 3v12m0 0a3 3 0 1 1 0 6 3 3 0 1 1 0-6Zm12-6a3 3 0 1 1 0-6 3 3 0 1 1 0 6ZM6 15c0-4 12 0 12-6",
    "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0ZM15 15l6 6M7 10l2 2 4-4",
    "M6 2h8l5 5v15H6ZM14 2v6h5M9 12h7m-7 4h5",
  ];
  const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  icon.setAttribute("viewBox", "0 0 24 24");
  icon.setAttribute("class", "etch");
  icon.setAttribute("aria-hidden", "true");
  icon.innerHTML =
    '<path fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" d="' +
    paths[i] +
    '"/>';
  return icon;
}
