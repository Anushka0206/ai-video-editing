T.chart_grow = (box, s) => {
  el("ground", box);
  const h = s.hero[0], down = s.down, len = Math.min(1.6, (s.end - s.start) * .7);
  const word = el("chword", box);
  const t = el("disp", word, h.text); t.style.fontSize = h.px + "px";
  tl.fromTo(word, { opacity: 0, y: 80 }, { opacity: 1, y: 0, duration: .4, ease: "expo.out" }, h.at);
  const v = down ? [88, 74, 78, 55, 40, 18] : [16, 30, 26, 52, 66, 92];
  const base = 1130, x = i => 150 + i * 156, y = n => base - n * 5.6;
  [0, 1, 2, 3].forEach(i => { const g = el("chgrid", box); g.style.top = (base - i * 180) + "px"; });
  v.forEach((n, i) => {
    const b = el("chbar", box);
    b.style.left = (x(i) - 44) + "px"; b.style.top = y(n) + "px"; b.style.height = (base - y(n)) + "px";
    tl.fromTo(b, { scaleY: 0 }, { scaleY: 1, duration: .45, ease: "back.out(1.4)" }, s.start + .15 + i * len / 8);
  });
  const c = svg(box, "0 0 1080 1920", `<path d="${v.map((n, i) => (i ? "L" : "M") + x(i) + " " + (y(n) - 40)).join(" ")}" pathLength="1" stroke-dasharray="1 1"/>`);
  c.classList.add("chline");
  tl.fromTo(c.firstChild, { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: len, ease: "power1.inOut" }, s.start + .2);
  const dot = el("chdot", box);
  dot.style.left = (x(5) - 30) + "px"; dot.style.top = (y(v[5]) - 70) + "px";
  tl.fromTo(dot, { scale: 0 }, { scale: 1, duration: .4, ease: "back.out(3)" }, s.start + .2 + len);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
