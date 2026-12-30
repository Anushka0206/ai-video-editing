T.extruded_word = (box, s) => {
  const h = s.hero[0], w = el("hw2 ex", box), t = el("disp", w, h.text);
  t.style.fontSize = h.px + "px"; w.style.top = h.top + "px"; w.style.height = Math.round(h.px * .86) + "px";
  tl.fromTo(w, { opacity: 0, y: -260, rotation: -8 }, { opacity: 1, y: 0, rotation: -3, duration: .42, ease: "bounce.out" }, h.at);
  if (!s.exit) tl.to(w, { opacity: 0, duration: .14 }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
