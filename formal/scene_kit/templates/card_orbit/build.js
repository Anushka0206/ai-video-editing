// a ring of cards in 3D; it turns so that each card faces the viewer on its own word
T.card_orbit = (box, s) => {
  box.classList.add("world");
  const stage = el("costage", box), ring = el("coring", stage), n = s.hero.length, step = 62, R = 660;  // a fan, not a full ring: the neighbouring cards stay in sight
  const cards = s.hero.map((h, k) => {
    const c = el("cocard", ring);
    el("con", c, "0" + (k + 1));
    el("cot", c, h.text).style.fontSize = h.px + "px";
    c.style.transform = `rotateY(${k * step}deg) translateZ(${R}px)`;
    return c;
  });
  drive(s.start, s.end - s.start, t => {
    const now = s.start + t;
    let a = -step * .45;  // the first card is already in view before its word
    s.hero.forEach((h, k) => {
      const u = Math.max(0, Math.min(1, (now - h.at + .25) / .45));
      a += (k * step - (k ? (k - 1) * step : -step * .45)) * u * u * (3 - 2 * u);
    });
    a += Math.sin(t * 1.7) * 5;  // never quite still, and never drifting off centre
    ring.style.transform = `translateZ(${-R}px) rotateY(${-a}deg)`;
    cards.forEach((c, k) => { c.style.opacity = .35 + .65 * Math.max(0, 1 - Math.abs(k * step - a) / step); });
  });
  tl.fromTo(stage, { opacity: 0, scale: .7 }, { opacity: 1, scale: 1, duration: .4, ease: "expo.out" }, s.start + .05);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
