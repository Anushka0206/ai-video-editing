// the camera draws the strip and the blurred picture around it; this page adds two thin lines and sets the words
T.cinema_strip = (box, s) => {
  const c = s.cardbox;
  [c[1] - 6, c[3]].forEach(y => { const l = el("csl", box); l.style.top = y + "px"; tl.fromTo(l, { scaleX: 0 }, { scaleX: 1, duration: .4, ease: "power3.out" }, s.start + .25); tl.to(l, { opacity: 0, duration: .14 }, s.end - .34); });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
