// the look itself is drawn on the speaker's picture by the camera (duo); this page sets the words
T.duotone_wash = (box, s) => {
  el("lookshade", box).style.top = (s.band[0] - 120) + "px";  // the words must stay readable on a busy picture
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
