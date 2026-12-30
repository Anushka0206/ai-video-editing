// Calls draw(seconds into the scene) on every seek. A setter is used because HyperFrames seeks with GSAP callbacks switched off.
function drive(start, len, draw) {
  let v = 0;
  const p = { get t() { return v; }, set t(x) { v = x; draw(x); } };
  draw(0);
  tl.fromTo(p, { t: 0 }, { t: len, duration: len, ease: "none", immediateRender: false }, start);
}
// From font_variations_tool.js (lines mode), driven by the video's own timeline so every frame can be rendered exactly.
T.font_wave = (box, s) => {
  el("wground", box);
  const h = s.hero[0], w = h.wave, len = s.end - s.start, cycles = Math.max(1, len / 2.4);
  const set = width => `"wdth" ${width}, "wght" 800`;
  for (let i = 0; i < w.lines; i++) {
    const row = el("wrow" + (i === Math.floor(w.lines / 2) ? " mid" : ""), box), word = el("", row, h.text, "span");
    row.style.top = (w.top + i * w.px * .86) + "px"; row.style.fontSize = w.px + "px";
    word.style.fontVariationSettings = set(125);
    tl.fromTo(word, { fontVariationSettings: set(50) }, { fontVariationSettings: set(125), duration: len, ease: p => .5 + .5 * Math.sin(2 * Math.PI * (p * cycles - i / w.lines)) }, s.start);
    tl.fromTo(row, { opacity: 0, x: i % 2 ? 120 : -120 }, { opacity: 1, x: 0, duration: .3, ease: "expo.out" }, s.start + i * .025);
  }
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
