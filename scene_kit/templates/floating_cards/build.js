const CHIP = ['<circle cx="12" cy="12" r="8"/><path d="M8.5 12.2l2.4 2.4 4.6-5"/>', '<path d="M12 21s-6-5.6-6-10a6 6 0 0112 0c0 4.4-6 10-6 10z"/><circle cx="12" cy="11" r="2"/>',
  '<path d="M5 6h14v10H10l-4 3v-3H5z"/>', '<path d="M12 4l2.4 5 5.6.7-4.1 3.8 1.1 5.5-5-2.8-5 2.8 1.1-5.5L4 9.7 9.6 9z"/>'];
T.floating_cards = (box, s) => {
  el("scrim", box);
  s.chips.forEach((c, i) => {
    const chip = el("chip", box), t = c.t;
    chip.style.cssText = `left:${c.x}px;top:${c.y}px;width:${c.size}px;height:${c.size}px`;
    svg(chip, "0 0 24 24", CHIP[i % CHIP.length]);
    el("ln", chip); el("ln two", chip);
    tl.fromTo(chip, { y: 110, scale: .35, opacity: 0, rotation: i % 2 ? 16 : -16 }, { y: 0, scale: 1, opacity: 1, rotation: 0, duration: .5, ease: "back.out(1.9)" }, t);
    bob(chip, t + .5, s.end - .2, .8 + i * .12, { yPercent: -8 });
    if (!s.exit) tl.to(chip, { opacity: 0, scale: .7, duration: .14, ease: "power2.in" }, s.end - .16);
  });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
