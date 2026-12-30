// one large italic word wiped in like handwriting, with a swoosh under it
T.script_accent = (box, s) => {
  const h = s.hero[0], w = el("sawrap", box), word = el("saword", w, h.text);
  const p = svg(w, "0 0 600 60", '<path d="M8 38 C 120 8, 260 58, 380 26 S 560 20, 592 34"/>').querySelector("path");
  w.style.top = h.top + "px"; word.style.fontSize = h.px + "px";
  p.setAttribute("pathLength", "1"); p.setAttribute("stroke-dasharray", "1 1");
  tl.fromTo(w, { opacity: 0 }, { opacity: 1, duration: .05 }, h.at);
  tl.fromTo(word, { clipPath: "inset(-40% 100% -40% -16%)", x: -30 }, { clipPath: "inset(-40% -16% -40% -16%)", x: 0, duration: .5, ease: "power2.out" }, h.at);
  tl.fromTo(p, { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: .4, ease: "power2.out" }, h.at + .3);
  if (!s.exit) tl.to(w, { opacity: 0, duration: .14, ease: "power2.in" }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
