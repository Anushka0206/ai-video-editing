// each digit of a spoken number sits in its own tile and rolls up to its value; the counted word lands under it
T.number_flip = (box, s) => {
  box.classList.add("world");
  el("ground", box);
  const h = s.hero[0], row = el("nfrow", box), chars = [...h.text], n = chars.filter(c => /\d/.test(c)).length;
  const size = Math.min(300, Math.floor(940 / Math.max(1.6, n * .82 + (chars.length - n) * .5)));
  row.style.fontSize = size + "px";
  chars.forEach((c, i) => {
    if (!/\d/.test(c)) return el("nfsign", row, c);
    const tile = el("nftile", row), strip = el("nfstrip", tile), turns = 10 + +c;
    for (let k = 0; k <= turns; k++) el("nfd", strip, String(k % 10));
    tl.fromTo(tile, { y: -70, opacity: 0, rotation: i % 2 ? 6 : -6 }, { y: 0, opacity: 1, rotation: i % 2 ? 2 : -2, duration: .24, ease: "back.out(1.7)" }, h.at + i * .06);
    tl.fromTo(strip, { yPercent: 0 }, { yPercent: -100 * turns / (turns + 1), duration: .75 + i * .12, ease: "power3.out" }, h.at + i * .06);
  });
  if (h.label) {
    const l = el("nflabel", box, h.label);
    tl.fromTo(l, { opacity: 0, scale: 1.5 }, { opacity: 1, scale: 1, duration: .26, ease: "back.out(1.4)" }, h.at + .5);
  }
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
