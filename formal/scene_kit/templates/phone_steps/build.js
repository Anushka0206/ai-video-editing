const STEP = ['<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/><path d="M8.5 12.2l2.4 2.4 4.6-5"/></svg><b style="width:56%"></b>',
  '<svg viewBox="0 0 24 24"><path d="M12 21s-6-5.6-6-10a6 6 0 0112 0c0 4.4-6 10-6 10z"/><circle cx="12" cy="11" r="2"/></svg><b style="width:38%;opacity:.45"></b>',
  '<u><svg viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg></u>', '<em></em>'];
T.phone_steps = (box, s) => {
  const ground = el("ground", box);
  if (s.from_flood) tl.fromTo(ground, { backgroundColor: B.accent }, { backgroundColor: box.style.getPropertyValue("--paper") || B.paper, duration: .4, ease: "power2.inOut" }, s.start);
  const phone = el("wire", box);
  el("ear", phone);
  tl.fromTo(phone, { y: 340, opacity: 0, rotation: 6 }, { y: 0, opacity: 1, rotation: 0, duration: .6, ease: "expo.out" }, s.start + .02);
  bob(phone, s.start + .7, s.end - .1, 1.2, { y: -16 });
  s.beats.forEach((t, i) => {
    const row = el("step k" + i % 4, phone);
    row.style.top = 112 + i * 124 + "px";
    row.innerHTML = STEP[i % 4];
    tl.fromTo(row, { x: -70, opacity: 0, scale: .92 }, { x: 0, opacity: 1, scale: 1, duration: .38, ease: "power4.out" }, t);
    const tap = el("tap", phone);  // a finger tap where the part appears
    tap.style.top = 142 + i * 124 + "px";
    at(tap, { opacity: .7, scale: .2 }, { opacity: 0, scale: 1.6, duration: .45, ease: "power2.out" }, t);
  });
  for (let i = 0; i < 2; i++) el("rest", phone).style.bottom = 54 + i * 34 + "px";
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
