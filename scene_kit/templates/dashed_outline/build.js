// the walking dashes are drawn with the cutout, on the speaker frames
T.dashed_outline = (box, s) => {
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
