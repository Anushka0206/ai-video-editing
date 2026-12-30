// "typewave" effect of scene_kit/reference/text_effects.js
T.type_spread = (box, s) => {
  el("wground", box);
  const h = s.hero[0], w = h.wave, len = s.end - s.start, max = .5;
  const rows = Array.from({ length: w.lines }, (_, i) => {
    const row = el("wrow spread" + (i === Math.floor(w.lines / 2) ? " mid" : ""), box, h.text);
    row.style.top = (w.top + i * w.px * 1.15) + "px"; row.style.fontSize = w.px + "px";
    tl.fromTo(row, { opacity: 0 }, { opacity: 1, duration: .25, ease: "power2.out" }, s.start + i * .03);
    return row;
  });
  drive(s.start, len, t => rows.forEach((row, i) => {
    const gap = max * (.5 + .5 * Math.sin(2 * Math.PI * (t / 2.6 - i * .2)));
    row.style.letterSpacing = gap + "em"; row.style.textIndent = gap + "em";
  }));
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
