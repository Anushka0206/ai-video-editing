T.headline_wall = (box, s) => {
  el("hwground", box);
  const h = s.hero[0], wall = el("hwwall", box);
  const tops = [256, 384, 512, 640, 910, 1038];  // the captions below stay on the dark ground
  for (let i = 0; i < tops.length; i++) {
    const mid = i === 3, strip = el("hwstrip" + (mid ? " mid" : ""), wall);
    strip.style.top = tops[i] + "px";
    if (mid) { const t = el("disp", strip, h.text); t.style.fontSize = h.px + "px"; }
    else {
      el("disp hwghost", strip, h.text);
      [0, 1, 2].forEach(k => { const b = el("hwgrey", strip); b.style.width = (120 + ((i * 97 + k * 61) % 160)) + "px"; });
    }
    tl.fromTo(strip, { x: i % 2 ? 1200 : -1200, rotation: i % 2 ? 3 : -3 }, { x: 0, rotation: mid ? -2 : (i % 3 - 1) * 1.6, duration: .45, ease: "expo.out" }, mid ? h.at : s.start + .03 * i);
  }
  tl.fromTo(wall, { scale: 1 }, { scale: 1.07, duration: s.end - s.start, ease: "none" }, s.start);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
