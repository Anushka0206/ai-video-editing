// App icons circle one condensed headline on a cream squared card.
T.icon_orbit = (box, s) => {
  box.classList.add("world");
  el("io-ground", box);
  const h = s.hero[0], title = el("io-title", box, h.text);
  const cy = B.lockup === "earthy" ? 740 : 820;  // the captions under it stay clear of the lowest icon
  title.style.top = cy + "px";
  document.fonts.ready.then(() => { if (title.offsetWidth > 620) title.style.fontSize = Math.floor(170 * 620 / title.offsetWidth) + "px"; });
  tl.fromTo(title, { opacity: 0, scale: .5, filter: "blur(14px)" }, { opacity: 1, scale: 1, filter: "blur(0px)", duration: .3, ease: "back.out(1.6)" }, h.at);
  [["ig", "\u25ce"], ["fb", "f"], ["in", "in"], ["x", "\u{1d54f}"], ["wa", "\u2706"], ["tg", "\u27a4"]].forEach(([k, g], i) => {
    const c = el("io-icon io-" + k, box, g), a = i * Math.PI / 3 - 1.9, turn = { k: 0 };
    const place = () => { const t = a + turn.k; c.style.left = 540 + Math.cos(t) * 390 - 75 + "px"; c.style.top = cy + Math.sin(t) * 390 - 75 + "px"; };
    place();
    tl.fromTo(c, { opacity: 0, scale: 0 }, { opacity: 1, scale: 1, duration: .24, ease: "back.out(2)" }, s.start + .06 + i * .07);
    tl.fromTo(turn, { k: 0 }, { k: .9, duration: Math.max(.3, s.end - s.start), ease: "none", onUpdate: place }, s.start);
  });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
