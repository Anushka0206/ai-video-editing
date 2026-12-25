// a framed photo drops onto a squared page and a strip of paper tape names it
T.taped_photo = (box, s) => {
  box.classList.add("world");
  el("ground", box);
  const f = el("tpframe", box), img = el("", f, "", "img"), tape = el("tptape", box, s.label || "");
  img.src = s.photo;
  tl.fromTo(f, { y: 240, opacity: 0, rotation: -7, scale: .86 }, { y: 0, opacity: 1, rotation: -1.6, scale: 1, duration: .42, ease: "back.out(1.3)" }, s.start + .08);
  tl.to(f, { scale: 1.035, duration: Math.max(.2, s.end - s.start - .5), ease: "none" }, s.start + .5);
  tl.fromTo(img, { scale: 1.18 }, { scale: 1.02, duration: s.end - s.start, ease: "none" }, s.start);
  if (s.label) tl.fromTo(tape, { scaleX: 0, opacity: 0, rotation: 2 }, { scaleX: 1, opacity: 1, rotation: -2.4, duration: .22, ease: "power3.out" }, s.start + .38);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
