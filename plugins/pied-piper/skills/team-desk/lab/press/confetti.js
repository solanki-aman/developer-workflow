/* beUI confetti, MIT © 2026 Saurabh Chauhan. See beui-MIT.txt. Source https://beui.dev/r/confetti.json */
var beUI = (() => {
  var __defProp = Object.defineProperty;
  var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
  var __getOwnPropNames = Object.getOwnPropertyNames;
  var __hasOwnProp = Object.prototype.hasOwnProperty;
  var __export = (target, all) => {
    for (var name in all)
      __defProp(target, name, { get: all[name], enumerable: true });
  };
  var __copyProps = (to, from, except, desc) => {
    if (from && typeof from === "object" || typeof from === "function") {
      for (let key of __getOwnPropNames(from))
        if (!__hasOwnProp.call(to, key) && key !== except)
          __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
    }
    return to;
  };
  var __toCommonJS = (mod) => __copyProps(__defProp({}, "__esModule", { value: true }), mod);
  var confetti_exports = {};
  __export(confetti_exports, {
    confetti: () => confetti
  });
  const ACCENTS = ["#f97316", "#facc15", "#22c55e", "#38bdf8", "#f43f5e"];
  const GRAVITY = 0.22;
  const DRAG = 0.94;
  const SPEED_MIN = 11;
  const SPEED_RANGE = 9;
  const STAGGER_MS = 70;
  const FADE_MS = 600;
  let canvas = null;
  let context = null;
  let pieces = [];
  let frame = 0;
  let last = 0;
  const settled = [];
  function themeColors() {
    const primary = getComputedStyle(document.documentElement).getPropertyValue("--primary").trim();
    return primary ? [primary, ...ACCENTS] : ACCENTS;
  }
  function resolveOrigin(origin) {
    if (!origin) return { x: window.innerWidth / 2, y: window.innerHeight / 2 };
    if ("getBoundingClientRect" in origin) {
      const box = origin.getBoundingClientRect();
      return { x: box.left + box.width / 2, y: box.top + box.height / 2 };
    }
    return origin;
  }
  function mountCanvas() {
    if (canvas) return;
    canvas = document.createElement("canvas");
    canvas.setAttribute("aria-hidden", "true");
    Object.assign(canvas.style, {
      position: "fixed",
      inset: "0",
      width: "100vw",
      height: "100vh",
      pointerEvents: "none",
      zIndex: "250"
    });
    document.body.appendChild(canvas);
    context = canvas.getContext("2d");
    resize();
    window.addEventListener("resize", resize);
  }
  function resize() {
    if (!canvas || !context) return;
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(window.innerWidth * ratio);
    canvas.height = Math.round(window.innerHeight * ratio);
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
  }
  function unmountCanvas() {
    window.removeEventListener("resize", resize);
    canvas?.remove();
    canvas = null;
    context = null;
    for (const resolve of settled.splice(0)) resolve();
  }
  function tick(now) {
    const ctx = context;
    if (!ctx) return;
    const step = Math.min(Math.max(0, (now - last) / (1e3 / 60)), 3);
    last = Math.max(last, now);
    ctx.clearRect(0, 0, window.innerWidth, window.innerHeight);
    pieces = pieces.filter((piece) => {
      const age = now - piece.born;
      if (age < 0) return true;
      if (age > piece.life || piece.y > window.innerHeight + 40) return false;
      const drag = DRAG ** step;
      piece.vx *= drag;
      piece.vy = piece.vy * drag + GRAVITY * step;
      piece.sway += piece.swaySpeed * step;
      piece.x += (piece.vx + Math.sin(piece.sway) * piece.swayWidth) * step;
      piece.y += piece.vy * step;
      piece.rotation += piece.spin * step;
      piece.flip += piece.flipSpeed * step;
      const fade = Math.min(1, (piece.life - age) / FADE_MS);
      ctx.save();
      ctx.globalAlpha = Math.max(0, fade);
      ctx.translate(piece.x, piece.y);
      ctx.rotate(piece.rotation);
      ctx.scale(1, Math.cos(piece.flip));
      ctx.fillStyle = piece.color;
      if (piece.round) {
        ctx.beginPath();
        ctx.arc(0, 0, piece.width / 2, 0, Math.PI * 2);
        ctx.fill();
      } else {
        ctx.fillRect(-piece.width / 2, -piece.height / 2, piece.width, piece.height);
      }
      ctx.restore();
      return true;
    });
    if (pieces.length) {
      frame = requestAnimationFrame(tick);
    } else {
      frame = 0;
      unmountCanvas();
    }
  }
  function confetti(options = {}) {
    if (typeof window === "undefined") return Promise.resolve();
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return Promise.resolve();
    const {
      origin,
      count = 80,
      colors = themeColors(),
      angle = 90,
      spread = 70,
      power = 1
    } = options;
    const start = resolveOrigin(origin);
    const now = performance.now();
    mountCanvas();
    for (let index = 0; index < count; index++) {
      const direction = (angle + (Math.random() - 0.5) * spread) * Math.PI / 180;
      const speed = (SPEED_MIN + Math.random() * SPEED_RANGE) * power;
      const width = 5 + Math.random() * 5;
      pieces.push({
        // A few px of scatter, so pieces do not all leave from one pixel.
        x: start.x + (Math.random() - 0.5) * 8,
        y: start.y + (Math.random() - 0.5) * 8,
        vx: Math.cos(direction) * speed,
        vy: -Math.sin(direction) * speed,
        rotation: Math.random() * Math.PI * 2,
        spin: (Math.random() - 0.5) * 0.24,
        flip: Math.random() * Math.PI,
        flipSpeed: 0.06 + Math.random() * 0.1,
        sway: Math.random() * Math.PI * 2,
        swaySpeed: 0.05 + Math.random() * 0.06,
        swayWidth: 0.4 + Math.random() * 0.7,
        width,
        height: width * (1.4 + Math.random() * 0.6),
        round: Math.random() < 0.25,
        color: colors[index % colors.length],
        born: now + Math.random() * STAGGER_MS,
        life: 2400 + Math.random() * 1e3
      });
    }
    const done = new Promise((resolve) => settled.push(resolve));
    if (!frame) {
      last = now;
      frame = requestAnimationFrame(tick);
    }
    return done;
  }
  return __toCommonJS(confetti_exports);
})();
