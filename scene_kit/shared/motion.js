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

  function shape(parent, e) {
    let node;
    if (e.shape === "rect") node = make("rect", parent, { x: e.x, y: e.y, width: Math.max(1, e.w), height: Math.max(1, e.h), rx: e.r });
    else if (e.shape === "circle") node = make("circle", parent, { cx: e.cx, cy: e.cy, r: Math.max(1, e.radius) });
    else if (e.shape === "line") node = make("line", parent, { x1: e.x1, y1: e.y1, x2: e.x2, y2: e.y2 });
    else if (e.shape === "path") node = make("path", parent, { d: e.d });
    else {
      node = make("text", parent, { x: e.x, y: e.y, "text-anchor": "middle", "dominant-baseline": "middle" });
      node.textContent = e.text;
      node.style.fontFamily = e.font === "big" ? "var(--mbig)" : "var(--mclean)";
      node.style.fontWeight = e.font === "big" ? 900 : 800;
      if (e.font === "big") node.style.fontStretch = "var(--mstretch,100%)";
      node.style.fontSize = e.size + "px";
    }
    node.style.fill = COLOUR[e.fill];
    node.style.stroke = COLOUR[e.stroke];
    node.style.strokeWidth = e.stroke === "none" ? 0 : e.width;
    node.style.strokeLinecap = node.style.strokeLinejoin = "round";
    return node;
  }

  function enter(tl, node, e, at) {
    const from = { opacity: 0 }, to = { opacity: 1, duration: e.dur, ease: "power3.out" };
    const grow = (more) => Object.assign(from, more.from) && Object.assign(to, more.to);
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
    svg.style.cssText = "position:absolute;left:" + it.x + "px;top:" + it.y + "px;overflow:visible;filter:drop-shadow(0 0 5px rgba(0,0,0,.55)) drop-shadow(0 10px 22px rgba(0,0,0,.45))";
    it.spec.elements.forEach((e) => {
      const travel = make("g", svg, {}), alive = make("g", travel, {}), node = shape(alive, e), at = it.at + e.at;
      enter(tl, node, e, at);
      if (e.idle) idle(tl, alive, e.idle, at + e.dur, it.to);
      if (e.move) tl.to(travel, { x: e.move.dx, y: e.move.dy, duration: e.move.dur, ease: "power2.inOut" }, it.at + e.move.at);
    });
    return svg;
  }
  return { draw };
})();
