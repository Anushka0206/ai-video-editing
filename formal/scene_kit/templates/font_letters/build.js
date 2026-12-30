// "letters" effect of scene_kit/reference/text_effects.js
T.font_letters = (box, s) => {
  el("wground", box);
  const h = s.hero[0], w = h.wave, len = s.end - s.start, cycles = Math.max(1, len / 2.4), chars = [...h.text];
  const set = width => `"wdth" ${width}, "wght" 800`;
  for (let i = 0; i < w.lines; i++) {
    const row = el("wrow" + (i === Math.floor(w.lines / 2) ? " mid" : ""), box);
    row.style.top = (w.top + i * w.px * .86) + "px"; row.style.fontSize = w.px + "px";
    chars.forEach((c, k) => {
      const part = el("", row, c, "span");
      part.style.fontVariationSettings = set(125);
      tl.fromTo(part, { fontVariationSettings: set(50) }, { fontVariationSettings: set(125), duration: len, ease: p => .5 + .5 * Math.sin(2 * Math.PI * (p * cycles - i / w.lines - k / chars.length)) }, s.start);
    });
    tl.fromTo(row, { opacity: 0 }, { opacity: 1, duration: .25, ease: "power2.out" }, s.start + i * .025);
  }
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
