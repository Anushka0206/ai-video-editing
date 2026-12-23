T.kinetic_words = (box, s) => {
  const b = behind(s) || box;
  el("scrim", box);
  s.hero.forEach(h => {
    const k = el("kin", b), d = h.dir;
    k.style.cssText = `left:${h.x}px;top:${h.y}px;font-size:${h.px}px`;
    gsap.set(k, { rotation: h.rot });
    [.18, .34, 1].forEach((o, n) => {  // two ghosts trail the word and die away
      const c = el("copy", k);
      el("disp", c, h.text, "span");
      gsap.set(c, { xPercent: -50, yPercent: -50 });
      if (n < 2) return at(c, { opacity: o, x: d * 170, skewX: -d * 16 }, { opacity: 0, x: 0, skewX: 0, duration: .44, ease: "expo.out" }, h.at + (2 - n) * .04);
      tl.fromTo(c, { opacity: 0, x: d * 170, skewX: -d * 16, scaleY: 1.25 }, { opacity: 1, x: 0, skewX: 0, scaleY: 1, duration: .22, ease: "expo.out" }, h.at);
      tl.to(c, { x: -d * 12, duration: Math.max(.05, h.out - h.at - .32), ease: "none" }, h.at + .22);
      tl.to(c, { opacity: 0, x: -d * 80, skewX: d * 10, duration: .1, ease: "power2.in" }, h.out - .1);
    });
  });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
