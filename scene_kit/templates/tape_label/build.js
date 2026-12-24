T.tape_label = (box, s) => {
  const h = s.hero[0], w = el("tapew", box), t = el("tape", w, h.text);
  w.style.top = h.top + "px"; t.style.fontSize = h.px + "px";
  tl.fromTo(t, { scale: 2.2, opacity: 0, rotation: 9 }, { scale: 1, opacity: 1, rotation: -4, duration: .22, ease: "power3.in" }, h.at);
  tl.fromTo(t, { y: 0 }, { y: 7, duration: .05, yoyo: true, repeat: 3 }, h.at + .22);
  if (!s.exit) tl.to(w, { opacity: 0, duration: .14 }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
