// Poster letters under the cut-out speaker. Each line drops in from its own side and keeps drifting, so it never stands still.
function giant(b, h, s, colour) {
  const w = el("giant", b);
  w.style.top = h.top + "px"; w.style.color = colour;
  h.lines.forEach((l, i) => {
    const row = el("row", w), t = h.at + i * .07;
    row.style.fontSize = l.px + "px"; row.style.height = l.px * .86 + "px";
    el("disp", row, l.text, "span");
    tl.fromTo(row, { yPercent: i % 2 ? -55 : 55, opacity: 0, scale: 1.3 }, { yPercent: 0, opacity: 1, scale: 1, duration: .2, ease: "expo.out" }, t);
    tl.fromTo(row, { x: i % 2 ? 16 : -16 }, { x: i % 2 ? -16 : 16, duration: Math.max(.2, s.end - t), ease: "none" }, t);
  });
  return w;
}
T.giant_word = (box, s) => {
  const back = behind(s), h = s.hero[0], b = s.front ? box : back;
  el("scrim", box);
  if (b) {
    if (back) el("shade", back);
    const g = giant(b, h, s, { emerald: "#5ff2bd", royal: "#8fc4ff", coral: "#ff9a93", violet: "#d3b3ff" }[s.caption_colour] || B.giant_colour || "#f6fff4");
    const first = s.groups[0] && s.groups[0].lines[0];
    const lead = first ? first.words.filter(w => w.start < h.at).slice(0, 3) : [];  // only what is said before the word
    if (B.giant_lead && lead.length) {  // a small slanted lead-in lies on the top edge of the word
      const l = el("glead", g, lead.map(w => w.text).join(" "));
      tl.fromTo(l, { opacity: 0, x: -40 }, { opacity: 1, x: 0, duration: .3, ease: "power3.out" }, Math.max(s.start + .05, h.at - .25));
      first.words = first.words.filter(w => !lead.includes(w));  // said once: these words are not in the captions as well
      if (!first.words.length) s.groups[0].lines.shift();
      if (!s.groups[0].lines.length) s.groups.shift();
    }
    at(el("flash", box), { opacity: .8 }, { opacity: 0, duration: .18, ease: "power2.out" }, h.at);  // one white frame sells the cut to black and white
  }
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
