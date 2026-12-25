T.stack_cards = (box, s) => {
  const ground = el("ground", box), cards = [];
  if (s.from_flood) tl.fromTo(ground, { backgroundColor: B.accent }, { backgroundColor: box.style.getPropertyValue("--paper") || B.paper, duration: .4, ease: "power2.inOut" }, s.start);
  s.hero.forEach((h, i) => {
    const card = el("scard" + (i === s.hero.length - 1 ? " last" : ""), box), text = (el("no", card, String(i + 1)), el("txt", card));
    card.style.top = h.y + "px"; text.style.fontSize = h.px + "px";
    h.words.forEach(w => tl.fromTo(el("", text, w.text, "span"), { opacity: .25 }, { opacity: 1, duration: .1, ease: "none" }, w.start));
    tl.fromTo(card, { y: 260, opacity: 0, scale: .84, rotation: i % 2 ? 5 : -5 }, { y: 0, opacity: 1, scale: 1, rotation: 0, duration: .5, ease: "back.out(1.5)" }, h.at);
    cards.forEach(c => tl.to(c, { x: "+=" + (i % 2 ? 10 : -10), duration: .3, ease: "power2.out" }, h.at + .05));  // the stack reacts to the new card
    cards.push(card);
  });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
