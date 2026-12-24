T.framework = (box, s) => {
  el("ground", box);
  const [top, ...rest] = s.hero, gap = rest.length > 1 ? 800 / rest.length : 260;
  const lines = svg(box, "0 0 1080 1920", "");
  lines.classList.add("fwlines");
  const node = (h, y, cls) => {
    const b = el("fwnode " + cls, box, h.text);
    b.style.top = y + "px"; b.style.fontSize = h.px + "px";
    tl.fromTo(b, { opacity: 0, scale: .4 }, { opacity: 1, scale: 1, duration: .45, ease: "back.out(1.9)" }, h.at);
    return b;
  };
  node(top, 300, "root");
  rest.forEach((h, i) => {
    const y = 620 + i * Math.min(220, gap);
    node(h, y, "leaf");
    const p = document.createElementNS(NS, "path");
    p.setAttribute("d", `M ${170 + i * 36} 470 V ${y + 80} H 330`); p.setAttribute("pathLength", "1"); p.setAttribute("stroke-dasharray", "1 1");
    lines.appendChild(p);
    tl.fromTo(p, { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: .35, ease: "power2.out" }, Math.max(s.start, h.at - .25));
  });
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
