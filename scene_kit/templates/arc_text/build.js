// words on a curve around the head, from the reference reels
T.arc_text = (box, s) => {
  const h = s.hero[0], a = h.arc, art = svg(behind(s) || box, "0 0 1080 1920", ""), id = "arc" + Math.round(s.start * 1000);
  art.classList.add("arcart");
  art.innerHTML = `<path id="${id}" d="M ${a.cx - a.r} ${a.cy} A ${a.r} ${a.r} 0 0 1 ${a.cx + a.r} ${a.cy}"/><text font-size="${a.px}"><textPath href="#${id}" startOffset="50%" text-anchor="middle">${h.text.toUpperCase().replace(/[&<>]/g, "")}</textPath></text>`;
  art.style.transformOrigin = `${a.cx}px ${a.cy}px`;
  tl.fromTo(art, { rotation: -55, opacity: 0 }, { rotation: -5, opacity: 1, duration: .55, ease: "back.out(1.4)" }, h.at);
  tl.to(art, { rotation: 5, duration: Math.max(.3, s.end - h.at - .6), ease: "sine.inOut" }, h.at + .56);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
