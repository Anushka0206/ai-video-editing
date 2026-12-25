  // Preview only (tools/preview_scenes.py): a stand-in speaker between the back and the front layer, the camera moves, and a player.
  // None of this is in a render.
  (function () {
    const f = P.faces[0], hh = f.chin - f.top, room = document.createElement("div"), who = el("standin", MID);
    room.className = "room";
    root.insertBefore(room, BACK);
    who.innerHTML = `<svg viewBox="0 0 1080 1920" width="1080" height="1920"><defs><linearGradient id="sk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c99a7a"/><stop offset="1" stop-color="#a87758"/></linearGradient></defs>
      <path d="M${f.x - hh * 1.9} 1920 C${f.x - hh * 1.9} ${f.chin + hh * 1.1} ${f.x - hh * .9} ${f.chin + hh * .55} ${f.x - hh * .28} ${f.chin + hh * .3} L${f.x + hh * .28} ${f.chin + hh * .3} C${f.x + hh * .9} ${f.chin + hh * .55} ${f.x + hh * 1.9} ${f.chin + hh * 1.1} ${f.x + hh * 1.9} 1920Z" fill="#7b3f63"/>
      <rect x="${f.x - hh * .2}" y="${f.chin - hh * .2}" width="${hh * .4}" height="${hh * .6}" fill="#a87758"/>
      <ellipse cx="${f.x}" cy="${f.y - hh * .28}" rx="${hh * .56}" ry="${hh * .62}" fill="#2a211d"/>
      <ellipse cx="${f.x}" cy="${f.y}" rx="${hh * .4}" ry="${hh * .54}" fill="url(#sk)"/></svg>`;
    const css = document.createElement("style");
    css.textContent = `html,body{width:100vw;height:100vh;background:#16171a;overflow:hidden}
      #root{position:absolute;left:0;top:0;transform-origin:0 0}
      .room{position:absolute;inset:0;background:radial-gradient(circle at 30% 20%,#6b5a3f,transparent 50%),radial-gradient(circle at 80% 35%,#35506a,transparent 55%),linear-gradient(180deg,#3a3a36,#1f211f 60%,#55524a)}
      .standin{position:absolute;inset:0}
      #player{position:fixed;left:0;right:0;bottom:0;height:54px;display:flex;align-items:center;gap:12px;padding:0 14px;background:#0c0d0f;color:#e9e9e4;font:500 13px/1 system-ui,sans-serif;z-index:9}
      #player button{width:64px;height:32px;border:0;border-radius:8px;background:${B.accent};color:#111;font:600 13px/1 system-ui,sans-serif;cursor:pointer}
      #player input{flex:1;accent-color:${B.accent}}
      #player span{min-width:210px;font-variant-numeric:tabular-nums}`;
    document.head.appendChild(css);
    const bar = document.createElement("div");
    bar.id = "player";
    bar.innerHTML = `<button>Play</button><input type="range" min="0" max="${P.duration}" step="${1 / P.fps}" value="0"><span></span>`;
    document.body.appendChild(bar);
    const [button, slider, label] = bar.children;
    function value(keys, t) {  // the same curve as scene_video.value
      if (!keys || !keys.length) return 0;
      if (t <= keys[0][0]) return keys[0][1];
      for (let i = 0; i + 1 < keys.length; i++) {
        const [a, x] = keys[i], [b, y] = keys[i + 1];
        if (t < b) { const u = Math.max(0, (t - a) / Math.max(1e-6, b - a)); return x + (y - x) * u * u * (3 - 2 * u); }
      }
      return keys[keys.length - 1][1];
    }
    function show() {
      const t = tl.time(), c = P.camera, z = value(c.zoom, t) || 1, s = P.scenes.find(s => t >= s.start && t < s.end) || P.scenes[P.scenes.length - 1];
      const look = `grayscale(${value(c.mono, t)}) blur(${value(c.blur, t) * .6}px) brightness(${1 - value(c.dim, t)})`;
      room.style.filter = who.style.filter = look;
      room.style.transformOrigin = who.style.transformOrigin = `${f.x}px ${f.y}px`;
      room.style.transform = `scale(${z})`;
      who.style.transform = `translateX(${value(c.shift, t)}px) scale(${z})`;
      slider.value = t;
      label.textContent = `${t.toFixed(2)} / ${P.duration.toFixed(1)} s   ${s.type}${s.exit ? " -> " + s.exit : ""}`;
    }
    function size() {
      const k = Math.min(innerWidth / 1080, (innerHeight - 54) / 1920);
      root.style.transform = `translate(${(innerWidth - 1080 * k) / 2}px,0) scale(${k})`;
    }
    tl.eventCallback("onUpdate", show);
    button.onclick = () => { if (tl.paused() || tl.time() >= P.duration) { if (tl.time() >= P.duration - .05) tl.seek(0); tl.play(); button.textContent = "Pause"; } else { tl.pause(); button.textContent = "Play"; } };
    slider.oninput = () => { tl.pause(); button.textContent = "Play"; tl.seek(+slider.value); show(); };
    addEventListener("resize", size);
    addEventListener("keydown", e => { if (e.code === "Space") button.onclick(); });
    window.__seek = t => { tl.pause(); tl.seek(t); show(); };
    const at = new URLSearchParams(location.search).get("t");  // ?t=3.2 opens the page on that second, for a still picture
    if (at !== null) document.fonts.ready.then(() => window.__seek(+at));
    size(); show();
  })();
