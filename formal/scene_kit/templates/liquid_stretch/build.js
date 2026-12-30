T.liquid_stretch = (box, s) => {
  const h = s.hero[0], w = el("hw2 lq", box);
  w.style.top = h.top + "px"; w.style.height = Math.round(h.px * .86) + "px";
  const row = el("lqrow", w), chars = [...h.text.toUpperCase()].map(c => { const e = el("disp", row, c); e.style.fontSize = h.px + "px"; return e; });
  tl.fromTo(w, { opacity: 0 }, { opacity: 1, duration: .15 }, h.at);
  drive(s.start, s.end - s.start, t => chars.forEach((e, i) => { const up = Math.min(1, Math.max(0, (s.start + t - h.at) / .4)); e.style.transform = `scaleX(var(--squeeze)) scaleY(${(.25 + .75 * up) * (1 + .32 * Math.sin(t * 5 - i * .7))})`; }));
  if (!s.exit) tl.to(w, { opacity: 0, duration: .14 }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
