// tracking brackets on the face, with running numbers
T.face_hud = (box, s) => {
  const [x0, y0, x1, y1] = s.hud, w = x1 - x0, hgt = y1 - y0, f = el("hud", box);
  f.style.cssText = `left:${x0}px;top:${y0}px;width:${w}px;height:${hgt}px`;
  ["tl", "tr", "bl", "br"].forEach(c => el("c " + c, f));
  const scan = el("scan", f), label = el("lab", f), tag = el("tag2", f, "FACE LOCK");
  tl.fromTo(f, { scale: 1.9, opacity: 0 }, { scale: 1, opacity: 1, duration: .4, ease: "expo.out" }, s.start + .1);
  tl.fromTo(scan, { y: 0 }, { y: hgt - 6, duration: .9, ease: "sine.inOut", yoyo: true, repeat: Math.max(0, Math.floor((s.end - s.start - .7) / .9) - 1) }, s.start + .5);
  drive(s.start, s.end - s.start, t => {
    const k = Math.floor(t * 12), r = n => Math.abs(Math.sin(k * 12.9898 + n * 78.233) * 43758.5453) % 1;
    label.textContent = `MATCH 0.${900 + Math.floor(r(1) * 99)}  X ${String(Math.round((x0 + x1) / 2 + r(2) * 6)).padStart(4, "0")}  Y ${String(Math.round((y0 + y1) / 2 + r(3) * 6)).padStart(4, "0")}`;
  });
  tl.fromTo(tag, { opacity: 0, x: -30 }, { opacity: 1, x: 0, duration: .25 }, s.start + .45);
  if (!s.exit) tl.to(f, { opacity: 0, scale: 1.15, duration: .14, ease: "power2.in" }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
