T.ui_world = (box, s) => {
  el("uiground", box);
  const world = el("uiworld", box), n = s.hero.length, slot = [[70, 280], [430, 520], [80, 760], [400, 990]];
  const cursor = el("uicursor", box);
  svg(cursor, "0 0 24 24", '<path d="M4 2l16 9-7 2-3 8z" fill="#fff" stroke="#111" stroke-width="1.4"/>');
  tl.set(cursor, { x: 900, y: 1150 }, s.start);
  s.hero.forEach((h, i) => {
    const [x, y] = slot[n === 2 ? i * 2 : i], w = el("uiwin", world), bar = el("uibar", w);
    [0, 1, 2].forEach(() => el("", bar, "", "i"));
    const body = el("uibody", w, h.text);
    body.style.fontSize = h.px + "px"; w.style.left = x + "px"; w.style.top = y + "px";
    tl.fromTo(w, { opacity: 0, scale: .4, rotationY: i % 2 ? 50 : -50, z: -600 }, { opacity: 1, scale: 1, rotationY: i % 2 ? -9 : 9, z: 0, duration: .55, ease: "expo.out" }, h.at);
    tl.to(cursor, { x: x + 400, y: y + 190, duration: .3, ease: "power2.inOut" }, Math.max(s.start, h.at + .05));
    const ring = el("uiclick", world);
    ring.style.left = (x + 370) + "px"; ring.style.top = (y + 160) + "px";
    tl.fromTo(ring, { scale: .2, opacity: 1 }, { scale: 2, opacity: 0, duration: .35, ease: "power2.out", immediateRender: false }, h.at + .36);
    tl.set(ring, { opacity: 0 }, s.start);
  });
  tl.fromTo(world, { y: 50, scale: .96 }, { y: -30, scale: 1.04, duration: s.end - s.start, ease: "sine.inOut" }, s.start);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
