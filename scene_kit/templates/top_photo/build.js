// A photo across the top with a wavy edge; the cut-out speaker stands in front of it.
T.top_photo = (box, s) => {
  const b = behind(s);
  if (b) {
    const w = el("tp-wrap", b); w.style.height = s.shots.items[0].h + "px";
    const img = el("", w, "", "img"); img.src = s.shots.pics[0];
    tl.fromTo(w, { y: -s.shots.items[0].h }, { y: 0, duration: .28, ease: "power3.out" }, s.start);
    tl.fromTo(img, { scale: 1.14 }, { scale: 1.02, duration: s.end - s.start, ease: "none" }, s.start);
    tl.to(w, { opacity: 0, duration: .12 }, s.end - .12);
  }
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
