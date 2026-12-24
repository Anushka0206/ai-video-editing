// the speaker is shrunk into a card by the camera; this page draws the card's border and the rows under it
T.speaker_card = (box, s) => {
  const c = s.cardbox, f = el("spcframe", box);
  f.style.cssText = `left:${c[0]}px;top:${c[1]}px;width:${c[2] - c[0]}px;height:${c[3] - c[1]}px`;
  tl.fromTo(f, { opacity: 0, scale: 1.35 }, { opacity: 1, scale: 1, duration: .3, ease: "power3.out" }, s.start + .14);
  tl.to(f, { opacity: 0, scale: 1.2, duration: .14, ease: "power2.in" }, s.end - .36);
  s.hero.forEach((h, i) => {
    const r = el("spcrow" + (i === s.hero.length - 1 ? " last" : ""), box);
    r.style.top = h.y + "px";
    el("no", r, String(i + 1)); el("txt", r, h.text).style.fontSize = h.px + "px";
    tl.fromTo(r, { x: i % 2 ? 320 : -320, opacity: 0 }, { x: 0, opacity: 1, duration: .42, ease: "back.out(1.5)" }, Math.max(h.at, s.start + .42));
    tl.to(r, { opacity: 0, y: 30, duration: .14, ease: "power2.in" }, s.end - .36);
  });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
