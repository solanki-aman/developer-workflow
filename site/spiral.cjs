// Render the static dust layer with node. Rebuild with
// node site/spiral.cjs | convert ppm:- -quality 91 site/spiral.webp
const w = 1900,
  h = 1440,
  n = w * h,
  pixels = new Float32Array(n * 3);
let seed = 741;
function rand() {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
  return seed / 4294967296;
}
const gauss = () =>
  Math.sqrt(-2 * Math.log(1 - rand())) * Math.sin(6.283 * rand());
function plot(x, y, a, c) {
  if (x < 0 || y < 0 || x >= w || y >= h) return;
  let i = 3 * (Math.floor(y) * w + Math.floor(x));
  for (let j = 0; j < 3; j++) pixels[i + j] += a * c[j];
}
const mint = [0.38, 1, 0.74],
  jade = [0.025, 1, 0.46],
  blue = [0.04, 0.49, 0.65],
  ice = [0.8, 1, 0.94];
function glow(x, y, r, a, c, s = 1) {
  for (let i = -Math.ceil(r * 3); i <= r * 3; i++)
    for (let j = -Math.ceil(r * s * 3); j <= r * s * 3; j++)
      plot(
        x + i,
        y + j,
        a * Math.exp((-0.5 * (i * i + (j * j) / s / s)) / r / r),
        c,
      );
}
function dust(x, y, z, r, a, c, star = false) {
  const u = w / 2 + 720 * (x * 0.903 + y * 0.43),
    v = h / 2 + 720 * (-x * 0.43 + y * 0.903 + z);
  if (r < 0.53) plot(u, v, a, c);
  else glow(u, v, r, a, c);
  if (star) {
    glow(u, v, r * 5, a * 0.1, jade);
    glow(u, v, r * 13, a * 0.4, mint, 0.026);
    glow(u, v, r * 0.35, a * 0.3, mint, 31);
  }
}
for (let i = 0; i < 3900; i++) {
  let x = rand() * 2.6 - 1.3,
    y = rand() * 2 - 1;
  dust(
    x,
    y,
    0,
    rand() ** 4 * 1.25 + 0.26,
    0.05 + rand() ** 3 * 1.2,
    rand() < 0.7 ? mint : ice,
  );
}
for (let i = 0; i < 190000; i++) {
  let arm = i % 4,
    t = rand(),
    r = 0.034 + 1.21 * t,
    a =
      arm * 1.5708 +
      3.65 * Math.log(r + 0.12) +
      0.4 * Math.sin(arm * 11) +
      0.03 * Math.sin(31 * r + arm);
  const spread = (0.014 + rand() ** 3 * 0.15) * (0.25 + r);
  r += gauss() * spread;
  let x = r * Math.cos(a),
    y = r * Math.sin(a) * 0.46,
    z = gauss() * (0.007 + rand() ** 4 * 0.08);
  const power = (1 - t) ** 1.22 * (0.4 + 0.6 * Math.sin(arm + 32 * t) ** 2);
  let c = t < 0.13 ? mint : arm === 2 ? blue : jade;
  if (i < 4300) dust(x, y, z, 10 + rand() * 38, power * 0.024, c);
  else if (i < 23000) dust(x, y, z, 1 + rand() * 6, power * 0.053, c);
  else
    dust(
      x,
      y,
      z,
      0.28 + rand() ** 6 * 1.25,
      power * (0.08 + rand() ** 4 * 2.6),
      rand() < 0.3 ? ice : c,
    );
}
for (let i = 0; i < 250; i++)
  dust(
    gauss() * 0.46,
    gauss() * 0.22,
    0,
    rand() * 1.5 + 0.4,
    rand() * 2.5,
    ice,
    i % 16 === 0,
  );
for (let r of [4, 16, 31, 53]) glow(w / 2, h / 2, r, 1.7, ice, 0.54);
const out = Buffer.alloc(n * 3);
for (let i = 0; i < n; i++) {
  let x = (i % w) / w - 0.5,
    y = Math.floor(i / w) / h - 0.5;
  let fade = Math.min(1, (0.5 - Math.abs(x)) * 9, (0.5 - Math.abs(y)) * 10);
  for (let j = 0; j < 3; j++)
    out[i * 3 + j] = 255 * fade * (1 - Math.exp(-pixels[i * 3 + j]));
}
process.stdout.write("P6\n" + w + " " + h + "\n255\n");
process.stdout.write(out);
