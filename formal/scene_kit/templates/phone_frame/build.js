// the camera puts the speaker inside the phone; this page draws the phone and its recording marks
T.phone_frame = (box, s) => {
  const c = s.cardbox, p = el("phf", box);
  p.style.cssText = `left:${c[0] - 14}px;top:${c[1] - 14}px;width:${c[2] - c[0] + 28}px;height:${c[3] - c[1] + 28}px`;
  el("notch", p);  // a plain phone: the owner does not want recording marks
  tl.fromTo(p, { opacity: 0, scale: 1.3 }, { opacity: 1, scale: 1, duration: .3, ease: "power3.out" }, s.start + .16);
  tl.to(p, { opacity: 0, scale: 1.15, duration: .14, ease: "power2.in" }, s.end - .36);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
