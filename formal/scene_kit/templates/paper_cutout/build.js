T.paper_cutout = (box, s) => {
  const b = behind(s), [x, y] = s.glow, hole = r => `circle(${r}px at ${x}px ${y}px)`;
  if (b) {
    const paper = el("paper", b), glow = el("glow", paper);
    if (s.page) paper.style.background = s.page[0];
    // the paper opens from behind the head and closes back into it
    tl.fromTo(paper, { clipPath: hole(0) }, { clipPath: hole(2400), duration: .4, ease: "power3.out" }, s.start);
    if (!s.exit) tl.to(paper, { clipPath: hole(0), duration: .3, ease: "power3.in" }, s.end - .3);
    glow.style.cssText = `left:${x - 560}px;top:${y - 700}px` + (s.page ? ";display:none" : "");  // a style with page colours keeps the page plain
    tl.fromTo(glow, { scale: .4, opacity: 0 }, { scale: 1, opacity: 1, duration: .7, ease: "power2.out" }, s.start + .08);
    tl.fromTo(glow, { x: -40, y: 30 }, { x: 50, y: -40, duration: s.end - s.start, ease: "sine.inOut" }, s.start);
  }
  s.groups.forEach(g => type(box, g, s.band, { anim: "rise", mark: !!b && !s.page, left: s.col.left, width: s.col.width }));
};
