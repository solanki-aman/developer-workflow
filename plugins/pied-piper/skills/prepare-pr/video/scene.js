import { easeOutCubic, easeInOutCubic, clamp, map } from "@motion-canvas/core";
const canvas = document.createElement("canvas");
canvas.width = 1920;
canvas.height = 1080;
const pen = canvas.getContext("2d", { alpha: false });
const green = "#63efc5";
function text(value, x, y, font, color, width) {
  pen.fillStyle = color;
  pen.font = font;
  if (pen.measureText(value).width > width)
    throw Error("Shorten the annotation: " + value);
  pen.fillText(value, x, y);
}
let slide;
window.prepare = async ({ image, ...cue }) => {
  const still = new Image();
  still.src = image;
  await still.decode();
  await document.fonts.ready;
  const scale = Math.min(1740 / still.width, 790 / still.height);
  const w = still.width * scale,
    h = still.height * scale;
  slide = { ...cue, still, w, h, x: (1920 - w) / 2, y: 550 - h / 2 };
};
window.frame = (time) => {
  const { title, caption, focus, still, w, h, x, y, index, count } = slide;
  pen.fillStyle = "#0c1c33";
  pen.fillRect(0, 0, 1920, 1080);
  text("PIED PIPER    /    FEATURE DEMO", 90, 63, "500 22px Mono", green, 880);
  text(
    String(index + 1).padStart(2, "0") +
      "   /   " +
      String(count).padStart(2, "0"),
    1630,
    63,
    "500 22px Mono",
    green,
    210,
  );
  const rise = easeOutCubic(clamp(0, 1, time / 0.38));
  text(title, 90, map(142, 125, rise), "600 48px Inter", "#f8fafc", 1740);
  pen.drawImage(still, x, y, w, h);
  if (focus) {
    const [left, top, width, height] = focus;
    const t = easeInOutCubic(clamp(0, 1, (time - 0.25) / 0.55));
    const rect = [x + w * left, y + h * top, w * width, h * height];
    pen.save();
    pen.globalAlpha = t;
    pen.fillStyle = "#071b3561";
    pen.beginPath();
    pen.rect(x, y, w, h);
    pen.rect(...rect);
    pen.fill("evenodd");
    pen.strokeStyle = "#00876b";
    pen.lineWidth = 6;
    pen.strokeRect(...rect);
    pen.strokeStyle = green;
    pen.lineWidth = 2;
    pen.strokeRect(...rect);
    pen.restore();
  }
  text(caption, 90, 1015, "450 33px Inter", "#e6eff9", 1740);
  const unit = 1740 / count;
  for (let i = 0; i < count; i++) {
    pen.fillStyle = i <= index ? green : "#32455f";
    pen.fillRect(90 + i * unit, 1050, unit - 6, 4);
  }
  return canvas.toDataURL("image/jpeg", 0.96).split(",")[1];
};
