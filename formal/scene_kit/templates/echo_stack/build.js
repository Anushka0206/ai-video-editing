T.echo_stack = (box, s) => {
  const h = s.hero[0], back = behind(s), w = el("echow", back || box);
  if (back) el("echoshade", back);
  w.style.top = h.top + "px";
  for (let i = 0; i < 3; i++) {
    const row = el("echor" + (i === 1 ? "" : " ghost"), w), t = el("disp", row, h.text);
    t.style.fontSize = h.px + "px"; row.style.height = Math.round(h.px * .86) + "px";
    tl.fromTo(row, { xPercent: i % 2 ? 60 : -60, opacity: 0 }, { xPercent: 0, opacity: 1, duration: .4, ease: "expo.out" }, h.at + i * .07);
    tl.fromTo(row, { x: i % 2 ? 26 : -26 }, { x: i % 2 ? -26 : 26, duration: Math.max(.3, s.end - h.at - .5), ease: "none" }, h.at + .45);
  }
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
