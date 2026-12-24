T.outline_fill = (box, s) => {
  const h = s.hero[0], w = el("hw of", box), t = el("disp", w, h.text), top = el("disp top", w, h.text);
  [t, top].forEach(e => e.style.fontSize = h.px + "px"); w.style.top = h.top + "px";
  tl.fromTo(w, { opacity: 0, scale: 1.25 }, { opacity: 1, scale: 1, duration: .28, ease: "power3.out" }, h.at);
  tl.fromTo(top, { clipPath: "inset(100% 0 0 0)" }, { clipPath: "inset(0% 0 0 0)", duration: .5, ease: "power2.inOut" }, h.at + .3);
  if (!s.exit) tl.to(w, { opacity: 0, duration: .14 }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
