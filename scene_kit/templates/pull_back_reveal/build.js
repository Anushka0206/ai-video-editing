T.pull_back_reveal = (box, s) => {
  el("pbground", box);
  const h = s.hero[0], wall = el("pbwall", box);
  for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) {
    const mid = r === 1 && c === 1, p = el("pbposter" + (mid ? " mid" : (r + c) % 2 ? " dark" : ""), wall);
    p.style.left = (540 - 300 + (c - 1) * 640) + "px"; p.style.top = (720 - 400 + (r - 1) * 840) + "px";
    if (mid) { const t = el("disp", p, h.text); t.style.fontSize = h.px + "px"; }
    else [0, 1, 2, 3].forEach(k => { const b = el("pbgrey", p); b.style.width = (50 + ((r * 31 + c * 17 + k * 23) % 40)) + "%"; });
  }
  tl.fromTo(wall, { scale: 2.6 }, { scale: .94, duration: Math.min(1.5, (s.end - s.start) * .75), ease: "expo.inOut" }, s.start);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
