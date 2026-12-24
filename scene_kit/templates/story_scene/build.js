T.story_scene = (box, s) => {
  box.classList.add("world");
  const img = el("stimg", box, "", "img");
  img.src = s.photo;
  el("stshade", box);
  const far = P.scenes.filter(x => x.type === "story_scene" && x.start < s.start).length % 2;
  tl.fromTo(img, { scale: far ? 1.22 : 1.06, xPercent: far ? 3 : -3 }, { scale: far ? 1.06 : 1.22, xPercent: far ? -3 : 3, duration: s.end - s.start, ease: "none" }, s.start);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
