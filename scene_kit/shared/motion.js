// Draws a new animation from its script (pipeline/motion.py has already cleaned it). Only these shapes and movements exist: the script is
// data, so nothing in it can run. Used by the Depth and Archway pages.
window.Motion = (function () {
  const NS = "http://www.w3.org/2000/svg";
  const COLOUR = { accent: "var(--acc)", soft: "color-mix(in srgb,var(--acc) 38%,#fff)", white: "#fff", dark: "#15171f", glass: "rgba(14,16,22,.6)", none: "none" };
  const make = (tag, parent, attrs) => {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    parent.appendChild(e); return e;
  };

  // The finish of a designed advertisement: lit gradients, thin rims of light and soft depth, never a flat marker outline.
  const tone = (share, other) => "color-mix(in srgb,var(--acc) " + share + "%," + other + ")";
  const TONES = {
    accent: [tone(45, "#fff"), "var(--acc)", tone(58, "#04122e")], soft: ["#fff", tone(30, "#fff"), tone(62, "#fff")],
    white: ["#fff", "#f2f6fb", "#c9d6e6"], dark: ["#2b3650", "#182033", "#0b101c"], panel: ["rgba(36,48,74,.86)", "rgba(17,24,42,.82)", "rgba(7,11,22,.86)"],
    stroke: ["#fff", tone(55, "#fff"), "var(--acc)"], rim: ["rgba(255,255,255,.85)", "rgba(255,255,255,.18)", "rgba(255,255,255,.4)"]
  };
  let paints = 0;
  // a gradient of one of the tones; `span` gives it canvas coordinates, which a flat line needs
  function lit(parent, name, span) {
    const id = "mpaint" + (paints++);
    const g = make("linearGradient", make("defs", parent, {}), Object.assign({ id: id }, span ? Object.assign({ gradientUnits: "userSpaceOnUse" }, span) : { x1: 0, y1: 0, x2: 0, y2: 1 }));
    TONES[name].forEach((c, i) => make("stop", g, { offset: i / 2 }).style.stopColor = c);
    return "url(#" + id + ")";
  }
  const depth = (node, y, blur, alpha) => { node.style.filter = "drop-shadow(0 " + y + "px " + blur + "px rgba(2,8,24," + alpha + "))"; };

  const ICON = {
    house: "M20 180H180M40 180V90L100 30L160 90V180M80 180V125H120V180", tower: "M20 180H180M60 180V30H140V180M80 55h15M105 55h15M80 85h15M105 85h15M80 115h15M105 115h15M90 180v-35h20v35",
    documents: "M35 25H165V175H35ZM100 25V175M50 55h35M50 80h35M50 105h25M115 55h35v35h-35zM115 115h35M115 140h25", plan: "M25 35H175V165H25ZM25 95H80M120 95H175M100 35V70M100 120V165M45 55h18v18h-18z",
    key: "M70 30a35 35 0 1 0 1 0M95 90L170 165M140 135l18-18M158 153l14-14", pin: "M100 180C100 180 45 115 45 78C45 45 70 22 100 22C130 22 155 45 155 78C155 115 100 180 100 180ZM100 58a20 20 0 1 0 1 0",
    rupee: "M55 35H150M55 70H150M55 35C115 35 125 105 55 105L125 175", phone: "M65 20H135Q150 20 150 35V165Q150 180 135 180H65Q50 180 50 165V35Q50 20 65 20ZM85 160H115",
    play: "M100 20a80 80 0 1 0 1 0M80 65L140 100L80 135Z", vr: "M25 70H175Q185 70 185 82V130Q185 142 175 142H135L118 118Q100 105 82 118L65 142H25Q15 142 15 130V82Q15 70 25 70ZM60 93a12 12 0 1 0 1 0M140 93a12 12 0 1 0 1 0",
    handshake: "M20 80L55 65L100 85L145 65L180 80M55 65V130L95 160Q105 168 115 160L145 130V65M100 85L75 110Q85 125 100 112L120 105L145 130", calendar: "M30 40H170V175H30ZM30 75H170M65 22V55M135 22V55M55 105h18M91 105h18M127 105h18M55 140h18M91 140h18",
    chart: "M25 175H180M25 175V30M45 140L80 105L110 125L165 55M135 55H165V85", people: "M70 40a24 24 0 1 0 1 0M30 170Q30 110 70 110Q110 110 110 170M135 55a20 20 0 1 0 1 0M122 112Q170 100 175 170",
    shield: "M100 20L170 48V100Q170 150 100 182Q30 150 30 100V48ZM65 100L92 127L138 75", star: "M100 22L123 74L180 80L137 118L150 175L100 145L50 175L63 118L20 80L77 74Z",
    clock: "M100 20a80 80 0 1 0 1 0M100 55V100L135 122", search: "M85 30a55 55 0 1 0 1 0M125 125L175 175", camera: "M25 65H60L75 45H125L140 65H175V160H25ZM100 80a32 32 0 1 0 1 0",
    bulb: "M70 135Q40 110 45 78Q55 30 100 28Q145 30 155 78Q160 110 130 135V155H70ZM75 175H125", sofa: "M40 95V65Q40 50 55 50H145Q160 50 160 65V95M20 90H45V130H155V90H180V155H20ZM40 155v18M160 155v18",
    pool: "M20 130q20-20 40 0t40 0t40 0t40 0M20 165q20-20 40 0t40 0t40 0t40 0M65 125V45q0-20 20-20M130 125V45q0-20 20-20M65 65H130M65 95H130", tree: "M100 180V110M100 20C55 25 45 75 70 100C80 115 120 115 130 100C155 75 145 25 100 20ZM70 180H130",
    car: "M25 135V105L50 65H150L175 105V135ZM55 135v25M145 135v25M55 105h22M123 105h22M40 105H160", school: "M20 80L100 35L180 80L100 125ZM50 100V150Q100 175 150 150V100M180 80V140",
    hospital: "M35 40H165V175H35ZM100 65v50M75 90h50M85 175v-35h30v35", cart: "M20 35H45L70 130H160L175 65H55M80 155a10 10 0 1 0 1 0M150 155a10 10 0 1 0 1 0",
    train: "M55 30H145Q160 30 160 50V135Q160 150 145 150H55Q40 150 40 135V50Q40 30 55 30ZM40 95H160M70 122h2M128 122h2M70 150L50 180M130 150L150 180", airplane: "M100 20Q115 25 115 55V80L180 118V138L115 118V155L138 172V185L100 175L62 185V172L85 155V118L20 138V118L85 80V55Q85 25 100 20Z"
  };

  // a line that draws itself across a chart, pale at the start and in the accent at its end, with a glowing dot
  let graphs = 0;
  function graph(parent, e) {
    const g = make("g", parent, {}), id = "mgraph" + (graphs++), top = Math.max(...e.points), low = Math.min(...e.points);
    const at = e.points.map((v, i) => [e.x + e.w * i / (e.points.length - 1), e.y + e.h - e.h * (v - low) / Math.max(1, top - low)]);
    const fade = make("linearGradient", make("defs", g, {}), { id: id, x1: e.x, y1: 0, x2: e.x + e.w, y2: 0, gradientUnits: "userSpaceOnUse" });
    [["0", "var(--graph-from,#fff)"], ["1", "var(--graph-to,var(--acc))"]].forEach(([o, c]) => make("stop", fade, { offset: o }).style.stopColor = c);
    make("path", g, { d: "M" + e.x + " " + e.y + "V" + (e.y + e.h) + "H" + (e.x + e.w), class: "axis" }).style.cssText = "fill:none;stroke:rgba(255,255,255,.45);stroke-width:5";
    let d = "M" + at[0][0] + " " + at[0][1];
    for (let i = 1; i < at.length; i++) { const mid = (at[i - 1][0] + at[i][0]) / 2; d += "C" + mid + " " + at[i - 1][1] + " " + mid + " " + at[i][1] + " " + at[i][0] + " " + at[i][1]; }
    const line = make("path", g, { d: d, class: "trace" });
    line.style.cssText = "fill:none;stroke:url(#" + id + ");stroke-width:" + Math.max(10, e.width) + ";stroke-linecap:round;stroke-linejoin:round";
    make("circle", g, { cx: at[at.length - 1][0], cy: at[at.length - 1][1], r: 20, class: "tip" }).style.fill = "var(--graph-to,var(--acc))";
    return g;
  }
  // a line icon centred on a point, in a disc of its own when it is a bubble
  function mark(parent, e) {
    const g = make("g", parent, {}), side = e.shape === "bubble" ? e.radius * 1.15 : e.size;
    if (e.shape === "bubble") {
      const pale = e.fill === "white" || e.fill === "soft";
      make("circle", g, { cx: e.cx, cy: e.cy, r: e.radius + 16 }).style.cssText = "fill:none;stroke:" + tone(30, "transparent") + ";stroke-width:14";
      const disc = make("circle", g, { cx: e.cx, cy: e.cy, r: e.radius });
      disc.style.fill = lit(g, pale ? "white" : "accent");
      disc.style.stroke = lit(g, "rim"); disc.style.strokeWidth = 5; depth(disc, 16, 18, .55);
      make("ellipse", g, { cx: e.cx, cy: e.cy - e.radius * .48, rx: e.radius * .66, ry: e.radius * .36 }).style.fill = "rgba(255,255,255,.16)";
    }
    const inner = make("g", g, { transform: "translate(" + (e.cx - side / 2) + " " + (e.cy - side / 2) + ") scale(" + side / 200 + ")" });
    const line = make("path", inner, { d: ICON[e.name], class: "trace" });
    const ink = e.shape === "bubble" ? (e.fill === "white" || e.fill === "soft" ? tone(55, "#04122e") : "#fff") : (e.stroke === "none" ? "#fff" : COLOUR[e.stroke]);
    line.style.cssText = "fill:none;stroke:" + ink + ";stroke-width:" + 14 * 200 / Math.max(120, side) * .9 + ";stroke-linecap:round;stroke-linejoin:round";
    return g;
  }
  // a picture as a tilted card with a white edge
  function card(parent, e) {
    const g = make("g", make("g", parent, { transform: "rotate(" + e.tilt + " " + (e.x + e.w / 2) + " " + (e.y + e.h / 2) + ")" }), {});
    const back = make("rect", g, { x: e.x - 7, y: e.y - 7, width: e.w + 14, height: e.h + 14, rx: 30 }); back.style.fill = "rgba(255,255,255,.48)"; depth(back, 18, 20, .5);
    const clip = "mcard" + (graphs++);
    make("rect", make("clipPath", g, { id: clip }), { x: e.x, y: e.y, width: e.w, height: e.h, rx: 24 });
    make("image", g, { href: e.src, x: e.x, y: e.y, width: e.w, height: e.h, preserveAspectRatio: "xMidYMid slice", "clip-path": "url(#" + clip + ")" });
    return g;
  }

  function shape(parent, e) {
    let node;
    if (e.shape === "rect") node = make("rect", parent, { x: e.x, y: e.y, width: Math.max(1, e.w), height: Math.max(1, e.h), rx: e.r });
    else if (e.shape === "circle") node = make("circle", parent, { cx: e.cx, cy: e.cy, r: Math.max(1, e.radius) });
    else if (e.shape === "line") node = make("line", parent, { x1: e.x1, y1: e.y1, x2: e.x2, y2: e.y2 });
    else if (e.shape === "path") node = make("path", parent, { d: e.d });
    else if (e.shape === "graph") return graph(parent, e);
    else if (e.shape === "icon" || e.shape === "bubble") return mark(parent, e);
    else if (e.shape === "card") return card(parent, e);
    else {
      node = make("text", parent, { x: e.x, y: e.y, "text-anchor": "middle", "dominant-baseline": "middle" });
      const big = e.font === "big" || e.shape === "counter";
      node.textContent = e.shape === "counter" ? e.prefix + e.value.toLocaleString("en-IN") + e.suffix : e.text;
      node.style.fontFamily = big ? "var(--mbig)" : "var(--mclean)";
      node.style.fontWeight = big ? 900 : 800;
      if (big) node.style.fontStretch = "var(--mstretch,100%)";
      node.style.fontSize = e.size + "px";
    }
    node.style.fill = COLOUR[e.fill];
    node.style.stroke = COLOUR[e.stroke];
    node.style.strokeWidth = e.stroke === "none" ? 0 : e.width;
    node.style.strokeLinecap = node.style.strokeLinejoin = "round";
    finish(parent, node, e);
    return node;
  }

  function finish(parent, node, e) {
    if (e.shape === "text" || e.shape === "counter") {
      if (e.fill === "white" || e.fill === "none") node.style.fill = lit(parent, "soft");
      else if (e.fill === "accent") node.style.fill = lit(parent, "accent");
      node.style.stroke = "none"; node.style.strokeWidth = 0; depth(node, 6, 6, .65);
      return;
    }
    const board = e.shape === "rect" && e.fill === "glass" && e.w > 500 && e.h > 220;
    if (board) {  // the pane the drawing stands on
      node.style.fill = lit(parent, "panel"); node.style.stroke = lit(parent, "rim"); node.style.strokeWidth = 3; node.setAttribute("rx", Math.max(44, e.r || 0));
      depth(node, 26, 30, .55);
      return;
    }
    if (TONES[e.fill]) {  // a solid form: lit from above, a fine rim instead of a thick outline
      node.style.fill = lit(parent, e.fill); node.style.stroke = lit(parent, "rim"); node.style.strokeWidth = 3; depth(node, 14, 16, .5);
    } else if (e.stroke !== "none") {  // a line: a bright-to-accent sweep with a glow of its own
      const across = { x1: 0, y1: 0, x2: 1000, y2: 0 };
      // the lit part of a picture stays one solid accent so that it stands out from the white lines beside it
      if (e.stroke === "white") node.style.stroke = lit(parent, "soft", across);
      node.style.filter = "drop-shadow(0 0 12px " + tone(70, "transparent") + ") drop-shadow(0 8px 10px rgba(2,8,24,.55))";
    }
  }

  function enter(tl, node, e, at) {
    const from = { opacity: 0 }, to = { opacity: 1, duration: e.dur, ease: "power3.out" };
    const grow = (more) => Object.assign(from, more.from) && Object.assign(to, more.to);
    if (e.shape === "counter") {  // counts up to the number that was said
      // set in steps rather than by a callback, so that a frame taken at any second shows the right figure
      const show = (k) => e.prefix + (Number.isInteger(e.value) ? Math.round(k) : +k.toFixed(1)).toLocaleString("en-IN") + e.suffix;
      node.textContent = show(0);
      for (let i = 1; i <= 24; i++) tl.set(node, { textContent: show(e.value * (1 - Math.pow(1 - i / 24, 3))) }, at + Math.max(.5, e.dur) * i / 24);
    }
    if (e.shape === "graph" || e.shape === "icon" || e.shape === "bubble") {  // the lines draw themselves, the rest follows
      node.querySelectorAll(".trace").forEach((line) => {
        const n = line.getTotalLength() + 2;
        line.style.strokeDasharray = n + " " + n;
        tl.fromTo(line, { strokeDashoffset: n }, { strokeDashoffset: 0, duration: Math.max(.6, e.dur), ease: "power2.inOut" }, at + .1);
      });
      node.querySelectorAll(".tip").forEach((dot) => tl.fromTo(dot, { scale: 0, transformOrigin: "50% 50%" }, { scale: 1, duration: .3, ease: "back.out(3)" }, at + .1 + Math.max(.6, e.dur)));
      if (e.anim === "draw") { tl.fromTo(node, { opacity: 0 }, { opacity: 1, duration: .2 }, at); return; }
    }
    if (e.anim === "zoom") grow({ from: { scale: 2.2, transformOrigin: "50% 50%" }, to: { scale: 1, ease: "expo.out" } });
    if (e.anim === "draw" && node.getTotalLength) {
      const n = node.getTotalLength() + 2;
      node.style.strokeDasharray = n + " " + n;
      tl.fromTo(node, { strokeDashoffset: n, fillOpacity: 0, opacity: 0 }, { strokeDashoffset: 0, opacity: 1, duration: e.dur, ease: "power2.inOut" }, at);
      tl.to(node, { fillOpacity: 1, duration: .25 }, at + e.dur * .8);
      return;
    }
    if (e.anim === "type" && e.shape === "text") {
      node.textContent = "";
      const letters = Array.from(e.text).map((c) => { const s = make("tspan", node, {}); s.textContent = c; return s; });
      tl.fromTo(letters, { opacity: 0 }, { opacity: 1, duration: .1, stagger: Math.min(.07, e.dur / letters.length) }, at);
      return;
    }
    if (e.anim === "pop") grow({ from: { scale: 0, transformOrigin: "50% 50%" }, to: { scale: 1, ease: "back.out(1.8)" } });
    if (e.anim === "grow-up") grow({ from: { scaleY: 0, transformOrigin: "50% 100%" }, to: { scaleY: 1 } });
    if (e.anim === "grow-right") grow({ from: { scaleX: 0, transformOrigin: "0% 50%" }, to: { scaleX: 1 } });
    if (e.anim === "spin") grow({ from: { rotation: -180, scale: .3, transformOrigin: "50% 50%" }, to: { rotation: 0, scale: 1 } });
    if (e.anim === "drop") grow({ from: { y: -140 }, to: { y: 0, ease: "bounce.out" } });
    if (e.anim === "rise") grow({ from: { y: 90 }, to: { y: 0 } });
    if (e.anim === "from-left") grow({ from: { x: -220 }, to: { x: 0 } });
    if (e.anim === "from-right") grow({ from: { x: 220 }, to: { x: 0 } });
    tl.fromTo(node, from, to, at);
  }

  function idle(tl, group, kind, start, end) {
    const beat = kind === "spin" ? 3 : .8, times = Math.max(1, Math.floor((end - start) / beat)) - 1;
    const move = { float: { y: -12 }, pulse: { scale: 1.08, transformOrigin: "50% 50%" }, sway: { rotation: 5, transformOrigin: "50% 100%" }, spin: { rotation: 360, transformOrigin: "50% 50%" } }[kind];
    tl.to(group, Object.assign({ duration: beat, repeat: times, yoyo: kind !== "spin", ease: kind === "spin" ? "none" : "sine.inOut" }, move), start);
  }

  function draw(parent, tl, it) {
    const svg = make("svg", parent, { viewBox: "0 0 " + it.w + " " + it.h, width: it.w, height: it.h });
    svg.style.cssText = "position:absolute;left:" + it.x + "px;top:" + it.y + "px;overflow:visible;filter:drop-shadow(0 4px 10px rgba(0,0,0,.35))";
    it.spec.elements.forEach((e) => {
      const travel = make("g", svg, {}), alive = make("g", travel, {}), node = shape(alive, e), at = it.at + e.at;
      enter(tl, node, e, at);
      if (e.idle) idle(tl, alive, e.idle, at + e.dur, it.to);
      if (e.move) tl.to(travel, { x: e.move.dx, y: e.move.dy, duration: e.move.dur, ease: "power2.inOut" }, it.at + e.move.at);
    });
    return svg;
  }
  return { draw, ICON };
})();
