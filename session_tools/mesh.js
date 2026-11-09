// ---- world
const W = 30, H = 24, D = 30;
const AIR=0,GRASS=1,DIRT=2,STONE=3,SAND=4,WATER=5,COBBLE=6,PLANKS=7,OAK=8,CHERRY=9,OAKLEAF=10,CHERRYLEAF=11,BRICKS=12,GLASS=13,DIAMOND=14,POPPY=15,DANDELION=16,TUFT=17;
const world = new Uint8Array(W * H * D);
const idx = (x, y, z) => x + z * W + y * W * D;
const inb = (x, y, z) => x >= 0 && y >= 0 && z >= 0 && x < W && y < H && z < D;
const get = (x, y, z) => inb(x, y, z) ? world[idx(x, y, z)] : AIR;
const set = (x, y, z, v) => { if (inb(x, y, z)) world[idx(x, y, z)] = v; };
let seed = 20261104;
const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };

const WATERY = 6, HOUSEY = 8;
const heights = [];
for (let x = 0; x < W; x++) { heights[x] = [];
  for (let z = 0; z < D; z++) {
    let h = 8 + Math.sin(x * .3 + 1) * 1.1 + Math.cos(z * .26) * .9 + Math.sin((x + z) * .17) * .5;
    // flat pad for the cottage
    const dh = Math.max(0, Math.abs(x - 16.5) - 5, Math.abs(z - 9) - 5);
    h = dh < 3 ? HOUSEY + (h - HOUSEY) * dh / 3 : h;
    // pond
    const dp = Math.hypot((x - 9.5) / 6.2, (z - 21) / 4.8);
    if (dp < 1.7) h = dp < 1 ? WATERY - 1 - Math.round((1 - dp) * 1.6) : dp < 1.22 ? WATERY : WATERY + (h - WATERY) * (dp - 1.22) / .48;
    heights[x][z] = Math.round(h);
  }
}
for (let x = 0; x < W; x++) for (let z = 0; z < D; z++) {
  const h = heights[x][z];
  const dp = Math.hypot((x - 9.5) / 6.2, (z - 21) / 4.8);
  for (let y = 0; y <= h; y++) set(x, y, z, y < h - 3 ? STONE : y < h ? DIRT : GRASS);
  if (dp < 1.3) { set(x, h, z, SAND); set(x, h - 1, z, SAND); }
  for (let y = h + 1; y <= WATERY - 1 + 0; y++) if (dp < 1.05) set(x, y, z, WATER);
  if (dp < 1.05) set(x, WATERY, z, heights[x][z] < WATERY ? WATER : SAND);
}
// rock outcrop with exposed ore
for (let x = 21; x < W; x++) for (let z = 13; z < 21; z++) {
  const r = Math.hypot((x - 25.5) / 4, (z - 17) / 3.6);
  if (r > 1) continue;
  const top = heights[x][z] + Math.round((1 - r) * 5.5);
  for (let y = heights[x][z]; y <= top; y++) set(x, y, z, STONE);
  if (rnd() < .22) set(x, top, z, COBBLE);
}
for (const [x, y, z] of [[26,11,15],[24,10,14],[27,10,20],[23,10,18],[29,5,17],[29,3,9],[29,2,24],[20,2,29],[6,1,29],[29,5,4]]) if (get(x, y, z) === STONE || y < 6) set(x, y, z, DIAMOND);
for (let x = 22; x < W; x++) for (let z = 12; z < 22; z++) for (let y = 8; y < 15; y++) {
  if (get(x, y, z) === STONE && get(x, y + 1, z) === AIR && (x + z * 3 + y * 5) % 11 === 0) set(x, y, z, DIAMOND);
  if (get(x, y, z) === STONE && (get(x + 1, y, z) === AIR || get(x, y, z + 1) === AIR) && (x * 7 + z * 5 + y * 3) % 6 === 0) set(x, y, z, DIAMOND);
}
// cottage
const hx0 = 12, hx1 = 21, hz0 = 6, hz1 = 12, base = HOUSEY;
for (let x = hx0; x <= hx1; x++) for (let z = hz0; z <= hz1; z++) {
  const edge = x === hx0 || x === hx1 || z === hz0 || z === hz1;
  const corner = (x === hx0 || x === hx1) && (z === hz0 || z === hz1);
  set(x, base, z, COBBLE);
  for (let y = base + 1; y <= base + 3; y++) set(x, y, z, edge ? (corner ? OAK : PLANKS) : AIR);
}
for (const x of [14, 15, 18, 19]) { set(x, base + 2, hz1, GLASS); set(x, base + 2, hz0, GLASS); }
for (const z of [8, 9, 10]) { set(hx1, base + 2, z, GLASS); set(hx0, base + 2, z, GLASS); }
set(16, base + 1, hz1, AIR); set(16, base + 2, hz1, AIR); set(17, base + 1, hz1, AIR); set(17, base + 2, hz1, AIR);
for (let i = 0; i <= 4; i++) {
  const y = base + 4 + i;
  for (let x = hx0 - 1; x <= hx1 + 1; x++) {
    for (const z of [hz0 - 1 + i, hz1 + 1 - i]) set(x, y, z, BRICKS);
  }
  if (i < 4) for (let z = hz0 + i; z <= hz1 - i; z++) { set(hx0, y, z, PLANKS); set(hx1, y, z, PLANKS); }
}
// trees
function canopy(cx, cy, cz, r, leaf) {
  for (let x = cx - r - 1; x <= cx + r + 1; x++) for (let y = cy - r; y <= cy + r; y++) for (let z = cz - r - 1; z <= cz + r + 1; z++) {
    const d = Math.hypot(x - cx, (y - cy) * 1.45, z - cz);
    if (d <= r + (rnd() - .5) * .9 && get(x, y, z) === AIR) set(x, y, z, leaf);
  }
}
function tree(x, z, trunk, log, leaf, r) {
  const g = heights[x][z];
  for (let y = g + 1; y <= g + trunk; y++) set(x, y, z, log);
  canopy(x, g + trunk + 1, z, r, leaf);
  canopy(x + 2, g + trunk, z - 1, r - 1, leaf);
  canopy(x - 2, g + trunk, z + 1, r - 1, leaf);
}
tree(5, 9, 6, CHERRY, CHERRYLEAF, 4);
tree(2, 16, 5, CHERRY, CHERRYLEAF, 3);
tree(25, 5, 5, OAK, OAKLEAF, 3);
tree(2, 26, 4, OAK, OAKLEAF, 2);
// plants
for (let x = 0; x < W; x++) for (let z = 0; z < D; z++) {
  const h = heights[x][z];
  if (get(x, h, z) !== GRASS || get(x, h + 1, z) !== AIR) continue;
  const v = rnd();
  set(x, h + 1, z, v < .035 ? POPPY : v < .07 ? DANDELION : v < .24 ? TUFT : AIR);
}

