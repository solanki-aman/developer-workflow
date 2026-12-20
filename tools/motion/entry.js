import { animate } from "motion/mini";
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const running = new Map();
function draw(node, frames, duration = 0.18, delay = 0) {
  if (!node) return;
  running.get(node)?.cancel();
  if (reduced.matches || !node.animate) return;
  const active = animate(node, frames, { duration, delay, ease: "easeOut" });
  running.set(node, active);
  const clear = () => {
    if (running.get(node) === active) running.delete(node);
  };
  active.then(clear, clear);
}
reduced.addEventListener("change", () => {
  for (const anim of running.values()) anim.cancel();
  running.clear();
});
window.PiperMotion = {
  enter(node, x = 0, y = 5) {
    draw(node, {
      opacity: [0.68, 1],
      transform: ["translate(" + x + "px," + y + "px)", "translate(0,0)"],
    });
  },
  trace(node, delay = 0) {
    draw(node, { strokeDashoffset: [1, 0] }, 0.32, delay);
  },
};
