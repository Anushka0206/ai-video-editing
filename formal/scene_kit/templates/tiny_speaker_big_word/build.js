// the paper ground and the small speaker are drawn on the speaker frames; here only the words
T.tiny_speaker_big_word = (box, s) => {
  const h = s.hero[0], w = el("tsw", box), t = el("disp", w, h.text);
  t.style.fontSize = h.px + "px"; w.style.top = h.top + "px"; w.style.height = Math.round(h.px * .86) + "px";
  tl.fromTo(w, { opacity: 0, y: 90 }, { opacity: 1, y: 0, duration: .34, ease: "expo.out" }, h.at);
  if (!s.exit) tl.to(w, { opacity: 0, duration: .14 }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
