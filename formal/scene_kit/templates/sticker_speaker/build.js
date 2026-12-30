// white sticker line around the speaker (drawn with the cutout), dimmed room and a turning burst behind the head
T.sticker_speaker = (box, s) => {
  const back = behind(s), [x, y] = s.burst;
  if (back) {
    tl.fromTo(el("stdim", back), { opacity: 0 }, { opacity: 1, duration: .25 }, s.start);
    const b = el("stburst", back);
    b.style.left = (x - 560) + "px"; b.style.top = (y - 560) + "px";
    tl.fromTo(b, { scale: .2, opacity: 0, rotation: -40 }, { scale: 1, opacity: 1, rotation: 0, duration: .5, ease: "back.out(1.6)" }, s.start + .05);
    tl.to(b, { rotation: 30, duration: Math.max(.3, s.end - s.start - .6), ease: "none" }, s.start + .56);
  }
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
