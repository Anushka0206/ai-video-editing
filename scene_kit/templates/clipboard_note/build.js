T.clipboard_note = (box, s) => {
  box.classList.add("world");
  const b = el("clb", box); el("clc", b); el("clp", b);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
