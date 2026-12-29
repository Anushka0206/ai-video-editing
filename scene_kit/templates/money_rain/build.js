// Bank notes fluttering down behind the speaker: drawn in full (frame, medallion, value, serial, sheen), in three depths, each one tumbling and swaying.
// An original design in the colours of a high-value rupee note, not a copy of any real one.
T.money_rain = (box, s) => {
  if (s.rain) return void s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));  // real footage of notes is laid behind the speaker instead
  const b = behind(s) || box, long = Math.max(.8, s.end - s.start);
  const art = '<svg viewBox="0 0 340 154" width="340" height="154">'
    + '<rect width="340" height="154" rx="6" fill="#b9b6a4"/>'
    + '<rect x="9" y="9" width="322" height="136" rx="4" fill="#cfccb9" stroke="#6d6b58" stroke-width="2"/>'
    + '<g fill="none" stroke="#8d8a72" stroke-width="1">' + [20, 27, 34, 41, 48].map(r => `<circle cx="236" cy="77" r="${r}" stroke-dasharray="3 2"/>`).join("")
    + [0, 1, 2, 3, 4, 5].map(k => `<path d="M14 ${112 + k * 5} q 40 -14 80 0 t 80 0 t 80 0 t 72 0"/>`).join("") + "</g>"
    + '<rect x="150" y="9" width="9" height="136" fill="#4f7d68" opacity=".75"/>'
    + '<circle cx="236" cy="77" r="17" fill="#8a8770"/><text x="236" y="86" font-size="26" text-anchor="middle" fill="#efecdd">&#8377;</text>'
    + '<text x="24" y="62" font-size="40" font-weight="700" fill="#3f3d30">&#8377;500</text>'
    + '<text x="24" y="84" font-size="11" letter-spacing="2" fill="#4c4a3b">FIVE HUNDRED</text>'
    + '<text x="316" y="134" font-size="30" font-weight="700" text-anchor="end" fill="#3f3d30">500</text>'
    + '<text x="24" y="30" font-size="12" letter-spacing="1.5" fill="#9a3f2c">4DK 208617</text>'
    + '<text x="316" y="30" font-size="12" letter-spacing="1.5" text-anchor="end" fill="#9a3f2c">4DK 208617</text></svg>';
  for (let i = 0; i < 14; i++) {
    const depth = i % 3, size = [.78, 1, 1.25][depth], n = el("note d" + depth, b, "");
    n.innerHTML = art + '<i></i>';
    const x = 130 + (i * 263) % 470, sway = 26 + (i % 4) * 9, turn = (i % 2 ? 1 : -1) * (8 + (i * 13) % 34);
    n.style.left = x + "px";
    const t = s.start + (i % 7) * .07, fall = long * [1.35, 1.12, .95][depth] + .2;
    tl.fromTo(n, { y: -180 - (i % 5) * 80, scale: size }, { y: 1500, scale: size, duration: fall, ease: "power1.in" }, t);
    tl.fromTo(n, { x: -sway }, { x: sway, duration: .55 + (i % 3) * .12, ease: "sine.inOut", yoyo: true, repeat: Math.ceil(fall / .55) }, t);
    tl.fromTo(n, { rotation: turn, rotationX: (i * 47) % 40 - 20, rotationY: -24 }, { rotation: -turn * .6, rotationX: (i * 47) % 40 + 24 * (i % 2 ? 1 : -1), rotationY: 26, duration: fall, ease: "none" }, t);
    tl.fromTo(n.lastChild, { xPercent: -130 }, { xPercent: 130, duration: .9, ease: "none", repeat: Math.ceil(fall / .9) }, t);  // light runs over the paper as it turns
    tl.to(n, { opacity: 0, duration: .18 }, s.end - .18);
  }
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
