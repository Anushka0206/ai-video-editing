T.strike_replace = (box, s) => {
  const [a, b] = s.hero, w = el("srwrap", box);
  w.style.top = a.top + "px";
  const one = el("srold", w, a.text), two = el("srnew", w, b.text);
  one.style.fontSize = a.px + "px"; two.style.fontSize = b.px + "px";
  tl.fromTo(one, { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: .25, ease: "power3.out" }, a.at);
  const cut = Math.max(a.at + .35, b.at - .3);
  tl.fromTo(el("", one, "", "i"), { scaleX: 0 }, { scaleX: 1, duration: .22, ease: "power2.out" }, cut);
  tl.to(one, { opacity: .5, scale: .85, duration: .2 }, cut + .2);
  tl.fromTo(two, { opacity: 0, scale: 1.6 }, { opacity: 1, scale: 1, duration: .3, ease: "back.out(1.8)" }, Math.max(b.at, cut + .15));
  if (!s.exit) tl.to(w, { opacity: 0, duration: .14 }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
