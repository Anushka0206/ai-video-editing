// the camera moves the speaker into the bottom half; this page draws the panel above
T.split_screen = (box, s) => {
  const h = s.hero[0], p = el("splp" + (s.graphic ? " shared" : ""), box), t = el("splh", p, h.text);
  if (s.graphic) box.classList.add("shared");  // a diagram stands on the panel: the phrase sits at its top, the words on the speaker's half
  t.style.fontSize = h.px + "px";
  tl.fromTo(p, { yPercent: -100 }, { yPercent: 0, duration: .4, ease: "power3.out" }, s.start);
  tl.fromTo(t, { opacity: 0, y: 60 }, { opacity: 1, y: 0, duration: .35, ease: "expo.out" }, Math.max(h.at, s.start + .3));
  tl.to(p, { yPercent: -100, duration: .3, ease: "power3.in" }, s.end - .32);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
