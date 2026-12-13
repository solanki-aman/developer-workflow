function engraving(index) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "-90 -90 180 180");
  svg.setAttribute("class", "etch");
  svg.setAttribute("aria-hidden", "true");
  function draw(tag, attrs) {
    const node = document.createElementNS(svg.namespaceURI, tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
    svg.append(node);
  }
  for (let i = 0; i < 32; i++) {
    const t = i / 31,
      rot = 180 * t;
    const line = { fill: "none", stroke: "currentColor", "stroke-width": 1.5 };
    switch (index % 5) {
      case 0:
        draw("ellipse", {
          ...line,
          rx: 31,
          ry: 74,
          transform: "rotate(" + rot + ") translate(0 -6)",
        });
        break;
      case 1:
        draw("rect", {
          ...line,
          x: -58,
          y: -58,
          width: 116,
          height: 116,
          rx: 16,
          transform: "rotate(" + rot * 0.63 + ") scale(" + (1 - 0.9 * t) + ")",
        });
        break;
      case 2:
        draw("path", {
          ...line,
          d:
            "M-80 " +
            (28 - 70 * t) +
            " C-35 " +
            (-188 + 310 * t) +
            " 35 " +
            (188 - 310 * t) +
            " 80 " +
            (-28 + 70 * t),
        });
        break;
      case 3:
        draw("ellipse", {
          ...line,
          rx: 54,
          ry: 23,
          transform: "rotate(" + rot + ") translate(19 0)",
        });
        break;
      case 4:
        draw("path", {
          ...line,
          d:
            "M-65 " +
            (46 - 96 * t) +
            " Q0 " +
            (122 - 147 * t) +
            " 65 " +
            (46 - 96 * t) +
            " L0 " +
            (-24 - 54 * t) +
            "Z",
        });
        break;
    }
  }
  return svg;
}
