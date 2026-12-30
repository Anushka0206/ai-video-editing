// the look itself is drawn on the speaker's picture by the camera (dots); this page sets the words
T.halftone_speaker = (box, s) => {
  el("lookshade", box).style.top = (s.band[0] - 120) + "px";  // the words must stay readable on a busy picture
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
