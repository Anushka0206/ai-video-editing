// "scramble" effect of scene_kit/reference/text_effects.js
T.scramble_swap = (box, s) => {
  el("wground", box);
  const hs = s.hero, glyphs = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", change = .55;
  const line = el("wrow solo", box);
  line.style.fontSize = hs[0].fit + "px"; line.style.top = (700 - hs[0].fit * .5) + "px";
  const rand = (a, b, c) => { const x = Math.sin(a * 127.1 + b * 311.7 + c * 74.7) * 43758.5453; return x - Math.floor(x); };
  drive(s.start, s.end - s.start, t => {
    const now = s.start + t;
    let k = 0;
    while (k < hs.length - 1 && now >= hs[k + 1].at) k++;
    const to = hs[k].text.toUpperCase(), from = k ? hs[k - 1].text.toUpperCase() : to, u = k ? Math.min(1, (now - hs[k].at) / change) : 1;
    let out = to;
    if (u < 1) {
      out = "";
      const len = Math.round(from.length + (to.length - from.length) * u);
      for (let i = 0; i < len; i++) out += u > (i + 1) / len * .9 ? to[i] || "" : (to[i] || from[i]) === " " ? " " : glyphs[Math.floor(rand(k, i, Math.floor(now * 20)) * glyphs.length)];
    }
    line.textContent = out;
    line.style.fontSize = hs[k].fit + "px";
    line.classList.toggle("mid", k === hs.length - 1);
  });
  tl.fromTo(line, { opacity: 0, scale: .85 }, { opacity: 1, scale: 1, duration: .3, ease: "expo.out" }, s.start);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