// ---- meshing
const opaque = id => id !== AIR && id !== WATER && id !== OAKLEAF && id !== CHERRYLEAF && id !== GLASS && id !== POPPY && id !== DANDELION && id !== TUFT;
const SHADE = { py: 1, ny: .5, pz: .8, nz: .8, px: .6, nx: .6 };
const FACES = [
  { k: 'py', n: [0, 1, 0],  v: [[0,1,1],[1,1,1],[1,1,0],[0,1,0]] },
  { k: 'ny', n: [0,-1, 0],  v: [[0,0,0],[1,0,0],[1,0,1],[0,0,1]] },
  { k: 'px', n: [1, 0, 0],  v: [[1,0,1],[1,0,0],[1,1,0],[1,1,1]] },
  { k: 'nx', n: [-1,0, 0],  v: [[0,0,0],[0,0,1],[0,1,1],[0,1,0]] },
  { k: 'pz', n: [0, 0, 1],  v: [[0,0,1],[1,0,1],[1,1,1],[0,1,1]] },
  { k: 'nz', n: [0, 0,-1],  v: [[1,0,0],[0,0,0],[0,1,0],[1,1,0]] },
];
const UV = [[0,0],[1,0],[1,1],[0,1]];
const skin = {
  [GRASS]: f => f === 'py' ? 'grass_top' : f === 'ny' ? 'dirt' : 'grass_side',
  [DIRT]: () => 'dirt', [STONE]: () => 'stone', [SAND]: () => 'sand', [COBBLE]: () => 'cobblestone', [PLANKS]: () => 'oak_planks',
  [OAK]: f => f === 'py' || f === 'ny' ? 'oak_log_top' : 'oak_log',
  [CHERRY]: f => f === 'py' || f === 'ny' ? 'cherry_log_top' : 'cherry_log',
  [OAKLEAF]: () => 'oak_leaves', [CHERRYLEAF]: () => 'cherry_leaves', [BRICKS]: () => 'bricks', [GLASS]: () => 'glass',
  [DIAMOND]: () => 'diamond_ore', [WATER]: () => 'water_still',
  [POPPY]: () => 'poppy', [DANDELION]: () => 'dandelion', [TUFT]: () => 'short_grass',
};
const bins = {};
const bin = key => bins[key] || (bins[key] = { pos: [], uv: [], col: [], ind: [] });
function quad(key, vs, uvs, cols, flip) {
  const b = bin(key), i = b.pos.length / 3;
  vs.forEach(v => b.pos.push(...v));
  uvs.forEach(u => b.uv.push(...u));
  cols.forEach(c => b.col.push(c, c, c));
  if (flip) b.ind.push(i + 1, i + 2, i + 3, i + 1, i + 3, i);
  else b.ind.push(i, i + 1, i + 2, i, i + 2, i + 3);
}
const AO = [.52, .68, .84, 1];
function vertexAO(x, y, z, face, v) {
  const a = face.n.findIndex(c => c !== 0);
  const [t1, t2] = [0, 1, 2].filter(i => i !== a);
  const p = [x + face.n[0], y + face.n[1], z + face.n[2]];
  const s1 = p.slice(), s2 = p.slice();
  s1[t1] += v[t1] ? 1 : -1;
  s2[t2] += v[t2] ? 1 : -1;
  const c = s1.slice(); c[t2] += v[t2] ? 1 : -1;
  const o1 = opaque(get(...s1)), o2 = opaque(get(...s2)), oc = opaque(get(...c));
  return AO[o1 && o2 ? 0 : 3 - (o1 + o2 + oc)];
}
const WATER_TOP = .89;
for (let y = 0; y < H; y++) for (let z = 0; z < D; z++) for (let x = 0; x < W; x++) {
  const id = get(x, y, z);
  if (id === AIR) continue;
  if (id === POPPY || id === DANDELION || id === TUFT) {
    const m = .15, key = skin[id]();
    const s = 1 - m;
    quad(key, [[x+m,y,z+m],[x+s,y,z+s],[x+s,y+1,z+s],[x+m,y+1,z+m]], UV, [1,1,1,1]);
    quad(key, [[x+m,y,z+s],[x+s,y,z+m],[x+s,y+1,z+m],[x+m,y+1,z+s]], UV, [1,1,1,1]);
    continue;
  }
  for (const face of FACES) {
    const nb = get(x + face.n[0], y + face.n[1], z + face.n[2]);
    if (opaque(nb)) continue;
    if (id === GLASS && nb === GLASS) continue;
    if (id === WATER && (nb === WATER || face.k === 'ny')) continue;
    if (opaque(id) === false && id !== WATER && nb === id && (id === GLASS)) continue;
    const key = skin[id](face.k);
    const top = id === WATER && get(x, y + 1, z) !== WATER ? WATER_TOP : 1;
    const vs = face.v.map(v => [x + v[0], y + (v[1] ? top : 0), z + v[2]]);
    const ao = face.v.map(v => vertexAO(x, y, z, face, v));
    const cols = ao.map(a => a * SHADE[face.k]);
    quad(key, vs, UV, cols, ao[0] + ao[2] < ao[1] + ao[3]);
  }
}


require('fs').writeFileSync(process.argv[2], JSON.stringify(bins));
