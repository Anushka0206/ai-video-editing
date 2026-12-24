T.metal_text = (box, s) => {
  const h = s.hero[0], w = el("hw mt", box), t = el("disp", w, h.text), top = el("disp top", w, h.text);
  [t, top].forEach(e => e.style.fontSize = h.px + "px"); w.style.top = h.top + "px";
  tl.fromTo(w, { opacity: 0, scale: 1.25 }, { opacity: 1, scale: 1, duration: .28, ease: "power3.out" }, h.at);
  tl.fromTo(top, { backgroundPosition: "-120% 0" }, { backgroundPosition: "220% 0", duration: 1.1, ease: "power1.inOut", repeat: Math.max(0, Math.floor((s.end - h.at - .3) / 1.1) - 1) }, h.at + .25);
  if (!s.exit) tl.to(w, { opacity: 0, duration: .14 }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
