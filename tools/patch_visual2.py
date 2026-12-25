p='/home/hatch/workspace/games-visual-upgrade/living-city-3d/index.html'
s=open(p,encoding='utf-8').read()
def rep(old,new,cnt=1):
    global s
    assert old in s, old[:90]
    s=s.replace(old,new,cnt)

# --- facade: frames, sills, AC units, balcony rails, cornice, ground floor ---
rep("""      if (lit) {
        if (!litHere) continue; // stay black
        g.fillStyle = warmColor ? '#ffd57a' : '#ffe9b0';
        g.fillRect(x, y, ww - 7, wh - 7);
      } else {
        g.fillStyle = '#22303e';
        g.fillRect(x, y, ww - 7, wh - 7);
        g.fillStyle = 'rgba(255,255,255,0.25)';
        g.fillRect(x, y, ww - 7, 2);
      }""",
"""      if (lit) {
        if (!litHere) continue; // stay black
        g.fillStyle = warmColor ? '#ffd57a' : '#ffe9b0';
        g.fillRect(x, y, ww - 7, wh - 7);
        g.fillStyle = 'rgba(120,70,20,0.55)';
        g.fillRect(x + (ww - 7) / 2 - 1, y, 2, wh - 7); // mullion shadow
      } else {
        g.fillStyle = 'rgba(255,255,255,0.55)';           // frame
        g.fillRect(x - 2, y - 2, ww - 3, wh - 3);
        g.fillStyle = '#22303e';                          // glass
        g.fillRect(x, y, ww - 7, wh - 7);
        g.fillStyle = 'rgba(160,205,235,0.35)';           // sky reflection
        g.beginPath();
        g.moveTo(x, y + wh - 7); g.lineTo(x + (ww - 7) * 0.55, y);
        g.lineTo(x + ww - 7, y); g.lineTo(x + (ww - 7) * 0.45, y + wh - 7);
        g.closePath(); g.fill();
        g.fillStyle = 'rgba(255,255,255,0.35)';           // mullion + sill
        g.fillRect(x + (ww - 7) / 2 - 1, y, 2, wh - 7);
        g.fillRect(x - 3, y + wh - 6, ww - 1, 3);
        if ((r * 4 + col + floors) % 3 === 0) {           // AC unit under window
          g.fillStyle = '#c8ccd2'; g.fillRect(x + 2, y + wh - 3, 11, 7);
          g.fillStyle = 'rgba(0,0,0,0.30)'; g.fillRect(x + 3, y + wh - 1, 9, 1.6);
          g.fillRect(x + 3, y + wh + 1.6, 9, 1.6);
        }
        if (r % 2 === 1) {                                // balcony rail hint
          g.fillStyle = 'rgba(40,44,52,0.55)';
          g.fillRect(x - 3, y + wh - 12, ww - 1, 2);
          for (let bx = x - 2; bx < x + ww - 5; bx += 4) g.fillRect(bx, y + wh - 12, 1.4, 7);
        }
      }""")
rep("""  const tex = new THREE.CanvasTexture(c);
  return tex;
}
const WALLS""",
"""  if (!lit) {
    // cornice + plaster speckle + ground-floor band with door/shopfront
    g.fillStyle = 'rgba(255,255,255,0.35)'; g.fillRect(0, 0, 128, 5);
    g.fillStyle = 'rgba(0,0,0,0.22)'; g.fillRect(0, 5, 128, 3);
    let sp = 13;
    for (let i = 0; i < 240; i++) {
      sp = (sp * 16807) % 2147483647;
      g.fillStyle = sp % 2 ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.05)';
      g.fillRect(sp % 126, (sp >> 7) % 250, 2, 2);
    }
    g.fillStyle = 'rgba(0,0,0,0.28)'; g.fillRect(0, 226, 128, 30);
    g.fillStyle = '#2c3e4c'; g.fillRect(8, 232, 44, 24); g.fillRect(76, 232, 44, 24);
    g.fillStyle = 'rgba(160,205,235,0.30)'; g.fillRect(8, 232, 44, 6); g.fillRect(76, 232, 44, 6);
    g.fillStyle = '#4a3626'; g.fillRect(57, 230, 14, 26);
    g.fillStyle = '#d8b25a'; g.beginPath(); g.arc(68, 244, 2, 0, Math.PI * 2); g.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.anisotropy = 4;
  return tex;
}
const WALLS""")

# --- ground texture: asphalt speckle, sidewalk joints, grass detail, manholes ---
rep("""  g.setLineDash([]);
  const tex = new THREE.CanvasTexture(c);
  tex.anisotropy = 4;
  return tex;""",
"""  g.setLineDash([]);
  // visual upgrade pass: surface detail over the base painting
  let gseed = 29;
  const grnd = () => (gseed = (gseed * 16807) % 2147483647) / 2147483647;
  const nearRoad = (wx, wz) => {
    for (let k = 0; k <= CFG.blocks; k++) {
      const line = -HALF + k * CFG.pitch;
      if (Math.abs(wx - line) < CFG.roadW / 2 + 2.6) return true;
      if (Math.abs(wz - line) < CFG.roadW / 2 + 2.6) return true;
    }
    return Math.abs(wx - (-HALF + RIVER_K * CFG.pitch)) < 9;
  };
  // asphalt speckle + patches on road strips
  for (let i = 0; i < 5200; i++) {
    const wx = (grnd() * 2 - 1) * (HALF + 16), wz = (grnd() * 2 - 1) * (HALF + 16);
    if (!nearRoad(wx, wz)) continue;
    g.fillStyle = grnd() < 0.5 ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.16)';
    g.fillRect(W(wx), W(wz), 2.2, 2.2);
  }
  // sidewalk tile joints along road edges
  g.strokeStyle = 'rgba(60,64,70,0.35)'; g.lineWidth = 1;
  for (let k = 0; k <= CFG.blocks; k++) {
    const line = -HALF + k * CFG.pitch;
    for (const side of [-1, 1]) {
      const off = (CFG.roadW / 2 + 1.1) * side;
      if (k !== RIVER_K) { g.beginPath(); g.moveTo(W(line + off), 0); g.lineTo(W(line + off), S); g.stroke(); }
      g.beginPath(); g.moveTo(0, W(line + off)); g.lineTo(S, W(line + off)); g.stroke();
    }
  }
  // grass patches + flower dots away from roads
  for (let i = 0; i < 1500; i++) {
    const wx = (grnd() * 2 - 1) * (HALF + 14), wz = (grnd() * 2 - 1) * (HALF + 14);
    if (nearRoad(wx, wz)) continue;
    const r = grnd();
    g.fillStyle = r < 0.72 ? 'rgba(46,96,38,0.30)' : (r < 0.86 ? 'rgba(240,220,90,0.75)' : 'rgba(235,150,180,0.75)');
    g.beginPath(); g.arc(W(wx), W(wz), r < 0.72 ? 5 : 1.8, 0, Math.PI * 2); g.fill();
  }
  // manholes near intersections
  g.fillStyle = 'rgba(20,22,26,0.55)';
  for (let k = 0; k <= CFG.blocks; k++) for (let m = 0; m <= CFG.blocks; m++) {
    if (k === RIVER_K) continue;
    g.beginPath();
    g.arc(W(-HALF + k * CFG.pitch + 2.2), W(-HALF + m * CFG.pitch - 2.2), 0.55 * w2c, 0, Math.PI * 2);
    g.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.anisotropy = 8;
  return tex;""")

open(p,'w',encoding='utf-8').write(s)
print('ok',len(s))
