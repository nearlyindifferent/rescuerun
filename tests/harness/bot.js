// A bot that plays Rescue Runner like a person: it only reads on-screen state and presses keys.
// Map: street, and on each side a tower with three steps (balcony -> deck -> roof). Every hop is a straight
// jump up or a walk off an edge, so it works the same dry, wading or swimming.
function makeBot(g, LAYOUT) {
  const P = {}; P.S0 = [-225, 225, LAYOUT.GROUND_Y];
  const nameMap = { 'Left balcony': 'LB', 'Right balcony': 'RB', 'Left deck': 'LD', 'Right deck': 'RD', 'Left roof': 'LR', 'Right roof': 'RR' };
  for (const [n, l, r, t] of LAYOUT.PLATFORMS) P[nameMap[n]] = [l, r, t];
  const R = LAYOUT.FEET_REACH;
  const HOPS = {
    'S0>LB': { stand: -190 }, 'S0>RB': { stand: 195 },
    'LB>LD': { stand: -175 }, 'RB>RD': { stand: 175 },
    'LD>LR': { stand: -165 }, 'RD>RR': { stand: 165 },
    'LR>LD': { off: 'right' }, 'RR>RD': { off: 'left' },
    'LD>LB': { off: 'left' }, 'RD>RB': { off: 'right' },
    'LB>S0': { off: 'right' }, 'RB>S0': { off: 'left' },
  };
  const adj = {}; for (const k of Object.keys(HOPS)) { const [a, b] = k.split('>'); (adj[a] = adj[a] || []).push(b); }
  function path(from, to) {
    const prev = { [from]: null }; const q = [from];
    while (q.length) { const c = q.shift(); if (c === to) break; for (const n of adj[c] || []) if (!(n in prev)) { prev[n] = c; q.push(n); } }
    if (!(to in prev)) return null; const out = []; for (let c = to; prev[c] !== null; c = prev[c]) out.unshift(c); return out;
  }
  const surfaceAt = (x, y) => { let best = null; for (const [n, [l, r, t]] of Object.entries(P)) if (Math.abs(y - t) < 0.5 && x >= l - R && x <= r + R) { if (best === null || t > P[best][2]) best = n; } return best; };
  const run = async () => g.sprite('Rescue Runner');
  const rvar = name => g.eval(n => { const t = vm.runtime.targets.find(t => t.getName() === 'Rescue Runner'); for (const id in t.variables) if (t.variables[id].name === n) return Number(t.variables[id].value); }, name);
  const grounded = async () => (await rvar('On Ground')) === 1;
  const playing = async () => (await g.v('Game State')) === 'playing';

  async function walkX(x, tol = 4) {
    for (let i = 0; i < 160; i++) {
      if (!(await playing())) return;
      const r = await run(); const d = x - r.x; if (Math.abs(d) <= tol) return;
      const k = d > 0 ? 'ArrowRight' : 'ArrowLeft'; await g.key(k, true); await g.step(1); await g.key(k, false);
    }
  }
  async function jumpStraight() {
    if (!(await playing())) return;
    await g.key(' ', true); await g.step(1); await g.key(' ', false);
    for (let i = 0; i < 90; i++) { await g.step(1); if (await grounded() || !(await playing())) break; }
  }
  async function doHop(key) {
    const h = HOPS[key];
    if (h.stand !== undefined) { await walkX(h.stand, 3); await jumpStraight(); return; }
    const [A] = key.split('>'); const [l, r2] = P[A]; const dirKey = h.off === 'right' ? 'ArrowRight' : 'ArrowLeft';
    await g.key(dirKey, true);
    for (let i = 0; i < 120; i++) { await g.step(1); const r = await run(); if (r.y < P[A][2] - 1 || !(await playing())) break; }
    await g.key(dirKey, false);
    for (let i = 0; i < 90; i++) { await g.step(1); if (await grounded()) break; }
  }
  async function walkInto(sup, before) {
    for (let i = 0; i < 120; i++) {
      const rr = await run(); const d = sup.x - rr.x;
      if (Math.abs(d) > 6) { const k = d > 0 ? 'ArrowRight' : 'ArrowLeft'; await g.key(k, true); await g.step(1); await g.key(k, false); } else await g.step(1);
      if (Number(await g.v('Score')) !== before || (await g.v('Game State')) !== 'playing') return;
    }
  }
  async function swimTowards(sup, r) {            // the water has lifted the runner: climb onto a step above, or paddle to the crate
    const before = Number(await g.v('Score'));
    if (sup.y - LAYOUT.HOVER < r.y + 40) return walkInto(sup, before);
    let best = null, bd = 1e9;
    for (const [n, [l, rr, t]] of Object.entries(P)) {
      if (n === 'S0' || t <= r.y + 2 || t - r.y > 85) continue;
      const tx = Math.min(Math.max(sup.x, l + 12), rr - 12); const d = Math.abs(tx - sup.x) + (t - r.y) * 0.2;
      if (d < bd) { bd = d; best = [n, tx]; }
    }
    if (!best) return walkInto(sup, before);
    await walkX(best[1], 3); await jumpStraight();
  }
  async function play() {
    while (true) {
      const st = await g.v('Game State'); if (st !== 'playing') return st;
      const sup = await g.sprite('Emergency Supply');
      if (!sup.visible || sup.ghost > 5 || !sup.costume.startsWith('supply')) { await g.step(1); continue; }
      if (!(await grounded())) { await g.step(1); continue; }
      const r = await run(); const cur = surfaceAt(r.x, r.y);
      let tSurf = null, bd = 1e9;
      for (const [n, [l, rr, t]] of Object.entries(P)) { const d = Math.abs(sup.y - 4 - (t + LAYOUT.HOVER)); if (sup.x >= l - 10 && sup.x <= rr + 10 && d < bd) { bd = d; tSurf = n; } }
      if (cur === null) { if ((await rvar('Swimming')) === 1) await swimTowards(sup, r); else await g.step(1); continue; }
      if (cur === tSurf) { await walkInto(sup, Number(await g.v('Score'))); continue; }
      const p = path(cur, tSurf); if (!p) { await g.step(1); continue; }
      await doHop(cur + '>' + p[0]);
    }
  }
  return { play, path, surfaceAt };
}
module.exports = { makeBot };
