T.cover_story = (box, s) => {
  const h = s.hero[0], back = behind(s);
  const mast = el("csmast", back || box), t = el("disp", mast, h.text);
  t.style.fontSize = h.px + "px"; mast.style.top = h.top + "px";
  tl.fromTo(mast, { opacity: 0, y: -90 }, { opacity: 1, y: 0, duration: .45, ease: "expo.out" }, h.at);
  const frame = el("csframe", box), tag = el("cstag", box, "COVER STORY"), bars = el("csbars", box);
  for (let i = 0; i < 18; i++) el("", bars, "", "i").style.width = (3 + (i * 7) % 9) + "px";
  tl.fromTo(frame, { scale: 1.14, opacity: 0 }, { scale: 1, opacity: 1, duration: .4, ease: "power3.out" }, s.start);
  tl.fromTo(tag, { x: -300, opacity: 0 }, { x: 0, opacity: 1, duration: .35, ease: "expo.out" }, s.start + .2);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
