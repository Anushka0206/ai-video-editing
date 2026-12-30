T.depth_words = (box, s) => {
  const back = behind(s);
  s.hero.forEach((h, i) => {
    const e = el("dw" + (i ? " front" : ""), i ? box : back || box, h.text);
    e.style.cssText = `left:${h.x}px;top:${h.y}px;font-size:${h.px}px`;
    tl.fromTo(e, { opacity: 0, scale: i ? 1.8 : .6, filter: "blur(14px)" }, { opacity: 1, scale: 1, filter: "blur(0px)", duration: .35, ease: "power3.out" }, h.at);
    if (!s.exit) tl.to(e, { opacity: 0, duration: .14 }, s.end - .16);
  });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
