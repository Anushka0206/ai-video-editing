T.callout = (box, s) => {
  const h = s.hero[0], c = h.call, art = svg(box, "0 0 1080 1920", `<path d="M ${c.x1} ${c.y1} L ${c.x2} ${c.y2} L ${c.x3} ${c.y2}"/><circle cx="${c.x1}" cy="${c.y1}" r="11"/>`);
  art.classList.add("coart");
  const p = art.querySelector("path"), lab = el("colab", box, h.text);
  p.setAttribute("pathLength", "1"); p.setAttribute("stroke-dasharray", "1 1");
  lab.style.cssText = `${c.right ? "left" : "right"}:${c.right ? c.x3 : 1080 - c.x3}px;top:${c.y2}px;font-size:${h.px}px`;
  tl.fromTo(art, { opacity: 0 }, { opacity: 1, duration: .1 }, h.at);
  tl.fromTo(p, { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: .35, ease: "power2.out" }, h.at);
  tl.fromTo(lab, { opacity: 0, x: c.right ? -40 : 40 }, { opacity: 1, x: 0, duration: .3, ease: "expo.out" }, h.at + .3);
  if (!s.exit) tl.to([art, lab], { opacity: 0, duration: .14 }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
