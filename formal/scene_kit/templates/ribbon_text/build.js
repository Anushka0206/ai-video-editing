T.ribbon_text = (box, s) => {
  const h = s.hero[0], r = h.ribbon, id = "rib" + Math.round(s.start * 1000), art = svg(box, "0 0 1080 1920", "");
  art.classList.add("ribart");
  const d = `M -80 ${r.y + 50} C 180 ${r.y - 110}, 380 ${r.y + 130}, 560 ${r.y} S 920 ${r.y - 120}, 1160 ${r.y + 30}`;
  art.innerHTML = `<path class="band" d="${d}" stroke-width="${Math.round(r.px * 1.5)}" pathLength="1" stroke-dasharray="1 1"/><path id="${id}" class="guide" d="${d}"/><text font-size="${r.px}" dy="${Math.round(r.px * .34)}"><textPath href="#${id}" startOffset="50%" text-anchor="middle">${h.text.toUpperCase().replace(/[&<>]/g, "")}</textPath></text>`;
  const band = art.querySelector(".band"), text = art.querySelector("text"), tp = art.querySelector("textPath");
  tl.fromTo(band, { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: .5, ease: "power2.out" }, Math.max(s.start, h.at - .3));
  tl.fromTo(text, { opacity: 0 }, { opacity: 1, duration: .2 }, h.at + .1);
  tl.fromTo(tp, { attr: { startOffset: "38%" } }, { attr: { startOffset: "56%" }, duration: Math.max(.4, s.end - h.at), ease: "none" }, h.at);
  if (!s.exit) tl.to(art, { opacity: 0, duration: .14 }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
