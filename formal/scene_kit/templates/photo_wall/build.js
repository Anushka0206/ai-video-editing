// several real photos land on a wall one after another, a little crooked, and drift
T.photo_wall = (box, s) => {
  box.classList.add("world");
  el("pwground", box);
  const n = s.wall.length, rows = Math.ceil(n / 2), w = 430, h = rows > 2 ? 280 : 420, gap = 28;
  s.wall.forEach((src, k) => {
    const c = el("pwcard", box), col = k % 2, row = Math.floor(k / 2), img = el("", c, "", "img"), lone = k === n - 1 && n % 2;
    img.src = src;
    c.style.cssText = `left:${lone ? 325 : 96 + col * (w + 28) + (row % 2 ? 18 : -10)}px;top:${250 + row * (h + gap) + (col ? 40 : 0)}px;width:${w}px;height:${h}px`;
    const t = s.start + .15 + k * Math.min(.3, Math.max(.12, (s.end - s.start - 1.1) / n));
    tl.fromTo(c, { opacity: 0, scale: 1.5, rotation: k % 2 ? 14 : -14 }, { opacity: 1, scale: 1, rotation: [-4, 3, 2, -3, 4, -2][k % 6], duration: .34, ease: "back.out(1.4)" }, t);
    tl.to(c, { y: -26, duration: Math.max(.2, s.end - t - .34), ease: "none" }, t + .34);
  });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
