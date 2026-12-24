// the look itself is drawn on the speaker's picture by the camera (dots); this page sets the words
T.halftone_speaker = (box, s) => {
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
