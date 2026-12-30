// "typewriter" effect of scene_kit/reference/text_effects.js
T.typewriter = (box, s) => {
  el("wground", box);
  const h = s.hero[0], text = h.text.toUpperCase(), from = Math.min(h.at, s.start + .4), typing = Math.max(.4, Math.min(text.length / 14, s.end - from - .5));
  const line = el("wrow solo", box), word = el("", line, "", "span"), cursor = el("wcursor", line, "", "span");
  line.style.fontSize = h.fit + "px"; line.style.top = (700 - h.fit * .5) + "px";
  drive(s.start, s.end - s.start, t => {
    const now = s.start + t, n = Math.floor(Math.max(0, Math.min(1, (now - from) / typing)) * text.length + 1e-6);
    word.textContent = text.slice(0, n);
    cursor.style.opacity = (n < text.length && now >= from) || Math.floor(now * 2) % 2 === 0 ? 1 : 0;
  });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
