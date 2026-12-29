// A lockup: a small lead-in over one huge word, the word behind the cut-out speaker. The picture itself is left as it is.
T.word_lockup = (box, s) => {
  const h = s.hero[0], b = s.front ? box : behind(s);
  if (s.front && B.lockup === "earthy") tl.fromTo(el("wl-shade", box), { opacity: 0 }, { opacity: 1, duration: .2 }, s.start);  // the chest headline stands on a soft dark foot
  if (b) {
    const P = s.pal || { light: false, accent: "#8fc4ff", ink: "#ffffff" };
    const w = el("wl wl-" + B.lockup + (s.lettering ? " l-" + s.lettering : "") + (B.lockup === "gold" ? " face" + (Math.round(s.start * 7) % 3) : ""), b);
    w.style.top = h.top + "px";
    w.style.cssText += `--accent:${P.accent};--g1:${P.light ? P.accent : "#ffffff"};--g2:${P.light ? P.ink : P.accent};--edge:${P.light ? "rgba(255,255,255,.9)" : "rgba(5,8,16,.55)"}`;
    const big = el("wl-hero", w, B.motion === "reveal" ? h.text.replace(/\n/g, " ") : h.text, "span");  // one line: a second line would sink behind the head
    const reveal = B.motion === "reveal";  // one motion language: the words rise out of a mask, the letter spacing settles, a thin rule draws
    big.style.fontSize = h.px + "px";
    document.fonts.ready.then(() => { if (big.offsetWidth > (reveal ? 920 : 1000)) big.style.fontSize = Math.floor(parseFloat(big.style.fontSize) * (reveal ? 920 : 1000) / big.offsetWidth) + "px"; });
    if (reveal && !s.front && s.matte && h.text.length <= 9) document.fonts.ready.then(() => {  // depth: a word fitted smaller is lowered again, so its foot stays behind the speaker's head
      const lines = h.text.split("\n").length, size = parseFloat(big.style.fontSize);
      w.style.top = Math.max(230, Math.round(h.top + lines * h.px - .22 * h.px - size * 1.02)) + "px";
    });
    if (reveal) {
      const open = "inset(-30% -10% -30% -10%)";
      tl.fromTo(big, { opacity: 0, yPercent: 70, clipPath: "inset(-30% -10% 100% -10%)", letterSpacing: ".08em" },
        { opacity: 1, yPercent: 0, clipPath: open, letterSpacing: ".005em", duration: .42, ease: "expo.out" }, h.at);
      if (!(s.tail || []).length) {
        const rule = el("wl-rule", w, "", "i");
        rule.style.top = Math.round(h.px * 1.04) + "px";
        tl.fromTo(rule, { scaleX: 0 }, { scaleX: 1, duration: .45, ease: "power3.inOut" }, h.at + .18);
      }
      tl.to(big, { yPercent: -22, duration: .16, ease: "power2.in" }, s.end - .16);
    } else if (B.lockup === "earthy") {  // one motion every time: the letters rise one after another
      const text = big.textContent; big.textContent = "";
      const letters = Array.from(text).map(c => el("wl-ch", big, c, "span"));
      tl.fromTo(letters, { opacity: 0, y: 90, rotationX: -80, filter: "blur(12px)" },
        { opacity: 1, y: 0, rotationX: 0, filter: "blur(0px)", duration: .3, stagger: Math.min(.04, .3 / letters.length), ease: "back.out(1.6)" }, h.at);
    }
    const slide = Math.round(s.start * 10) % 2;  // the word slides in, or swells in with a glow: the two take turns
    if (B.lockup !== "earthy") tl.fromTo(big, B.lockup === "cine" ? { opacity: 0, y: 90, filter: "blur(16px)" } : slide ? { opacity: 0, x: -110, filter: "blur(18px)" } : { opacity: 0, scale: .35, filter: "blur(10px)" },
      { opacity: 1, x: 0, y: 0, scale: 1, filter: "blur(0px)", duration: .2, ease: "power3.out" }, h.at);
    if (false) {  // red and blue ghosts jitter off the word, then settle
      [[-22, 8], [18, -6], [-9, 3], [0, 0]].forEach(([x, k], i) => tl.set(big, { textShadow: x ? `${x}px 0 0 rgba(255,32,64,.8), ${-x}px ${k}px 0 rgba(24,120,255,.8)` : "", skewX: k }, h.at + .06 + i * .05));
    }
    if (!reveal) tl.fromTo(big, { letterSpacing: "0em" }, { letterSpacing: ".012em", duration: Math.max(.2, s.end - h.at - .2), ease: "none", immediateRender: false }, h.at + .2);
    tl.to(w, { opacity: 0, duration: .12 }, s.end - .12);
    const lead = s.lead || [];
    if (lead.length) {
      const l = el("wl-lead", w);
      if (P.light) { l.style.color = P.ink; l.style.textShadow = "0 0 6px rgba(255,255,255,.95),0 2px 14px rgba(255,255,255,.9)"; }  // white letters vanish on a light wall
      l.style.top = (B.lockup === "cine" ? -112 : -100) + "px";
      lead.forEach(x => { const e = el("", l, x.text, "span");
        tl.fromTo(e, { opacity: 0, y: 14, filter: "blur(6px)" }, { opacity: 1, y: 0, filter: "blur(0px)", duration: .16, ease: "power2.out" }, Math.max(s.start + .02, x.start - .05)); });
    }
  }
  const tail = s.tail || [];
  if (b && tail.length) {  // the line under the huge word, on a gold label every second time
    const u = el("wl-tail" + (B.lockup === "earthy" ? " earthy" : Math.round(s.start * 10) % 2 ? " label" : ""), b);
    u.style.top = s.tail_top + "px";
    tail.forEach(x => tl.fromTo(el("", u, x.text, "span"), { opacity: 0, x: -40, filter: "blur(8px)" }, { opacity: 1, x: 0, filter: "blur(0px)", duration: .16 }, Math.max(s.start + .02, x.start - .05)));
    tl.to(u, { opacity: 0, duration: .12 }, s.end - .12);
  }
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
