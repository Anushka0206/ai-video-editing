T.orbit = (box, s) => {
  const back = behind(s), [cy] = s.ring, len = s.end - s.start, n = s.hero.length;
  const ring = el("oring", back || box);
  ring.style.top = (cy - 120) + "px";
  tl.fromTo(ring, { scale: .2, opacity: 0 }, { scale: 1, opacity: 1, duration: .5, ease: "expo.out" }, s.start);
  s.hero.forEach((h, i) => {
    const pair = [back || box, box].map(p => { const c = el("ochip", p, h.text); c.style.fontSize = h.px + "px"; c.style.opacity = 0; return c; });
    drive(s.start, len, t => {
      const a = Math.PI / 2 - (i * 2 * Math.PI) / n + (t / 6) * 2 * Math.PI, front = Math.sin(a) >= 0;
      const x = 540 + 330 * Math.cos(a), y = cy + 120 * Math.sin(a), k = .82 + .18 * (Math.sin(a) + 1) / 2;
      const on = Math.min(1, Math.max(0, (s.start + t - h.at) / .25));
      pair.forEach((c, j) => {
        c.style.opacity = on * (j === (front ? 1 : 0) ? 1 : 0);
        c.style.transform = `translate(${x}px,${y}px) translate(-50%,-50%) scale(${k * (.6 + .4 * on)})`;
      });
    });
  });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
