// the copies of the speaker are drawn with the cutout; this page only dims the room a little and sets the words
T.clone_trio = (box, s) => {
  const back = behind(s);
  if (back) tl.fromTo(el("ctdim", back), { opacity: 0 }, { opacity: 1, duration: .3 }, s.start);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
