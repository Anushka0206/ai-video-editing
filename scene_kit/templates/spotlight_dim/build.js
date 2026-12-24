// the look itself is drawn on the speaker's picture by the camera (spot); this page sets the words
T.spotlight_dim = (box, s) => {
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
