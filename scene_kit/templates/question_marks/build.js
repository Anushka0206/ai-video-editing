// Question marks around the speaker, behind them.
T.question_marks = (box, s) => {
  const b = behind(s) || box;
  [[60, 330, 340, -12], [800, 190, 200, 14], [730, 900, 440, 10]].forEach(([x, y, size, turn], i) => {
    const q = el("qm", b, "?"); q.style.cssText = `left:${x}px;top:${y}px;font-size:${size}px`;
    tl.fromTo(q, { opacity: 0, scale: 0, rotation: turn * 3 }, { opacity: 1, scale: 1, rotation: turn, duration: .3, ease: "back.out(2)" }, s.start + .08 + i * .14);
    tl.fromTo(q, { y: 0 }, { y: -26, duration: Math.max(.2, s.end - s.start - .6), ease: "none", immediateRender: false }, s.start + .5);
    tl.to(q, { opacity: 0, duration: .12 }, s.end - .12);
  });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
