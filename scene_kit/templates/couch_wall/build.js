T.couch_wall = (box, s) => {
  const room = el("cwroom", box), n = s.hero.length;
  const at = n === 2 ? [[90, 470], [570, 470]] : n === 3 ? [[90, 290], [570, 290], [330, 670]] : [[90, 290], [570, 290], [90, 670], [570, 670]];
  svg(room, "0 0 1080 700", '<g stroke="none"><rect x="90" y="120" width="900" height="300" rx="80" fill="#2b2d27"/><rect x="40" y="300" width="1000" height="230" rx="70" fill="#373a32"/><rect x="40" y="220" width="170" height="300" rx="70" fill="#41453b"/><rect x="870" y="220" width="170" height="300" rx="70" fill="#41453b"/><rect x="230" y="270" width="300" height="130" rx="40" fill="#484c41"/><rect x="550" y="270" width="300" height="130" rx="40" fill="#484c41"/><rect x="120" y="520" width="34" height="80" fill="#1b1c18"/><rect x="926" y="520" width="34" height="80" fill="#1b1c18"/><rect x="0" y="600" width="1080" height="100" fill="#22231e"/></g>').classList.add("cwsofa");
  s.hero.forEach((h, i) => {
    const f = el("cwframe" + (i === n - 1 ? " last" : ""), room), t = el("", f, h.text);
    f.style.left = at[i][0] + "px"; f.style.top = at[i][1] + "px"; t.style.fontSize = h.px + "px";
    tl.fromTo(f, { y: -90, opacity: 0, rotation: i % 2 ? 9 : -9 }, { y: 0, opacity: 1, rotation: i % 2 ? 1.5 : -1.5, duration: .55, ease: "back.out(1.8)" }, h.at);
  });
  tl.fromTo(room, { scale: 1.08 }, { scale: 1, duration: s.end - s.start, ease: "sine.out" }, s.start);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
