// a sentence turning in a circle around the head; the part behind the head is hidden by the cutout
T.ring_text = (box, s) => {
  const h = s.hero[0], a = h.ring, art = svg(behind(s) || box, "0 0 1080 1920", ""), id = "ring" + Math.round(s.start * 1000);
  art.classList.add("arcart");
  const text = (h.text.toUpperCase().replace(/[&<>]/g, "") + "  \u2022  ").repeat(a.times);
  art.innerHTML = `<path id="${id}" d="M ${a.cx - a.r} ${a.cy} a ${a.r} ${a.r} 0 1 1 ${2 * a.r} 0 a ${a.r} ${a.r} 0 1 1 ${-2 * a.r} 0"/><text font-size="${a.px}"><textPath href="#${id}" textLength="${Math.round(2 * Math.PI * a.r)}">${text}</textPath></text>`;
  art.style.transformOrigin = `${a.cx}px ${a.cy}px`;
  tl.fromTo(art, { opacity: 0, scale: .5 }, { opacity: 1, scale: 1, duration: .45, ease: "back.out(1.5)" }, s.start + .05);
  tl.fromTo(art, { rotation: 0 }, { rotation: 55 * (s.end - s.start), duration: s.end - s.start, ease: "none" }, s.start);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
