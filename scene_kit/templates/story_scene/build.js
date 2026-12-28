T.story_scene = (box, s) => {
  if (s.clip) box.classList.add("playing");  // the video itself is put under the page by the app
  else box.classList.add("world");
  const card = B.story === "card" ? el("stcard", box) : box;  // a style may show the picture as a rounded card on black
  const img = s.clip ? null : el("stimg", card, "", "img");
  if (img) img.src = s.photo;
  el("stshade", card);
  const far = P.scenes.filter(x => x.type === "story_scene" && x.start < s.start).length % 2;
  if (img) tl.fromTo(img, { scale: far ? 1.22 : 1.06, xPercent: far ? 3 : -3 }, { scale: far ? 1.06 : 1.22, xPercent: far ? -3 : 3, duration: s.end - s.start, ease: "none" }, s.start);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
