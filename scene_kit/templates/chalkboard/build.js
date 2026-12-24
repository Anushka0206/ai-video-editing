T.chalkboard = (box, s) => {
  box.classList.add("world");
  const b = el("chb", box); el("chs", box); el("chf", b);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
