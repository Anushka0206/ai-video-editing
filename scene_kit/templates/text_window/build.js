// the speaker shows through the letters of one word; the cover is a dark sheet with the word cut out of it
T.text_window = (box, s) => {
  const h = s.hero[0], w = h.win, id = "tw" + Math.round(s.start * 1000), art = svg(box, "0 0 1080 1920", "");
  art.classList.add("twart");
  art.innerHTML = `<mask id="${id}"><rect x="-2000" y="-2000" width="5080" height="5920" fill="#fff"/><g class="twg"><text transform="translate(540 ${w.y}) scale(${w.squeeze} 1)" text-anchor="middle" font-size="${w.px}" fill="#000">${h.text.toUpperCase().replace(/[&<>]/g, "")}</text></g></mask><rect class="twsheet" x="0" y="0" width="1080" height="1920" mask="url(#${id})"/>`;
  const g = art.querySelector(".twg"), origin = `540 ${w.y - w.px * .36}`;
  tl.fromTo(art, { opacity: 0 }, { opacity: 1, duration: .22, ease: "power2.out" }, s.start);
  tl.fromTo(g, { scale: .55, svgOrigin: origin }, { scale: 1, svgOrigin: origin, duration: .5, ease: "expo.out" }, s.start);
  tl.to(g, { scale: 1.06, svgOrigin: origin, duration: Math.max(.2, s.end - s.start - .9), ease: "none" }, s.start + .5);
  tl.to(g, { scale: 26, svgOrigin: origin, duration: .38, ease: "power3.in" }, s.end - .4);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
