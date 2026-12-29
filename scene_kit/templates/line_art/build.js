// A see-through object made of fine horizontal lines, like a hologram: it builds from the ground up behind the speaker.
T.line_art = (box, s) => {
  const b = behind(s) || box;
  const said = s.groups.flatMap(g => g.lines.flatMap(l => l.words.map(w => w.text.toLowerCase()))).join(" ");
  const shapes = {
    rupee: "M190 60H450V105H385Q405 130 408 160H450V205H406Q392 290 290 300L420 470H340L200 290V255H265Q330 252 342 205H190V160H340Q325 108 260 105H190Z",
    key: "M205 130A110 110 0 1 0 206 130ZM205 200A40 40 0 1 1 204 200ZM300 215H600V265H565V340H515V265H480V320H430V265H300Z",
    pin: "M320 40C215 40 145 118 145 215C145 325 320 470 320 470C320 470 495 325 495 215C495 118 425 40 320 40ZM320 150A65 65 0 1 1 319 150Z",
    plot: "M60 330L250 190L580 250L420 440ZM250 190V110L268 100L330 122L268 148V194ZM155 260L500 345M330 205L215 385",
    tower: "M170 470V120L300 50V470ZM300 470V150H470V470ZM200 160H270V195H200ZM200 235H270V270H200ZM200 310H270V345H200ZM330 190H440V225H330ZM330 265H440V300H330ZM330 340H440V375H330ZM110 470H530V490H110Z",
    house: "M70 250L220 110L370 250H340V470H100V250ZM340 300L470 210L600 300H570V470H340ZM140 300H200V360H140ZM240 300H300V360H240ZM190 390H250V470H190ZM410 340H500V400H410Z"
  };
  const kind = [["rupee", /price|money|lakh|crore|emi|invest|paisa|paise|rupee|rent/], ["key", /possession|handover|\bkey|book/], ["pin", /location|near|\bkm\b|area|road|square/],
    ["plot", /plot|land|sq|zameen|map|layout|plan/], ["tower", /tower|building|apartment|project|estate|society|construction/]].find(([, re]) => re.test(said));
  const d = shapes[kind ? kind[0] : "house"], id = "la" + Math.round(s.start * 100);
  const w = el("lineart", b, "");
  w.innerHTML = '<svg viewBox="0 0 640 520" width="860" height="699">'
    + `<defs><pattern id="${id}" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="4.6" fill="var(--brand, ${B.accent})"/></pattern></defs>`
    + `<path d="${d}" fill="url(#${id})" fill-rule="evenodd" opacity=".86"/>`
    + `<path class="edge" d="${d}" fill="none" stroke="var(--brand, ${B.accent})" stroke-width="4" stroke-linejoin="round"/></svg><i></i>`;
  tl.fromTo(w, { clipPath: "inset(100% 0% 0% 0%)", opacity: 0 }, { clipPath: "inset(0% 0% 0% 0%)", opacity: 1, duration: .6, ease: "power2.out" }, s.start);
  tl.fromTo(w, { rotationY: -22, scale: .92 }, { rotationY: 14, scale: 1.04, duration: Math.max(.8, s.end - s.start), ease: "sine.inOut" }, s.start);
  tl.fromTo(w.lastChild, { top: "92%", opacity: 1 }, { top: "4%", opacity: 0, duration: .8, ease: "none" }, s.start);  // the line that draws it
  tl.to(w, { opacity: 0, duration: .15 }, s.end - .15);
  s.groups.forEach(g => type(box, g, s.band, { anim: s.anim }));
};
