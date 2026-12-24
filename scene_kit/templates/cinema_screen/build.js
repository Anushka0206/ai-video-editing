T.cinema_screen = (box, s) => {
  box.classList.add("world");
  el("cnscr", box); const seats = el("cnseats", box); for (let i = 0; i < 9; i++) { const h = el("", seats, "", "b"); h.style.cssText = `left:${-60 + i * 136 + (i % 2) * 20}px;bottom:${(i % 3) * 46}px`; }
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
