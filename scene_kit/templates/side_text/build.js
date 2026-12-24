T.side_text = (box, s) => {
  const h = s.hero[0], w = el("sidew", box);
  w.style.cssText = `left:${h.left}px;top:${h.top}px`;
  h.words.forEach((x, i) => {
    const r = el("sider" + (i === h.words.length - 1 ? " last" : ""), w, x.text);
    r.style.fontSize = h.px + "px";
    tl.fromTo(r, { x: -160, opacity: 0 }, { x: 0, opacity: 1, duration: .32, ease: "expo.out" }, Math.max(h.at, x.start - .05));
  });
  if (!s.exit) tl.to(w, { opacity: 0, duration: .14 }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
