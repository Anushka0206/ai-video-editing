T.chapter_number = (box, s) => {
  const b = behind(s), h = s.hero[0];
  el("scrim", box);
  if (b) {
    giant(b, h, s, B.accent);
    const ring = el("ring", b);  // a ring leaves the head as the number lands
    ring.style.cssText = `left:${h.x - h.r}px;top:${h.y - h.r}px;width:${2 * h.r}px;height:${2 * h.r}px`;
    at(ring, { opacity: .9, scale: .3 }, { opacity: 0, scale: 2.2, duration: .6, ease: "power2.out" }, h.at);
  }
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
