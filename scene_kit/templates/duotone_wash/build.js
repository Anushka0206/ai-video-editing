// the look itself is drawn on the speaker's picture by the camera (duo); this page sets the words
T.duotone_wash = (box, s) => {
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
