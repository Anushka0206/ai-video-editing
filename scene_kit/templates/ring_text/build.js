// a sentence turning in a circle around the head; the part behind the head is hidden by the cutout
T.ring_text = (box, s) => {
  const h = s.hero[0], a = h.ring, text = (h.text.toUpperCase().replace(/[&<>]/g, "") + "  \u2022  ").repeat(a.times);
  const draw = (parent, clip, n) => {
    const wrap = a.tilt ? el("ringtilt", parent) : parent, art = svg(wrap, "0 0 1080 1920", ""), id = "ring" + Math.round(s.start * 1000) + n;
    if (a.tilt) wrap.style.cssText = `transform-origin:${a.cx}px ${a.cy}px;transform:perspective(1500px) rotateX(${a.tilt}deg);clip-path:${clip}`;
    art.classList.add("arcart");
    art.innerHTML = `<path id="${id}" d="M ${a.cx - a.r} ${a.cy} a ${a.r} ${a.r} 0 1 1 ${2 * a.r} 0 a ${a.r} ${a.r} 0 1 1 ${-2 * a.r} 0"/><text font-size="${a.px}"><textPath href="#${id}" textLength="${Math.round(2 * Math.PI * a.r)}">${text}</textPath></text>`;
    art.style.transformOrigin = `${a.cx}px ${a.cy}px`;
    tl.fromTo(art, { opacity: 0, scale: .5 }, { opacity: 1, scale: 1, duration: .45, ease: "back.out(1.5)" }, s.start + .05);
    tl.fromTo(art, { rotation: 0 }, { rotation: (a.tilt ? 34 : 55) * (s.end - s.start), duration: s.end - s.start, ease: "none" }, s.start);
  };
  if (a.tilt) {  // round the body: the far half behind the speaker, the near half in front
    draw(behind(s) || box, `inset(0 0 ${1920 - a.cy}px 0)`, "a");
    draw(box, `inset(${a.cy}px 0 0 0)`, "b");
  } else draw(behind(s) || box, "", "");
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
