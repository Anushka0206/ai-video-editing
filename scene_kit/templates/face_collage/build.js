// the pasted eyes and mouth are drawn on the speaker frames
T.face_collage = (box, s) => {
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
