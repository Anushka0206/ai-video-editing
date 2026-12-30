T.scribble_circle = (box, s) => {
  const h = s.hero[0], w = el("hw2 sc", box), t = el("disp", w, h.text);
  t.style.fontSize = h.px + "px"; w.style.top = h.top + "px"; w.style.height = Math.round(h.px * .86) + "px";
  tl.fromTo(w, { opacity: 0, scale: .7 }, { opacity: 1, scale: 1, duration: .25, ease: "back.out(1.8)" }, h.at);
  const art = svg(w, "0 0 1000 300", '<path d="M70 150 C 60 40, 420 10, 640 22 S 960 70, 935 160 S 620 290, 380 280 S 30 250, 60 140"/><path d="M90 170 C 100 60, 480 30, 700 44 S 950 110, 900 190 S 540 276, 330 262"/>');
  art.querySelectorAll("path").forEach((p, i) => { p.setAttribute("pathLength", "1"); p.setAttribute("stroke-dasharray", "1 1"); tl.fromTo(p, { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: .45, ease: "power2.out" }, h.at + .2 + i * .3); });
  if (!s.exit) tl.to(w, { opacity: 0, duration: .14 }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
