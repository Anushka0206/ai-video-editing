// Photo cards of what is being named, behind the cut-out speaker, each with a white label.
T.photo_cards = (box, s) => {
  const b = behind(s);
  if (b) s.shots.items.forEach((c, i) => {
    const card = el("pc", b);
    card.style.cssText = `left:${c.x}px;top:${c.y}px;width:${c.w}px;height:${c.h}px`;
    el("", card, "", "img").src = s.shots.pics[i];
    el("pc-label", card, c.label);
    const side = c.x + c.w / 2 < 540 ? -1 : 1, at = c.at;
    tl.fromTo(card, { opacity: 0, x: 220 * side, y: 60, scale: .6, rotation: 14 * side, filter: "blur(16px)" }, { opacity: 1, x: 0, y: 0, scale: 1, rotation: c.tilt, filter: "blur(0px)", duration: .34, ease: "back.out(1.5)" }, at);
    tl.fromTo(card, { y: 0 }, { y: -22, duration: Math.max(.2, s.end - at - .5), ease: "none", immediateRender: false }, at + .36);
    tl.to(card, { opacity: 0, scale: .9, duration: .14 }, s.end - .14);
  });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
