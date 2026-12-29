// The key word in a solid label on the chest, a ring drawing itself behind it.
T.label_box = (box, s) => {
  const h = s.hero[0], red = B.lockup !== "earthy" && /galti|nuksan|mistake|problem|loss|rent|mat |nahi|warning|ruko|dont|don't/i.test(h.text + " ");
  svg(box, "0 0 1080 1920", '<circle cx="540" cy="1170" r="150"/>').classList.add("lb-ring", red ? "red" : "gold");
  const c = box.querySelector(".lb-ring circle"); c.setAttribute("pathLength", "1"); c.setAttribute("stroke-dasharray", "1 1");
  tl.fromTo(c, { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: .4, ease: "power2.out" }, h.at);
  const lab = el("lb " + (red ? "red" : "gold") + (B.lockup === "earthy" ? " rust" : ""), box, h.text.replace(/[.,!?]+$/, ""));
  document.fonts.ready.then(() => { if (lab.offsetWidth > 940) lab.style.fontSize = Math.floor(116 * 940 / lab.offsetWidth) + "px"; });
  tl.fromTo(lab, { opacity: 0, scaleX: .2 }, { opacity: 1, scaleX: 1, duration: .24, ease: "back.out(1.8)" }, h.at);
  if (!s.exit) tl.to([lab, c], { opacity: 0, duration: .14 }, s.end - .16);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
