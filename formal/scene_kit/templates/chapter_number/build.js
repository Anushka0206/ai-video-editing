T.chapter_number = (box, s) => {
  const b = behind(s), h = s.hero[0];
  el("scrim", box);
  if (b) {
    const g = giant(b, h, s, B.accent);
    if (h.label && h.lines[0]) {  // the word the count belongs to, beside the number
      const wide = h.lines[0].px * .5 * h.lines[0].text.length, l = el("chlabel", g, h.label), side = 540 - wide / 2 - 30 - h.label.length * 34 > 40;
      if (!side) l.classList.add("on");  // no room beside the number: a small dark tag on its top left corner
      l.style.cssText = side ? `right:${540 + wide / 2 + 26}px;top:${h.lines[0].px * .12}px` : `left:${Math.max(40, 540 - wide / 2 - 10)}px;top:${h.lines[0].px * .05}px`;
      tl.fromTo(l, { opacity: 0, x: side ? 30 : 0, y: side ? 0 : 20 }, { opacity: 1, x: 0, y: 0, duration: .3, ease: "power3.out" }, h.at + .12);
    }
    const ring = el("ring", b);  // a ring leaves the head as the number lands
    ring.style.cssText = `left:${h.x - h.r}px;top:${h.y - h.r}px;width:${2 * h.r}px;height:${2 * h.r}px`;
    at(ring, { opacity: .9, scale: .3 }, { opacity: 0, scale: 2.2, duration: .6, ease: "power2.out" }, h.at);
  }
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
