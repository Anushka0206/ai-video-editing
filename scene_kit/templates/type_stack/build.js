// a phrase stacked beside the face, every line in its own lettering; each line lands on its word and stays
T.type_stack = (box, s) => {
  const st = s.stack, w = el("tstack " + st.side, box), from = st.side === "right" ? 70 : -70;
  w.style.left = st.x + "px";
  s.hero.forEach(h => {
    const l = el("tsl " + h.kind, w);
    l.style.cssText = `top:${h.y}px;font-size:${h.px}px`;
    const t = el(h.kind === "heavy" ? "disp" : "", l, h.text, "span");
    if (h.kind === "heavy") t.style.cssText = `font-size:${h.px}px;transform-origin:${st.side === "left" ? "0" : st.side === "right" ? "100%" : "50%"} 50%`;
    tl.fromTo(l, { opacity: 0, x: from, skewX: from / -7 }, { opacity: 1, x: 0, skewX: 0, duration: .26, ease: "expo.out" }, h.at);
    if (!s.exit) tl.to(l, { opacity: 0, duration: .14, ease: "power2.in" }, s.end - .16);
  });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
