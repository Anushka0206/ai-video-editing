// the camera puts the speaker in a circle; this page draws its ring and the line of stages
T.avatar_timeline = (box, s) => {
  const c = s.cardbox, ring = el("avring", box), n = s.hero.length;
  ring.style.cssText = `left:${c[0] - 10}px;top:${c[1] - 10}px;width:${c[2] - c[0] + 20}px;height:${c[3] - c[1] + 20}px`;
  tl.fromTo(ring, { opacity: 0, scale: 1.3 }, { opacity: 1, scale: 1, duration: .3, ease: "power3.out" }, s.start + .16);
  const line = el("avline", box), fill = el("", line, "", "i");
  line.style.top = (c[3] + 120) + "px";
  tl.fromTo(line, { scaleX: 0 }, { scaleX: 1, duration: .4, ease: "power3.out" }, s.start + .3);
  s.hero.forEach((h, i) => {
    const x = 140 + (800 * (i + .5)) / n, dot = el("avdot", box), lab = el("avlab", box, h.text);
    dot.style.cssText = `left:${x}px;top:${c[3] + 124}px`; lab.style.cssText = `left:${x}px;top:${c[3] + 160}px;font-size:${h.px}px`;
    tl.fromTo([dot, lab], { opacity: 0, y: 24 }, { opacity: .45, y: 0, duration: .3 }, s.start + .4 + i * .08);
    tl.to([dot, lab], { opacity: 1, scale: 1.2, color: B.accent, backgroundColor: i < 0 ? "" : undefined, duration: .22 }, Math.max(h.at, s.start + .7));
    tl.to(fill, { width: (100 * (i + .5)) / n + "%", duration: .3, ease: "power2.out" }, Math.max(h.at, s.start + .7));
  });
  [ring, line].forEach(e => tl.to(e, { opacity: 0, duration: .14 }, s.end - .36));
  tl.to(box.querySelectorAll(".avdot,.avlab"), { opacity: 0, duration: .14 }, s.end - .36);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
