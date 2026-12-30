T.green_screen = (box, s) => {
  const back = behind(s);
  if (back) {
    const sky = el("gssky", back), rays = el("gsrays", sky), floor = el("gsfloor", el("gspersp", sky));
    tl.fromTo(sky, { clipPath: "inset(0% 100% 0% 0%)" }, { clipPath: "inset(0% 0% 0% 0%)", duration: .35, ease: "power3.out" }, s.start);
    tl.fromTo(rays, { rotation: 0 }, { rotation: 24, duration: s.end - s.start, ease: "none" }, s.start);
    tl.fromTo(floor, { backgroundPositionY: "0px" }, { backgroundPositionY: (140 * Math.round((s.end - s.start) * 2)) + "px", duration: s.end - s.start, ease: "none" }, s.start);
  }
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
