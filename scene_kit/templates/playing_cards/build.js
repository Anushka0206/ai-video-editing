T.playing_cards = (box, s) => {
  box.classList.add("world");
  const n = s.hero.length;
  s.hero.forEach((h, i) => {
    const c = el("pcard", box), k = i - (n - 1) / 2;
    c.style.left = (540 - 150 + k * 300) + "px";
    el("pk", c, "AKQ"[i]); el("pt", c, h.text).style.fontSize = h.px + "px"; el("pk low", c, "AKQ"[i]);
    tl.fromTo(c, { y: -1300, rotation: 80 * (k || 1), opacity: 0 }, { y: 0, rotation: k * 7, opacity: 1, duration: .5, ease: "power3.out" }, Math.max(h.at, s.start + .15));
  });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
