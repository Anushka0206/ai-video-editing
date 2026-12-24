// big words lying on the ground, seen in perspective
T.floor_text = (box, s) => {
  const h = s.hero[0], stage = el("flstage", box), plane = el("flplane", stage);
  stage.style.top = h.top + "px";
  h.lines.forEach((l, i) => {
    const row = el("flrow" + (i % 2 ? " alt" : ""), plane, l.text);
    row.style.fontSize = l.px + "px";
    tl.fromTo(row, { yPercent: -160, opacity: 0 }, { yPercent: 0, opacity: 1, duration: .5, ease: "expo.out" }, h.at + i * .12);
  });
  tl.fromTo(plane, { y: -30 }, { y: 30, duration: Math.max(.3, s.end - h.at), ease: "none" }, h.at);
  if (!s.exit) tl.to(stage, { opacity: 0, duration: .14 }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
