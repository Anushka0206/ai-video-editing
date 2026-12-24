T.doodle_boil = (box, s) => {
  const d = s.doodle, art = svg(box, "0 0 1080 1920", "");
  art.classList.add("dbart");
  const shapes = [];
  const star = (cx, cy, r) => Array.from({ length: 11 }, (_, i) => { const a = -Math.PI / 2 + i * Math.PI / 5, q = i % 2 ? r * .45 : r; return [cx + q * Math.cos(a), cy + q * Math.sin(a)]; });
  const spark = (cx, cy, r, a) => [[cx, cy], [cx + r * Math.cos(a), cy + r * Math.sin(a)]];
  const L = d.left, R = d.right, T0 = d.top;
  shapes.push(star(L - 40, T0 + 40, 70), star(R + 60, T0 + 150, 46));
  [-2.4, -1.9, -1.4].forEach((a, i) => shapes.push(spark(R + 30 + i * 34, T0 - 10 + i * 30, 70, a + 1)));
  shapes.push([[L - 150, d.eye + 190], [L - 110, d.eye + 120], [L - 40, d.eye + 80]], [[L - 85, d.eye + 66], [L - 36, d.eye + 80], [L - 56, d.eye + 130]]);
  shapes.push(Array.from({ length: 15 }, (_, i) => [250 + i * 41, s.band[0] - 14 + (i % 2 ? 26 : -10)]));
  const paths = shapes.map((pts, i) => {
    const p = document.createElementNS(NS, "path");
    art.appendChild(p);
    tl.fromTo(p, { opacity: 0 }, { opacity: 1, duration: .08 }, s.start + .08 + i * .09);
    return p;
  });
  const wobble = (i, k, f) => { const v = Math.sin(i * 12.9898 + k * 78.233 + f * 37.719) * 43758.5453; return (v - Math.floor(v) - .5) * 14; };
  drive(s.start, s.end - s.start, t => {
    const f = Math.floor(t * 8) % 3;
    shapes.forEach((pts, i) => paths[i].setAttribute("d", pts.map(([x, y], k) => (k ? "L" : "M") + Math.min(1040, Math.max(40, x + wobble(i, k, f))).toFixed(1) + " " + (y + wobble(i + 7, k, f)).toFixed(1)).join(" ")));
  });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
