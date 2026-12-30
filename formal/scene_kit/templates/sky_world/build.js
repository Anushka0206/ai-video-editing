T.sky_world = (box, s) => {
  box.classList.add("world");
  [[-200, 260, 620, 1], [560, 420, 520, -1], [-120, 1240, 700, -1], [520, 1420, 640, 1], [200, 880, 420, 1]].forEach(([x, y, w, d]) => {
    const c = el("cloud", box); c.style.cssText = `left:${x}px;top:${y}px;width:${w}px;height:${w * .34}px`;
    tl.fromTo(c, { x: -70 * d }, { x: 70 * d, duration: s.end - s.start, ease: "none" }, s.start);
  });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
