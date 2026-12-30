// "textroll" effect of scene_kit/reference/text_effects.js
T.text_roll = (box, s) => {
  el("wground", box);
  const hs = s.hero, n = hs.length, shown = 7, mid = 3, px = Math.min(...hs.map(h => h.roll)), tall = px * 1.2, move = .35;
  const reel = el("wreel", box);
  reel.style.top = (700 - shown * tall / 2) + "px"; reel.style.height = shown * tall + "px"; reel.style.fontSize = px + "px";
  const rows = Array.from({ length: shown + 1 }, () => { const r = el("witem", reel); r.style.height = tall + "px"; return r; });
  drive(s.start, s.end - s.start, t => {
    const now = s.start + t;
    let k = 0;
    while (k < n - 1 && now >= hs[k + 1].at - move / 2) k++;
    const u = k ? Math.max(0, Math.min(1, (now - (hs[k].at - move / 2)) / move)) : 1, e = u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
    const top = k ? k - 1 : 0, shift = k ? e : 0;
    rows.forEach((row, j) => {
      row.textContent = hs[(((top + j - mid) % n) + n) % n].text;
      const active = j === mid ? 1 - shift : j === mid + 1 ? shift : 0;
      row.style.transform = `translate(${active * .7}em,${-shift * tall}px)`;
      row.classList.toggle("on", active > .5);
      row.style.opacity = .25 + .75 * active;
    });
  });
  tl.fromTo(reel, { opacity: 0, y: 80 }, { opacity: 1, y: 0, duration: .35, ease: "expo.out" }, s.start);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
