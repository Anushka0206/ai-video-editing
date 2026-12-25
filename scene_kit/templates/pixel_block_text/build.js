// every letter drops into place like a block, one after the other
T.pixel_block_text = (box, s) => {
  const h = s.hero[0], w = el("pxw", box);
  w.style.top = h.top + "px"; w.style.fontSize = h.px + "px";
  [...h.text.toUpperCase()].forEach((c, i) => tl.fromTo(el("", w, c === " " ? " " : c, "span"), { opacity: 0, y: -220 }, { opacity: 1, y: 0, duration: .26, ease: "steps(5)" }, h.at + i * .045));
  if (!s.exit) tl.to(w, { opacity: 0, duration: .14 }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
