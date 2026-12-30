T.selection_box = (box, s) => {
  const h = s.hero[0], w = el("selw", box), b = el("selb", w), t = el("", b, h.text, "span");
  w.style.top = h.top + "px"; t.style.fontSize = h.px + "px";
  ["a", "b", "c", "d"].forEach(k => el("hd " + k, b));
  const cur = el("cursor2", b);
  tl.fromTo(b, { opacity: 0, scale: .6 }, { opacity: 1, scale: .78, duration: .25, ease: "power3.out" }, h.at);
  tl.to(b, { scale: 1, duration: .45, ease: "power2.inOut" }, h.at + .35);
  tl.fromTo(cur, { x: 160, y: 120, opacity: 0 }, { x: 0, y: 0, opacity: 1, duration: .3, ease: "power2.out" }, h.at + .05);
  if (!s.exit) tl.to(w, { opacity: 0, duration: .14 }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
