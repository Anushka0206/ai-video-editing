T.outline_echo = (box, s) => {
  const h = s.hero[0], w = el("hw2 oe", box);
  w.style.top = h.top + "px"; w.style.height = Math.round(h.px * .86) + "px";
  [3, 2, 1, 0].forEach(k => {
    const t = el("disp" + (k ? " ghost" : ""), w, h.text);
    t.style.fontSize = h.px + "px";
    tl.fromTo(t, { y: 0, opacity: 0 }, { y: -k * h.px * .2, opacity: k ? 1 - k * .22 : 1, duration: .35, ease: "back.out(2)" }, h.at + k * .05);
  });
  tl.fromTo(w, { opacity: 0 }, { opacity: 1, duration: .05 }, h.at);
  if (!s.exit) tl.to(w, { opacity: 0, duration: .14 }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
