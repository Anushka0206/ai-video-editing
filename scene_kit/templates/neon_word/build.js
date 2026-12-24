// a neon sign behind the head: it flickers on, then glows
T.neon_word = (box, s) => {
  const h = s.hero[0], back = behind(s);
  if (back) tl.fromTo(el("nwdim", back), { opacity: 0 }, { opacity: 1, duration: .25 }, s.start);
  const w = el("nwword", back || box), t = el("disp", w, h.text);
  t.style.fontSize = h.px + "px"; w.style.top = h.top + "px";
  [[0, 1], [.07, .15], [.13, 1], [.2, .35], [.26, 1]].forEach(([d, o]) => tl.set(w, { opacity: o }, h.at + d));
  tl.fromTo(w, { scale: 1 }, { scale: 1.04, duration: Math.max(.3, s.end - h.at - .35), ease: "sine.inOut" }, h.at + .3);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
