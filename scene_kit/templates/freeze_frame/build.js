// the camera holds one frame and puts it in a card; this page draws the photo's white border
T.freeze_frame = (box, s) => {
  const c = s.cardbox, f = el("ffr", box), fl = el("flash", box);
  f.style.cssText = `left:${c[0] - 22}px;top:${c[1] - 22}px;width:${c[2] - c[0] + 44}px;height:${c[3] - c[1] + 110}px`;
  tl.fromTo(fl, { opacity: .9 }, { opacity: 0, duration: .25, ease: "power2.out" }, s.start + .02);
  tl.fromTo(f, { opacity: 0, scale: 1.35 }, { opacity: 1, scale: 1, duration: .3, ease: "power3.out" }, s.start + .16);
  tl.to(f, { opacity: 0, scale: 1.2, duration: .14, ease: "power2.in" }, s.end - .36);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
