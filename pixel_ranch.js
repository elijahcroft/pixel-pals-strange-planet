// 🐾 Creature Ranch: the student page inside Pixel Pals' 🐾 Ranch tab (/pixel/ranch).
// The kid writes one program for their pal and presses ▶ Run the day. The server runs it
// (pixel_ranch.py) and sends back every step; this page plays them back square by square with
// the running line lit, then the night, then a morning card with one tip.
// The drawing functions (drawRanch, palPicture) only need a "scene" ({w, h, cells, pets, yard,
// pal}), so the projector can draw a small ranch with them too.
(function () {
"use strict";

const $ = id => document.getElementById(id);
function store(key, value) { try { localStorage.setItem(key, value); } catch (_) {} }
function recall(key) { try { return localStorage.getItem(key); } catch (_) { return null; } }
function esc(value) {
  return String(value).replace(/[&<>"']/g, ch => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[ch]));
}
// The server's sentences put two spaces round code, like  Walk with  right()  first. That bit
// becomes <code>.
// A sentence may also start with code: "bag() opens when you finish 📋 My List."
function fmt(text) {
  return esc(text)
    .replace(/^([a-z_][\w.]*\([^()\s]*\))(?=[\s.,]|$)/, "<code>$1</code>")
    .replace(/(\s{2})(\S.*?)(?=\s{2}|$)/g, (m, sp, bit) => {
      if (!/[()\[\]]|&quot;|==/.test(bit)) return m;
      const tail = bit.match(/\s+([?.!,])$/);         // "Did you mean  feed() ?": the ? isn't code
      return tail ? `${sp}<code>${bit.slice(0, -tail[0].length)}</code> ${tail[1]}` : `${sp}<code>${bit}</code>`;
    });
}
async function post(url, data) {
  const r = await fetch(url, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(data)});
  return r.json();
}
async function get(url) { return (await fetch(url)).json(); }
const sleep = ms => new Promise(done => setTimeout(done, ms));
const clone = v => JSON.parse(JSON.stringify(v));
const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

// Pixel Pals' own 🔇 and 😌 Calm buttons keep their setting here (same site), so they count on this page too.
const muted = () => recall("pixelMute") === "1";
function calm() {
  const saved = recall("pixelCalm");
  return saved !== null ? saved === "1" : matchMedia("(prefers-reduced-motion: reduce)").matches;
}

// ---- Sounds: a few tiny blips --------------------------------------------------------------
const SFX = (() => {
  let ac = null;
  function context() {
    if (!ac) { try { ac = new (window.AudioContext || window.webkitAudioContext)(); } catch (_) { return null; } }
    if (ac.state === "suspended") ac.resume();
    return ac;
  }
  function tone(freq, dur, {type = "sine", vol = .18, at = 0, slide = 0} = {}) {
    const c = context(); if (!c) return;
    const t = c.currentTime + at, o = c.createOscillator(), g = c.createGain();
    o.type = type; o.frequency.setValueAtTime(freq, t);
    if (slide) o.frequency.linearRampToValueAtTime(Math.max(40, freq + slide), t + dur);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol * .5, t + .01);
    g.gain.exponentialRampToValueAtTime(.0005, t + dur);
    o.connect(g).connect(c.destination); o.start(t); o.stop(t + dur + .02);
  }
  const sounds = {
    step: () => tone(520, .05, {vol: .05, type: "triangle"}),
    feed: () => { tone(330, .08, {vol: .16}); tone(440, .08, {vol: .14, at: .07}); },
    wash: () => { for (let i = 0; i < 4; i++) tone(900 + i * 140, .06, {vol: .07, at: i * .05}); },
    pet: () => tone(420, .22, {type: "triangle", vol: .16, slide: 260}),
    coin: () => { tone(988, .08, {vol: .14}); tone(1319, .14, {vol: .14, at: .07}); },
    hatch: () => [523, 659, 784, 1047].forEach((f, i) => tone(f, .18, {type: "triangle", vol: .16, at: i * .08})),
    dig: () => tone(150, .14, {vol: .3, slide: -60}),
    bump: () => tone(110, .12, {type: "square", vol: .05}),
    puff: () => tone(300, .12, {vol: .06, slide: -120}),
    night: () => { tone(262, .9, {vol: .1}); tone(330, .9, {vol: .08, at: .05}); tone(392, .9, {vol: .07, at: .1}); },
    morning: () => [784, 988, 1175].forEach((f, i) => tone(f, .14, {vol: .1, at: i * .09})),
    job: () => [659, 784, 988, 1319].forEach((f, i) => tone(f, .16, {type: "triangle", vol: .16, at: i * .07})),
    error: () => { tone(220, .12, {type: "square", vol: .04}); tone(175, .18, {type: "square", vol: .04, at: .12}); },
    click: () => tone(1200, .03, {vol: .06}),
  };
  let last = 0;
  return {
    play(name) { if (muted() || !sounds[name]) return; try { sounds[name](); } catch (_) {} },
    step(name) { const now = performance.now(); if (now - last < 70) return; last = now; this.play(name); },
    wake() { if (!muted()) context(); },
  };
})();

// ---- State ---------------------------------------------------------------------------------
const me = recall("mazeId");
let S = null;               // the ranch as the server last sent it (/pixel/ranch/state)
let kinds = {};             // kind -> {emoji, name}, from the book
let scene = null;           // what the canvas shows: the ranch, changed step by step during a day
let play = null;            // the day being played back
let night = null;           // the night after it
let busy = false;           // a day is being asked for or played
let tab = "pal";            // which code box shows: "pal" or "rules"
const codes = {pal: "", rules: ""};
const errorLines = {pal: null, rules: null};
let activeLine = null, putLine = null, putUntil = 0;
let fx = [];                // floating words and emoji over the ranch
let pops = {};              // "x,y" -> when something appeared there (it pops in)
let missed = new Set();     // creatures missed yesterday: a 💭 until the next day
let placing = null;         // a 🥣 / 💧 bought and waiting for a grass square
let said = null;            // {text, until}: the pal says something (print)
let captionUntil = 0;
let visitScene = null;      // a friend's ranch, while 👀 Visit shows it
let sheetName = null;
let foundQueue = [];
const SPEEDS = {slow: 350, fast: 120};
let speed = recall("ranchSpeed") === "fast" ? "fast" : "slow";
const editor = $("code");

// ---- The pal's picture: the kid's own drawing, cut to its squares (like the Bake tab's baker) ----
const PAL_LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";
const palCache = new Map();
function palPicture(pic) {
  if (!pic || !pic.rows || !pic.rows.length) return null;
  const key = JSON.stringify(pic);
  if (palCache.has(key)) return palCache.get(key);
  const cv = document.createElement("canvas");
  cv.width = Math.max(...pic.rows.map(r => r.length)); cv.height = pic.rows.length;
  const g = cv.getContext("2d");
  pic.rows.forEach((row, y) => Array.from(row).forEach((ch, x) => {
    const ink = pic.palette[PAL_LETTERS.indexOf(ch)];
    if (ch !== "." && ink) { g.fillStyle = ink; g.fillRect(x, y, 1, 1); }
  }));
  palCache.set(key, cv);
  return cv;
}

// ---- Drawing a ranch -------------------------------------------------------------------------
const EMOJI = '"Noto Color Emoji", "Apple Color Emoji", "Segoe UI Emoji", sans-serif';
const FENCES = {fence_white: "#f4f1ea", fence_pink: "#ff9cc8", fence_blue: "#7db8f0"};
const NEED_ICONS = [["hungry", "🥕"], ["dirty", "💧"], ["bored", "🎾"]];
function petList(pets) { return Array.isArray(pets) ? pets : Object.entries(pets || {}).map(([id, p]) => Object.assign({id}, p)); }
function layout(cv, sc) {
  const W = cv.clientWidth, H = cv.clientHeight, room = sc.small ? 0 : 50;   // room under the ranch for the caption
  const c = Math.max(8, Math.floor(Math.min(W / (sc.w + 1.1), (H - room) / (sc.h + .9))));
  return {W, H, c, ox: Math.round((W - c * sc.w) / 2), oy: Math.round((H - room - c * sc.h) / 2 + (sc.small ? 0 : 4))};
}
function emoji(g, text, x, y, size) {
  g.font = `${Math.max(8, size)}px ${EMOJI}`;
  g.textAlign = "center"; g.textBaseline = "middle";
  g.fillText(text, x, y + size * .05);
}
function roundRect(g, x, y, w, h, r) {
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}
function tag(g, text, x, y, size, fill, ink) {
  g.font = `800 ${size}px system-ui, sans-serif`;
  const w = g.measureText(text).width + size * .8, h = size * 1.35;
  roundRect(g, x - w / 2, y - h / 2, w, h, h / 2);
  g.fillStyle = fill; g.fill();
  g.fillStyle = ink; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(text, x, y + 1);
}
// Draws a whole ranch on a canvas. sc: {w, h, cells, pets, yard, palPic, pal: {px, py}, kinds,
// missed, placing, small}. now: performance.now(), for bobbing. Returns the layout (for taps).
function drawRanch(cv, sc, now) {
  const dpr = window.devicePixelRatio || 1;
  const want = [Math.round(cv.clientWidth * dpr), Math.round(cv.clientHeight * dpr)];
  if (cv.width !== want[0] || cv.height !== want[1]) { cv.width = want[0]; cv.height = want[1]; }
  const g = cv.getContext("2d"), L = layout(cv, sc), c = L.c, still = sc.still !== undefined ? sc.still : calm();
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  const bob = (k, amp) => still ? 0 : Math.sin(now / 420 + k) * amp;
  // The meadow round the ranch, with a few flowers.
  g.fillStyle = "#dcefc6"; g.fillRect(0, 0, L.W, L.H);
  g.fillStyle = "#cfe6b4";
  for (let i = 0; i < 40; i++) { const x = (i * 97) % L.W, y = (i * 53 + (i % 3) * 31) % L.H; g.beginPath(); g.arc(x, y, 2.2, 0, 7); g.fill(); }
  const yard = sc.yard || [];
  const fence = yard.map(y => FENCES[y.key]).filter(Boolean).pop() || "#c89a68";
  // Pretty things round the edge, outside the fence (fences change the fence's colour instead).
  const things = yard.filter(y => !FENCES[y.key]);
  const spots = [[-.55, -.1], [sc.w + .55, -.1], [-.55, sc.h - .5], [sc.w + .55, sc.h - .5], [-.55, sc.h / 2 - .3],
                 [sc.w + .55, sc.h / 2 - .3], [sc.w / 2 - 1.2, -.55], [sc.w / 2 + 1.2, -.55], [-.55, sc.h + .3], [sc.w + .55, sc.h + .3]];
  things.forEach((t, i) => {
    const [sx, sy] = spots[i % spots.length];
    emoji(g, t.icon, L.ox + sx * c, L.oy + (sy + .5) * c, c * .5);
  });
  // The fence.
  g.lineWidth = Math.max(3, c * .1); g.strokeStyle = fence;
  roundRect(g, L.ox - c * .12, L.oy - c * .12, c * sc.w + c * .24, c * sc.h + c * .24, c * .18); g.stroke();
  g.fillStyle = fence;
  for (let x = 0; x <= sc.w; x++) for (const y of [-.12, sc.h + .12]) { g.beginPath(); g.arc(L.ox + x * c, L.oy + y * c, Math.max(3, c * .08), 0, 7); g.fill(); }
  // The squares.
  for (let y = 0; y < sc.h; y++) for (let x = 0; x < sc.w; x++) {
    const cell = (sc.cells[y] || [])[x] || ["grass"], px = L.ox + x * c, py = L.oy + y * c;
    if (cell[0] === "rock") {
      g.fillStyle = "#9da3ab"; g.fillRect(px, py, c, c);
      g.fillStyle = "#b7bcc3"; g.fillRect(px + 2, py + 2, c - 4, c * .18);
      g.fillStyle = "#858b94"; g.fillRect(px, py + c - c * .14, c, c * .14);
      g.strokeStyle = "rgba(255,255,255,.35)"; g.lineWidth = 1; g.strokeRect(px + .5, py + .5, c - 1, c - 1);
      // Cracks: the fewer hits left, the more cracks. Dots say how many hits are left.
      const hits = cell[1] || 1, first = Math.max(1, 1 + Math.floor((y - 2) / 2) - (sc.pick || 0)), cracks = Math.min(3, Math.max(0, first - hits));
      g.strokeStyle = "#5c626b"; g.lineWidth = Math.max(1.5, c * .03);
      const lines = [[[.3, .2], [.42, .45], [.32, .62], [.45, .85]], [[.7, .25], [.58, .5], [.72, .7]], [[.15, .7], [.3, .78], [.25, .92]]];
      lines.slice(0, cracks).forEach(pts => { g.beginPath(); pts.forEach(([a, b], i) => i ? g.lineTo(px + a * c, py + b * c) : g.moveTo(px + a * c, py + b * c)); g.stroke(); });
      g.fillStyle = "#fff";
      for (let i = 0; i < Math.min(hits, 6); i++) { g.beginPath(); g.arc(px + c * (.5 + (i - (Math.min(hits, 6) - 1) / 2) * .16), py + c * .86, Math.max(2.5, c * .045), 0, 7); g.fill(); }
      continue;
    }
    g.fillStyle = (x + y) % 2 ? "#b4dc93" : "#c0e3a2"; g.fillRect(px, py, c, c);
    g.fillStyle = "rgba(70,130,50,.25)";
    g.fillRect(px + c * .2, py + c * .3, 2, c * .08); g.fillRect(px + c * .72, py + c * .66, 2, c * .08);
    if (sc.placing && cell[0] === "grass" && !petList(sc.pets).some(p => p.x === x && p.y === y)) {
      g.strokeStyle = "#e0a800"; g.lineWidth = 3; g.setLineDash([6, 5]); g.strokeRect(px + 4, py + 4, c - 8, c - 8); g.setLineDash([]);
    }
  }
  // Eggs and things on the squares.
  for (let y = 0; y < sc.h; y++) for (let x = 0; x < sc.w; x++) {
    const under = sc.pal && Math.round(sc.pal.px) === x && Math.round(sc.pal.py) === y;
    const cell = (sc.cells[y] || [])[x] || ["grass"], cx = L.ox + (x + .5 + (under ? .14 : 0)) * c, cy = L.oy + (y + .5) * c;
    const popped = (sc.pops || {})[`${x},${y}`], grow = popped && !still ? Math.min(1, (now - popped) / 350) : 1;
    if (cell[0] === "egg") {
      if (cell[1] === "stone") g.filter = "grayscale(1) brightness(.8)";
      emoji(g, "🥚", cx, cy + bob(x + y, c * .03), c * .58 * (.4 + .6 * grow));
      g.filter = "none";
      if (cell[1] === "sparkly") emoji(g, "✨", cx + c * .26, cy - c * .26 + bob(x, c * .04), c * .3);
      if (cell[1] === "stone") emoji(g, "🪨", cx + c * .28, cy + c * .28, c * .24);
    } else if (cell[0] === "feeder") emoji(g, "🥣", cx, cy, c * .55);
    else if (cell[0] === "bowl") emoji(g, "💧", cx, cy, c * .5);
  }
  // The creatures: big emoji, a name tag, ❤️ hearts, what they need, a 🎁 if they have a gift.
  // Where the pal stands on a creature (or an egg), the creature moves over to make room.
  const tagSize = Math.min(20, Math.max(13, Math.round(c * .19)));    // big screens: tags stay inside their square
  const palAt = sc.pal ? [Math.round(sc.pal.px), Math.round(sc.pal.py)] : null;
  const pets = petList(sc.pets).map(p => {
    const px = p.px !== undefined ? p.px : p.x, py = p.py !== undefined ? p.py : p.y;
    const shared = palAt && Math.round(px) === palAt[0] && Math.round(py) === palAt[1];
    return {p, px: px + (shared ? .18 : 0), py, shared};
  });
  for (const {p, px, py, shared} of pets) {
    const cx = L.ox + (px + .5) * c, cy = L.oy + (py + .42) * c;
    const popped = (sc.pops || {})[`pet${p.id}`], grow = popped && !still ? Math.min(1, (now - popped) / 400) : 1;
    if (p.gold) {
      const glow = g.createRadialGradient(cx, cy, c * .05, cx, cy, c * .45);
      glow.addColorStop(0, "rgba(255,215,64,.75)"); glow.addColorStop(1, "rgba(255,215,64,0)");
      g.fillStyle = glow; g.beginPath(); g.arc(cx, cy, c * .45, 0, 7); g.fill();
    }
    const face = p.emoji || (sc.kinds && sc.kinds[p.kind] && sc.kinds[p.kind].emoji) || "🐾";
    emoji(g, face, cx, cy + bob(+p.id || 0, c * .025), c * (shared ? .46 : .56) * grow);
    if (p.gold) emoji(g, "⭐", cx - c * .32, cy + c * .2, c * .22);
  }
  // The pal: the kid's own drawing (or a farmer), at the left of a square it shares.
  if (sc.pal) {
    const at = sc.pal, x = at.px, y = at.py;
    const cell = ((sc.cells[Math.round(y)] || [])[Math.round(x)]) || [];
    const shared = pets.some(({p}) => Math.round(p.x) === Math.round(x) && Math.round(p.y) === Math.round(y)) || ["egg", "feeder", "bowl"].includes(cell[0]);
    const size = c * (shared ? .38 : .78), hop = at.hop || 0;       // sharing: a small pal in the bottom-left corner
    const left = L.ox + x * c + (shared ? c * .02 : (c - size) / 2), top = L.oy + y * c + (shared ? c * .36 : (c - size) / 2) - hop * c * .2 + bob(9, c * .02);
    const pic = sc.palPic;
    g.fillStyle = "rgba(0,0,0,.14)"; g.beginPath(); g.ellipse(left + size / 2, top + size * .98, size * .32, size * .08, 0, 0, 7); g.fill();
    if (pic) {
      const k = size / Math.max(pic.width, pic.height);
      g.imageSmoothingEnabled = false;
      g.drawImage(pic, left + (size - pic.width * k) / 2, top + (size - pic.height * k), pic.width * k, pic.height * k);
    } else emoji(g, "🧑‍🌾", left + size / 2, top + size / 2, size * .9);
    at.box = [left, top, size];
  }
  for (const {p, px, py} of pets) {
    const cx = L.ox + (px + .5) * c;
    const name = String(p.name || "").slice(0, 12);
    if (name && c >= (sc.nameMin || 34)) tag(g, name, cx, L.oy + (py + .9) * c, Math.min(tagSize, c * .3), "rgba(255,253,248,.95)", "#1b1530");
    const sq = Math.round(px), small = Math.min(tagSize, c * .3);       // its square, for the corners
    const needs = (sc.missed && sc.missed.has(String(p.id)) ? ["💭"] : []).concat(NEED_ICONS.filter(([k]) => p[k]).map(([, e]) => e));
    if (needs.length) {
      const u = Math.min(c, 110), per = Math.min(u * .22, (c * .62 - u * .12) / needs.length);
      const bw = u * .12 + per * needs.length, bh = u * .3, bx = L.ox + (sq + 1) * c - bw - 2, by = L.oy + py * c + 2 + bob((+p.id || 0) + 1, c * .03);
      g.fillStyle = "rgba(255,255,255,.96)"; roundRect(g, bx, by, bw, bh, bh / 2); g.fill();
      g.strokeStyle = "rgba(0,0,0,.12)"; g.lineWidth = 1; g.stroke();
      needs.forEach((e, i) => emoji(g, e, bx + u * .06 + per * (i + .5), by + bh / 2, Math.min(u * .2, per * .92)));
    }
    if (p.hearts) {
      g.font = `900 ${small}px system-ui, ${EMOJI}`; g.textAlign = "left"; g.textBaseline = "middle";
      g.fillStyle = "#c9286f"; g.fillText(`❤️${p.hearts}`, L.ox + sq * c + 3, L.oy + py * c + small * .75);
    }
    if (p.gift) emoji(g, "🎁", L.ox + (sq + .82) * c, L.oy + (py + .62) * c + bob((+p.id || 0) + 2, c * .04), c * .26);
  }
  // What the pal says (print), in a bubble over it.
  if (sc.pal && sc.pal.box && sc.said) {
    const [left, top, size] = sc.pal.box;
    g.font = `800 ${tagSize + 1}px system-ui, sans-serif`;
    const text = sc.said.length > 28 ? sc.said.slice(0, 27) + "…" : sc.said;
    const w = g.measureText(text).width + 20, h = tagSize * 1.8, bx = Math.min(Math.max(4, left + size / 2 - w / 2), L.W - w - 4), by = Math.max(4, top - h - 6);
    g.fillStyle = "#fff"; roundRect(g, bx, by, w, h, 10); g.fill(); g.strokeStyle = "#6a3de8"; g.lineWidth = 2; g.stroke();
    g.fillStyle = "#1b1530"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(text, bx + w / 2, by + h / 2 + 1);
  }
  // Floating words: hearts, clovers, "💨".
  for (const f of sc.fx || []) {
    const u = Math.min(1, (now - f.t0) / f.life);
    g.globalAlpha = 1 - Math.max(0, u - .6) / .4;
    g.font = `900 ${Math.max(15, c * (f.big ? .32 : .24))}px system-ui, ${EMOJI}`;
    g.textAlign = "center"; g.textBaseline = "middle";
    const fx_ = L.ox + (f.x + .5) * c, fy = L.oy + (f.y + .3) * c - u * c * .6;
    g.lineWidth = 4; g.strokeStyle = "rgba(255,255,255,.9)"; g.strokeText(f.text, fx_, fy);
    g.fillStyle = f.color || "#1b1530"; g.fillText(f.text, fx_, fy);
    g.globalAlpha = 1;
  }
  // Night: the ranch goes dark, a moon and a few stars.
  if (sc.dark) {
    g.fillStyle = `rgba(27,21,70,${.62 * sc.dark})`; g.fillRect(0, 0, L.W, L.H);
    g.globalAlpha = sc.dark;
    emoji(g, "🌙", L.W - c * .9, c * .7, c * .7);
    g.fillStyle = "#fff8c4";
    for (let i = 0; i < 14; i++) { g.beginPath(); g.arc((i * 131) % L.W, (i * 47) % (L.H * .5), 1.8, 0, 7); g.fill(); }
    g.globalAlpha = 1;
  }
  return L;
}
// One replay step's change to a scene's squares and creatures, with no sounds or words: the
// projector replays a day small with it (the page's own applyStep does the same, and more).
function stepScene(sc, st) {
  const P = sc.pets, actor = st.who !== undefined ? P[st.who] : sc.pal, pet = st.id !== undefined ? P[st.id] : null;
  if (actor) { actor.x = actor.px = st.x; actor.y = actor.py = st.y; }
  if (st.waste) return;
  const need = {feed: "hungry", wash: "dirty", pet: "bored", eat: "hungry", splash: "dirty", nap: "bored"}[st.do];
  if (need) { const who = ["eat", "splash", "nap"].includes(st.do) ? actor : pet; if (who) who[need] = false; }
  if ((st.do === "move" || st.do === "hop") && st.who !== undefined) {
    for (const row of sc.cells) for (let i = 0; i < row.length; i++) if (row[i][0] === "pet" && row[i][1] === String(st.who)) row[i] = ["grass"];
    if (sc.cells[st.y]) sc.cells[st.y][st.x] = ["pet", String(st.who)];
  }
  if (st.do === "collect" && pet) pet.gift = false;
  if (st.do === "hatch") {
    sc.cells[st.y][st.x] = ["pet", String(st.id)];
    const k = (sc.kinds || {})[st.kind] || {};
    P[st.id] = {id: String(st.id), kind: st.kind, name: k.name || "", gold: st.gold, hearts: 0, x: st.x, y: st.y, emoji: k.emoji};
  }
  if (st.do === "dig") {
    const [ax, ay] = st.at;
    sc.cells[ay][ax] = st.left > 0 ? ["rock", st.left] : st.find === "stone_egg" ? ["egg", "stone"] : ["grass"];
  }
}
// On a page with no code box (the projector), only the drawing is wanted: hand it over and stop here.
if (!editor) { window.RanchArt = {drawRanch, palPicture, stepScene, petList}; return; }

// ---- Scenes: the ranch as the canvas shows it -------------------------------------------------
function kindName(kind) { return (kinds[kind] && kinds[kind].name) || kind; }
function sceneFrom(view, pets) {
  const list = petList(pets || view.pets).map(p => Object.assign({}, p, {emoji: p.emoji || (kinds[p.kind] && kinds[p.kind].emoji)}));
  const dict = {};
  for (const p of list) dict[p.id] = p;
  const start = view.pal_start || [0, 0];
  return {w: view.w, h: view.h, cells: clone(view.cells), pets: dict, yard: view.yard || [], kinds, pops, pick: view.levels ? view.levels.pick : 0,
          palPic: palPicture(S && S.pal), pal: {x: start[0], y: start[1], px: start[0], py: start[1]}, fx: [], missed};
}
function cellAt(x, y) { return (scene.cells[y] || [])[x]; }

// ---- The code box ------------------------------------------------------------------------------
function codeLines(code) { return code.split("\n").filter(l => l.trim() && !l.trim().startsWith("#")).length; }
function lineHeight() { return parseFloat(getComputedStyle(editor).lineHeight) || 24; }
function saveCodes() { if (me && S) store(`ranchCode:${me}`, JSON.stringify({pal: codes.pal, rules: codes.rules, day: S.day})); }
function updateEditor() {
  const lines = editor.value.split("\n"), bad = errorLines[tab];
  $("gutter").innerHTML = lines.map((_, i) =>
    `<span class="${i + 1 === bad ? "bad" : i + 1 === activeLine ? "on" : ""}">${i + 1}</span>`).join("");
  $("gutter").scrollTop = editor.scrollTop;
  const bar = $("lineBar"), put = putLine && performance.now() < putUntil ? putLine : null, n = bad || activeLine || put;
  bar.hidden = !n || editor.hidden;
  if (n) {
    bar.style.top = `${8 + (n - 1) * lineHeight() - editor.scrollTop}px`;
    bar.className = "line-bar" + (bad ? " bad" : !activeLine && put ? " put" : "");
  }
  if (S) {
    const used = codeLines(editor.value);
    $("lineCount").textContent = editor.hidden ? "" : `🧠 ${used} of ${S.memory} lines`;
    $("lineCount").classList.toggle("over", used > S.memory);
  }
  renderTry();
}
function showLine(n) {
  activeLine = n || null;
  if (n) {
    const h = lineHeight(), top = (n - 1) * h;
    if (top < editor.scrollTop || top + h > editor.scrollTop + editor.clientHeight - 10) editor.scrollTop = Math.max(0, top - editor.clientHeight / 2);
  }
  updateEditor();
}
function typed() {
  errorLines[tab] = null;
  codes[tab] = editor.value;
  saveCodes();
  updateEditor();
}
function switchTab(which) {
  if (which === tab) return;
  codes[tab] = editor.value;
  tab = which;
  renderTab();
}
function renderTab() {
  document.querySelectorAll("[data-ranch-tab]").forEach(b => { b.classList.toggle("on", b.dataset.ranchTab === tab); b.setAttribute("aria-selected", b.dataset.ranchTab === tab); });
  $("codeBox").classList.toggle("rules", tab === "rules");
  const locked = tab === "rules" && !S.rules_open;
  editor.hidden = $("gutter").hidden = locked;
  $("rulesLocked").hidden = !locked;
  if (locked) {
    const school = S.shop.upgrades.find(u => u.key === "tank");
    const word = S.words.find(w => w.who === "tab");
    $("rulesLocked").innerHTML = `<p><b>🐾 Creature rules</b>: write  <code>def bunny():</code>  once, and every bunny runs it by itself.</p>` +
      (S.rules_chapter
        ? `<p>🎓 Buy <b>Creature school</b> in the 🛒 Shop${school && school.cost ? ` (🍀 ${school.cost})` : ""} to open it.</p><button class="soft" data-ranch-panel="shop">🛒 Open the Shop</button>`
        : `<p>🔒 ${fmt(word ? word.locked : "Finish 🎵 Make Music in Code to open it.")} Then buy 🎓 Creature school in the 🛒 Shop.</p>`);
  }
  editor.value = codes[tab];
  editor.placeholder = tab === "rules" ? "def bunny():\n    if hungry():\n        eat()" : "Type your code here";
  editor.setAttribute("aria-label", tab === "rules" ? "Your creature rules" : "Your pal's code");
  activeLine = null;
  updateEditor();
}
// Typing: Tab pushes a line in, Enter keeps the push (and adds one after a colon), brackets and
// quotes close themselves, and Ctrl+Enter runs the day. The same as the Rover Farm's code box.
function codeKey(e) {
  const t = editor, at = t.selectionStart, flat = at === t.selectionEnd;
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); pressRun(); return; }
  if (e.key === "Tab") {
    e.preventDefault();
    if (!e.shiftKey) { document.execCommand("insertText", false, "    "); return; }
    const start = t.value.lastIndexOf("\n", at - 1) + 1, pad = t.value.slice(start).match(/^ {1,4}/);
    if (pad) { t.setSelectionRange(start, start + pad[0].length); document.execCommand("delete"); }
    return;
  }
  if (e.key === "Enter") {
    const before = t.value.slice(0, at), line = before.slice(before.lastIndexOf("\n") + 1);
    const indent = line.match(/^ */)[0] + (/:\s*$/.test(line) ? "    " : "");
    e.preventDefault(); document.execCommand("insertText", false, "\n" + indent);
    t.scrollLeft = 0; return;
  }
  if (e.key === "Backspace" && flat) {
    const start = t.value.lastIndexOf("\n", at - 1) + 1, before = t.value.slice(start, at);
    if (before && !before.trim() && before.length % 4 === 0) { e.preventDefault(); t.setSelectionRange(at - 4, at); document.execCommand("delete"); return; }
    if (/\(\)|""/.test(t.value.slice(at - 1, at + 1))) { e.preventDefault(); t.setSelectionRange(at - 1, at + 1); document.execCommand("delete"); return; }
  }
  const next = t.value[at] || "";
  if (flat && (e.key === ")" || e.key === '"') && next === e.key) { e.preventDefault(); t.setSelectionRange(at + 1, at + 1); return; }
  if (flat && (e.key === "(" || e.key === '"') && !/\w/.test(next)) {
    e.preventDefault(); document.execCommand("insertText", false, e.key === "(" ? "()" : '""');
    t.setSelectionRange(at + 1, at + 1);
  }
}
// ❓ A word pressed in the Words panel goes in at the cursor, on a line of its own.
function insertWord(text) {
  const t = editor;
  t.focus();
  let at = t.selectionStart;
  const before = t.value.slice(0, at), line = before.slice(before.lastIndexOf("\n") + 1);
  const indent = line.match(/^ */)[0];
  let out = text;
  if (line.trim()) out = "\n" + indent + (/:\s*$/.test(line) ? "    " : "") + text;
  else if (line.length !== indent.length) out = text;
  const after = t.value.slice(at), restOfLine = after.slice(0, after.indexOf("\n") < 0 ? after.length : after.indexOf("\n"));
  if (restOfLine.trim()) out += "\n" + indent;
  if (!document.execCommand("insertText", false, out)) { t.value = t.value.slice(0, at) + out + t.value.slice(at); }
  const lineNo = t.value.slice(0, t.selectionStart).split("\n").length - (restOfLine.trim() ? 1 : 0);
  putLine = lineNo; putUntil = performance.now() + 1800;
  typed();
  setTimeout(updateEditor, 1900);
}

// ---- The job card, with the code to type ---------------------------------------------------------
function renderJob() {
  const j = S.job;
  let html;
  if (!j) html = `<div class="job-top"><b>🎉 Every job is done!</b></div><p>Keep your ranch growing: fill the 📖 Book and reach the 🏅 Goals.</p>`;
  else {
    html = `<div class="job-top"><small>Job ${j.n} of ${j.of}</small><b>${esc(j.title)}</b><span class="pay">🍀 +${j.pay}${S.job_coins ? ` · 🪙 +${S.job_coins}` : ""}</span></div>` +
      `<p>${fmt(j.say)}</p>` +
      (j.waits ? `<div class="waits">🔒 ${fmt(j.waits)}</div>`
        : `<div class="try"><span class="try-head">✍️ Type this:</span><pre id="tryCode"></pre></div>`);
  }
  $("job").innerHTML = html;
  renderTry();
}
function renderTry() {
  const pre = $("tryCode"), j = S && S.job;
  if (!pre || !j) return;
  const want = j.code.replace(/\n+$/, "").split("\n");
  const have = (tab === "pal" ? editor.value : codes.pal).split("\n").filter(l => l.trim()).map(l => l.replace(/\s+$/, ""));
  const ruleJob = j.key === "school";
  const box = ruleJob ? codes.rules : null;
  const lines = ruleJob ? (tab === "rules" ? editor.value : box).split("\n").filter(l => l.trim()).map(l => l.replace(/\s+$/, "")) : have;
  let next = -1;
  pre.innerHTML = want.map((line, i) => {
    const ok = lines[i] === line;
    if (!ok && next < 0) next = i;
    return `<span class="${ok ? "ok" : i === next ? "next" : ""}">${esc(line) || " "}</span>`;
  }).join("");
  $("runButton").classList.toggle("nudge", !busy && next < 0 && (S.day < 3));
}

// ---- The bar under the ranch -------------------------------------------------------------------
let shownClovers = 0;
function showEnergy(left, full) {
  $("energyFill").style.width = `${Math.max(0, 100 * left / full)}%`;
  $("energyText").textContent = `${Math.max(0, left)} of ${full}`;
  $("energy").classList.toggle("low", left / full <= .2);
}
function showClovers(n, bump) {
  shownClovers = n;
  $("clovers").textContent = `🍀 ${n}`;
  if (bump) { $("clovers").classList.remove("bump"); void $("clovers").offsetWidth; $("clovers").classList.add("bump"); }
}
function renderTop() {
  $("dayLabel").textContent = `Day ${S.day + 1}`;
  showEnergy(S.energy, S.energy);
  showClovers(S.clovers);
  const nu = S.next_up;
  $("nextUp").hidden = !nu;
  if (nu) {
    const bar = nu.need ? Math.min(100, 100 * nu.have / nu.need) : 0;
    const count = nu.kind === "shop" ? `🍀 ${Math.min(nu.have, nu.need)} of ${nu.need}` : `${nu.have} of ${nu.need}`;
    $("nextUp").innerHTML = `<span class="t">🎯 Next: ${nu.icon} ${esc(nu.text)} · ${count}</span><i><b style="width:${bar}%"></b></i>`;
    $("nextUp").title = `${$("nextUp").textContent}. Press to see it.`;
    $("nextUp").dataset.ranchPanel = nu.kind === "shop" ? "shop" : "goals";
  }
  const can = [...S.shop.upgrades, ...S.shop.homes, ...S.shop.things, ...S.shop.yard].filter(g => g.can).length;
  $("shopPip").hidden = !can; $("shopPip").textContent = can;
  $("speedButton").textContent = speed === "slow" ? "🐢 Slow" : "🐇 Fast";
  $("speedButton").title = speed === "slow" ? "The day plays slowly. Press for fast." : "The day plays fast. Press for slow.";
}
function take(view) {
  S = Object.assign({}, S, view);
  kinds = {};
  for (const k of S.book.kinds) kinds[k.key] = {emoji: k.emoji, name: k.name};
  scene = sceneFrom(S);
  scene.placing = !!placing;
  renderTop(); renderJob();
  if (tab === "rules" && !S.rules_open) renderTab(); else updateEditor();
  if (sheetName && sheetName !== "visit" && sheetName !== "pet") openSheet(sheetName, true);
}

// ---- The note under the Run button ---------------------------------------------------------------
function note(kind, head, lines) {
  const box = $("note");
  box.className = `note ${kind}`;
  box.innerHTML = (head ? `<b class="head">${head}</b>` : "") + lines.join("");
  box.scrollTop = 0;
  void box.offsetWidth; box.classList.add("pop");
}
function caption(text, waste, ms) {
  const el = $("caption");
  el.textContent = text; el.hidden = !text;
  el.classList.toggle("waste", !!waste);
  captionUntil = ms ? performance.now() + ms : 0;
}
function toast(icon, title, text) {
  const el = document.createElement("div");
  el.className = "toast";
  el.innerHTML = `<span class="ico">${icon}</span><div><b>${esc(title)}</b>${text ? `<small>${fmt(text)}</small>` : ""}</div>`;
  $("toasts").appendChild(el);
  while ($("toasts").children.length > 3) $("toasts").firstChild.remove();     // at most 3, so the ranch stays in view
  setTimeout(() => el.classList.add("out"), 4200);
  setTimeout(() => el.remove(), 4700);
}

// ---- Playing a day back ---------------------------------------------------------------------------
const WAYS = {right: [1, 0], left: [-1, 0], up: [0, -1], down: [0, 1]};
const WASTE_WORDS = {
  rock: "Bump! Rock is in the way.", fence: "Bump! That's the fence.", nobody: "Nobody is on this square.",
  no_gift: "No 🎁 gift here today.", no_egg: "No egg on this square.", no_gem: "A ✨ sparkly egg needs a 💎 gem from the bag.",
  no_rock: "No rock that way.", not_in_bag: "That isn't in the bag.", no_feeder: "No 🥣 feeder next to it.",
  no_bowl: "No 💧 water bowl next to it.", blocked: "It can't hop there.",
};
function nameOf(id) { const p = scene.pets[id]; return p ? p.name || kindName(p.kind) : "the creature"; }
function captionFor(st) {
  const who = st.who !== undefined ? nameOf(st.who) : null;
  const finds = S.finds || {};
  if (st.waste) {
    if (st.waste === "no_need") {
      const need = {feed: "hungry", wash: "dirty", pet: "bored", eat: "hungry", splash: "dirty", nap: "bored"}[st.do];
      return `💨 ${who || nameOf(st.id)} wasn't ${need || "needing that"}.`;
    }
    return `💨 ${who ? who + ": " : ""}${WASTE_WORDS[st.waste] || "Nothing happened."}`;
  }
  switch (st.do) {
    case "move": return who ? `${who} hops ${st.way}.` : `The pal walks ${st.way}.`;
    case "hop": return `${who} hops ${st.way}.`;
    case "feed": return `🥕 The pal feeds ${nameOf(st.id)}.`;
    case "wash": return `💧 The pal washes ${nameOf(st.id)}.`;
    case "pet": return `🎾 The pal plays with ${nameOf(st.id)}.`;
    case "collect": return `🎁 ${nameOf(st.id)}'s gift: 🍀 +${st.pay}`;
    case "hatch": return `🐣 The egg hatches: ${st.gold ? "a GOLDEN " : "a "}${kindName(st.kind)}!${st.free_home ? " It brought its 🌋 Warm rocks home!" : ""}`;
    case "dig": {
      if (st.left > 0) return `⛏️ Crack! ${plural(st.left, "more hit")} to break it.`;
      if (!st.find) return "⛏️ The rock breaks. Nothing inside.";
      if (st.find === "stone_egg") return "⛏️ The rock breaks: a stone egg was inside!";
      const f = finds[st.find] || {icon: "💎", name: st.find};
      return `⛏️ The rock breaks: a ${f.icon} ${f.name}!${st.sold ? ` The bag is full, so it sold for 🍀 ${st.sold}.` : ""}`;
    }
    case "sell": { const f = finds[st.what] || {icon: "", name: st.what}; return `🪙 The pal sells a ${f.icon} ${f.name}: 🍀 +${st.pay}`; }
    case "eat": return `🥣 ${who} eats from the feeder.`;
    case "splash": return `💧 ${who} splashes in the water bowl.`;
    case "nap": return `💤 ${who} has a nap.`;
  }
  return "";
}
function addFx(x, y, text, color, big) { scene.fx.push({x, y, text, color, big, t0: performance.now(), life: big ? 1300 : 900}); }
function stepMs(n) { const base = Math.min(SPEEDS.slow, Math.max(90, 25000 / Math.max(1, n))); return speed === "slow" ? base : Math.max(40, base / 3); }
function playDay(out) {
  return new Promise(done => {
    scene = sceneFrom(S, out.start.pets);
    scene.cells = clone(out.start.cells);
    scene.missed = missed = new Set();
    play = {out, i: 0, t0: performance.now(), ms: stepMs(out.steps.length), begun: false, skip: false, done, clovers: S.clovers};
    $("runButton").textContent = "⏭ Skip to the end";
    $("runButton").classList.add("skip"); $("runButton").classList.remove("nudge");
  });
}
function stepPlay(now) {
  const steps = play.out.steps;
  while (play.i < steps.length) {
    const st = steps[play.i];
    const actor = st.who !== undefined ? scene.pets[st.who] : scene.pal;
    if (!play.begun) {
      play.begun = true;
      play.from = actor ? [actor.x, actor.y] : [0, 0];
      const box = st.who !== undefined ? "rules" : "pal";
      if (box === tab && st.line) showLine(st.line); else if (activeLine) showLine(null);
      if (!play.skip) caption(captionFor(st), !!st.waste);
    }
    const u = play.skip ? 1 : (now - play.t0) / play.ms;
    if (u < 1) {
      if (actor && (st.do === "move" || st.do === "hop") && !st.waste) {
        const e = u < .5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;
        actor.px = play.from[0] + (st.x - play.from[0]) * e; actor.py = play.from[1] + (st.y - play.from[1]) * e;
        if (actor === scene.pal) actor.hop = Math.sin(u * Math.PI);
      } else if (actor && st.do === "bump" && !calm()) {
        const k = Math.sin(u * Math.PI) * .18, v = WAYS[st.way] || [0, 0];
        actor.px = st.x + v[0] * k; actor.py = st.y + v[1] * k;
      }
      return;
    }
    applyStep(st, play.skip);
    play.i++; play.begun = false;
    play.t0 = play.skip || now - play.t0 > play.ms * 3 ? now : play.t0 + play.ms;
    const words = play.out.prints.filter(p => p.step === play.i).pop();
    if (words && !play.skip) { said = {text: words.text, until: now + 1500}; }
  }
  const done = play.done;
  play = null;
  done();
}
function applyStep(st, quiet) {
  const P = scene.pets;
  const actor = st.who !== undefined ? P[st.who] : scene.pal;
  if (actor) { actor.x = actor.px = st.x; actor.y = actor.py = st.y; actor.hop = 0; }
  if (st.who === undefined && typeof st.e === "number") showEnergy(st.e, play.out.energy);
  if (st.waste) {
    if (!quiet) { addFx(st.x, st.y, "💨", "#7a7287"); SFX.play(st.do === "bump" ? "bump" : "puff"); }
    return;
  }
  const pet = st.id !== undefined ? P[st.id] : null;
  switch (st.do) {
    case "move": case "hop":
      if (st.who !== undefined) {         // a creature hopped: its square moves with it
        for (const row of scene.cells) for (let i = 0; i < row.length; i++) if (row[i][0] === "pet" && row[i][1] === String(st.who)) row[i] = ["grass"];
        if (scene.cells[st.y]) scene.cells[st.y][st.x] = ["pet", String(st.who)];
      }
      if (!quiet) SFX.step("step");
      break;
    case "feed": if (pet) pet.hungry = false; if (!quiet) { addFx(st.x, st.y, "🥕", "#e07a00"); SFX.play("feed"); } break;
    case "wash": if (pet) pet.dirty = false; if (!quiet) { addFx(st.x, st.y, "🫧", "#2d7fd0"); SFX.play("wash"); } break;
    case "pet": if (pet) pet.bored = false; if (!quiet) { addFx(st.x, st.y, "💕", "#c9286f"); SFX.play("pet"); } break;
    case "eat": if (actor) actor.hungry = false; if (!quiet) { addFx(st.x, st.y, "😋", "#e07a00"); SFX.play("feed"); } break;
    case "splash": if (actor) actor.dirty = false; if (!quiet) { addFx(st.x, st.y, "🫧", "#2d7fd0"); SFX.play("wash"); } break;
    case "nap": if (actor) actor.bored = false; if (!quiet) addFx(st.x, st.y, "💤", "#6a3de8"); break;
    case "collect":
      if (pet) pet.gift = false;
      play.clovers += st.pay || 0; showClovers(play.clovers, !quiet);
      if (!quiet) { addFx(st.x, st.y, `🍀 +${st.pay}`, "#2f9e4f", true); SFX.play("coin"); }
      break;
    case "hatch":
      scene.cells[st.y][st.x] = ["pet", String(st.id)];
      P[st.id] = {id: String(st.id), kind: st.kind, name: kindName(st.kind), gold: st.gold, hearts: 0, hungry: false, dirty: false,
                  bored: false, gift: false, x: st.x, y: st.y, emoji: kinds[st.kind] && kinds[st.kind].emoji};
      pops[`pet${st.id}`] = performance.now();
      if (!quiet) { addFx(st.x, st.y, st.gold ? "🌟" : "🐣", "#c9286f", true); SFX.play("hatch"); }
      break;
    case "dig": {
      const [ax, ay] = st.at;
      if (st.left > 0) { scene.cells[ay][ax] = ["rock", st.left]; if (!quiet) { addFx(ax, ay, "💥", "#5c626b"); SFX.play("dig"); } break; }
      scene.cells[ay][ax] = st.find === "stone_egg" ? ["egg", "stone"] : ["grass"];
      pops[`${ax},${ay}`] = performance.now();
      if (st.sold) { play.clovers += st.sold; showClovers(play.clovers, !quiet); }
      const f = st.find && st.find !== "stone_egg" ? (S.finds[st.find] || {}).icon : st.find === "stone_egg" ? "🥚" : "";
      if (!quiet) { addFx(ax, ay, f || "💥", "#5c626b", !!f); SFX.play("dig"); if (f) setTimeout(() => SFX.play("coin"), 150); }
      break;
    }
    case "sell":
      play.clovers += st.pay || 0; showClovers(play.clovers, !quiet);
      if (!quiet) { addFx(st.x, st.y, `🍀 +${st.pay}`, "#2f9e4f", true); SFX.play("coin"); }
      break;
  }
}
// Night: the ranch goes dark, hearts float up, eggs appear, and the morning comes.
function nightfall(swap, quick) {
  return new Promise(done => {
    if (calm() || quick) { swap(); done(); return; }
    SFX.play("night");
    night = {t0: performance.now(), dur: 2000, swapped: false, swap, done};
  });
}
function stepNight(now) {
  const u = (now - night.t0) / night.dur;
  scene.dark = u < .35 ? u / .35 : u < .65 ? 1 : Math.max(0, 1 - (u - .65) / .35);
  if (u >= .5 && !night.swapped) { night.swapped = true; night.swap(); scene.dark = 1; }
  if (u >= 1) { scene.dark = 0; const done = night.done; night = null; done(); }
}

// ---- Running a day --------------------------------------------------------------------------------
async function pressRun() {
  SFX.wake();
  if (play) { play.skip = true; return; }
  if (night) { night.t0 -= night.dur; return; }
  if (!busy) runDay();
}
async function runDay() {
  if (busy || !S) return;
  busy = true;
  closePlacing();
  codes[tab] = editor.value;
  errorLines.pal = errorLines.rules = null; activeLine = null; updateEditor();
  $("runButton").disabled = true;
  let out = null;
  for (let tries = 0; tries < 5 && (!out || out.wait); tries++) {
    if (out) await sleep(400);
    out = await post("/pixel/ranch/run", Object.assign({id: me, code: codes.pal}, S.rules_open ? {rules: codes.rules} : {})).catch(() => null);
  }
  $("runButton").disabled = false;
  if (!out || out.wait) {
    busy = false;
    note("bad", "No answer from the game", [`<p>Check the computer is online, then press ▶ Run the day again.</p>`]);
    return;
  }
  if (out.error === "join") { gate("Open Pixel Pals first, then come back to the 🐾 Ranch."); return; }
  if (out.open === false) { gate(out.error); return; }
  if (!out.counted) {          // nothing happened: the code couldn't be read, or it stopped on its first line
    busy = false;
    take(out.view);
    markError(out);
    SFX.play("error");
    note("bad", out.error && out.error.startsWith("🧠") ? "🧠 Too many lines" : "🛠 One thing to fix",
         [`<p>${fmt(out.error || "Your pal didn't do anything. Give it a job, like  feed()")}</p>`,
          `<p>Nothing is lost. The day hasn't started yet. Fix it, then press ▶ Run the day.</p>`]);
    return;
  }
  const before = S;
  await playDay(out);
  if (said) await sleep(Math.max(0, Math.min(1300, said.until - performance.now())));
  caption("");
  showLine(null);
  $("runButton").textContent = "🌙 Night…";
  await nightfall(() => {
    take(out.view);
    const n = out.night || {};
    missed = new Set((n.missed || []).map(String));
    scene.missed = missed;
    for (const id of n.hearts || []) { const p = scene.pets[id]; if (p) addFx(p.x, p.y, "❤️ +1", "#c9286f", true); }
    for (const egg of n.eggs || []) pops[`${egg.x},${egg.y}`] = performance.now();
  }, !out.steps.length);
  $("runButton").textContent = "▶ Run the day";
  $("runButton").classList.remove("skip");
  busy = false;
  morningCard(out, before);
  // A new job is done on the 🐾 Creature rules tab: the next job's code is for the pal, so go back there.
  if ((out.jobs || []).length && tab === "rules" && S.job && S.job.key !== "school") switchTab("pal");
  saveCodes();
  updateEditor();
}
function markError(out) {
  if (!out.error) return;
  const where = out.error_in === "rules" ? "rules" : "pal";
  if (where !== tab) switchTab(where);
  errorLines[where] = out.line || null;
  if (out.line) { editor.scrollTop = Math.max(0, (out.line - 3) * lineHeight()); editor.scrollLeft = 0; }
  updateEditor();
}
function morningCard(out, before) {
  const n = out.night || {hearts: [], eggs: []};
  const hearts = (n.hearts || []).length, eggs = (n.eggs || []).length;
  const lines = [`<div class="sum"><span>❤️ ${plural(hearts, "heart")}</span><span>🥚 ${plural(eggs, "egg")}</span><span>🍀 +${out.earned}</span>` +
                 (out.perfect ? `<span class="perfect">💯 Perfect day! (+${out.bonus} 🍀)</span>` : "") + `</div>`];
  if (out.error) {
    markError(out);
    lines.push(`<p>🛠 ${fmt(out.error)}</p><p>What your pal did before that still counts.</p>`);
  }
  const tip = (out.tips || [])[0];
  if (tip) lines.push(`<p>💡 ${fmt(tip)}</p>`);
  for (const line of out.notes || []) lines.push(`<p>${fmt(line)}</p>`);
  for (const p of out.prints || []) lines.push(`<p class="said">💬 Your pal said: ${esc(p.text)}</p>`);
  if (!out.error && before.day === 0) lines.push(`<p>☀️ It's a new morning. Press ▶ Run the day again: your code runs every day.</p>`);
  note(out.error ? "bad" : "fine", `☀️ Good morning! Day ${before.day + 1} is done.`, lines);
  SFX.play(out.error ? "error" : "morning");
  for (const job of out.jobs || []) {
    setTimeout(() => SFX.play("job"), 300);
    toast("✅", `Job done: ${job.title}`, `🍀 +${job.pay}${S.job_coins ? `  ·  🪙 +${S.job_coins}` : ""}`);
    $("job").classList.remove("done"); void $("job").offsetWidth; $("job").classList.add("done");
  }
  for (const goal of out.goals || []) toast("🏅", `Goal: ${goal.text}`, `🍀 +${goal.prize}`);
  for (const badge of out.badges || []) toast(badge.icon, `New badge: ${badge.name}`, badge.how);
  if (out.class_goal_reached) toast("🏆", "The class goal is reached!", "Everyone with a ranch gets a ✨ sparkly egg tomorrow.");
  for (const kind of out.found || []) foundQueue.push(kind);
  showFound();
}
// 📖 A kind that's new to the book: a big card with confetti, over the right side.
function showFound() {
  if (!$("found").hidden || !foundQueue.length) return;
  const kind = foundQueue.shift(), k = kinds[kind] || {emoji: "🐾", name: kind};
  const hatched = Object.values(scene.pets).find(p => p.kind === kind);
  $("foundEmoji").textContent = k.emoji;
  $("foundTitle").textContent = `New: ${k.name}!`;
  $("foundSay").innerHTML = `${hatched && hatched.gold ? "⭐ A golden one! " : ""}It's in your 📖 Book now: ${S.book.found} of ${S.book.of} found. Tap it on your ranch to give it a name.`;
  $("found").hidden = false;
  const box = $("confetti");
  box.innerHTML = "";
  if (!calm()) {
    const colours = ["#ff5fa2", "#ffd23f", "#2ec4a6", "#6a3de8", "#ff9a5c"];
    for (let i = 0; i < 40; i++) {
      const bit = document.createElement("i");
      bit.style.left = `${(i * 37) % 100}%`; bit.style.background = colours[i % colours.length];
      bit.style.animationDelay = `${(i % 10) * .08}s`;
      box.appendChild(bit);
    }
  }
  SFX.play("hatch");
  $("foundOk").focus({preventScroll: true});
}

// ---- Panels over the right side ------------------------------------------------------------------
function openSheet(name, again) {
  if (name === "next") name = $("nextUp").dataset.ranchPanel || "goals";
  sheetName = name;
  document.querySelectorAll(".panel-buttons [data-ranch-panel]").forEach(b => b.classList.toggle("on", b.dataset.ranchPanel === name));
  const body = $("sheetBody"), top = again ? body.scrollTop : 0;
  const [title, html] = ({book: bookSheet, shop: shopSheet, bag: bagSheet, goals: goalsSheet, visit: visitSheet, words: wordsSheet}[name] || (() => ["", ""]))();
  if (!title) return;
  $("sheetTitle").textContent = title;
  body.innerHTML = html;
  $("sheet").hidden = false;
  body.scrollTop = top;
  if (!again) $("sheetClose").focus({preventScroll: true});
}
function closeSheet() {
  $("sheet").hidden = true;
  sheetName = null; visitScene = null;
  document.querySelectorAll(".panel-buttons [data-ranch-panel]").forEach(b => b.classList.remove("on"));
}
function bookSheet() {
  const b = S.book;
  let html = `<p class="say">Every kind of creature has a space. Hatch eggs to fill them! ${b.title ? `<b>${esc(b.title)}</b>` : ""}</p>`;
  for (const [home, h] of Object.entries(b.homes)) {
    const list = b.kinds.filter(k => k.home === home), got = list.filter(k => k.have).length;
    const have = S.homes.includes(home);
    html += `<div class="book-home"><h3>${h.icon} ${esc(h.name)} <small>${got} of ${list.length}${have ? "" : " · get this home in the 🛒 Shop"}</small></h3><div class="book-grid">` +
      list.map(k => `<div class="kind ${k.have ? k.gold ? "gold" : "" : "miss"}" title="${k.have ? esc(k.name) : "Not found yet"}"><span class="e" aria-hidden="true">${k.emoji}</span>` +
        `<span>${k.have ? esc(k.name) : "?"}</span>${k.have ? `<span>×${k.count}${k.gold ? ` ⭐${k.gold}` : ""}</span>` : ""}</div>`).join("") + `</div></div>`;
  }
  return [`📖 Book: ${b.found} of ${b.of}`, html];
}
function buyRow(kind, g, what, small, have) {
  const right = have ? `<span class="tag">✓ Yours</span>` : g.cost === null || g.cost === undefined ? `<span class="tag">✓ All done</span>`
    : `<button class="buy" data-ranch-buy="${kind}" data-ranch-what="${esc(g.key)}" ${g.can ? "" : "disabled"} title="${g.can ? "Buy it" : `You need 🍀 ${g.cost}`}">🍀 ${g.cost}</button>`;
  return `<div class="row ${have ? "have" : ""}"><span class="ico" aria-hidden="true">${g.icon}</span><div><b>${esc(what)}</b>${small ? `<small>${small}</small>` : ""}</div>${right}</div>`;
}
function shopSheet() {
  const sh = S.shop;
  let html = `<p class="say">You have <b>🍀 ${S.clovers}</b> clovers. Your pal earns more with every day it runs.</p>`;
  html += `<h3>⬆️ Make your pal better</h3><div class="rows">` + sh.upgrades.map(u =>
    buyRow("upgrade", u, u.name, (u.next ? `Now: ${esc(u.now)} → next: ${esc(u.next)}` : `Now: ${esc(u.now)}`).replace("rock takes 0 fewer hits", "a plain pick"))).join("") + `</div>`;
  html += `<h3>🏠 Homes: eggs can hatch new creatures</h3><div class="rows">` + sh.homes.map(h =>
    buyRow("home", h, h.name, `Eggs can hatch ${h.kinds.join(" ")}`, h.have)).join("") + `</div>`;
  html += `<h3>🧰 For your 🐾 creature rules</h3><div class="rows">` + sh.things.map(t =>
    buyRow("thing", t, t.name, fmt(t.say) + (t.why ? `<br>${fmt(t.why)}` : "") + (t.can ? "<br>Then tap a grass square to put it there." : ""))).join("") + `</div>`;
  html += `<h3>🌷 Pretty things for your ranch</h3><div class="rows">` + sh.yard.map(y =>
    buyRow("yard", y, y.name, "", y.have)).join("") + `</div>`;
  return [`🛒 Shop · 🍀 ${S.clovers}`, html];
}
function bagSheet() {
  const counts = {};
  for (const f of S.bag) counts[f] = (counts[f] || 0) + 1;
  const sellWord = S.words.find(w => w.word === "sell");
  let html = `<p class="say">${S.bag.length ? `Your pal dug these up. Prices change every day.` : `Your bag is empty. Dig rock with  <code>dig("down")</code>  to find treasure.`}</p>`;
  html += `<div class="rows">` + Object.entries(S.finds).map(([key, f]) => {
    const n = counts[key] || 0, price = S.prices[key];
    return `<div class="row ${n ? "" : "have"}"><span class="ico" aria-hidden="true">${f.icon}</span><div><b>${esc(f.name)} × ${n}</b><small>Today: 🍀 ${price} each</small></div>` +
      `<button class="buy" data-ranch-sell="${key}" ${n ? "" : "disabled"}>Sell 1</button></div>`;
  }).join("") + `</div>`;
  if (sellWord && !sellWord.open) html += `<p class="say" style="margin-top:10px">🔒 ${fmt(sellWord.locked)}</p>`;
  return [`🎒 Bag: ${S.bag.length} of ${S.bag_max}`, html];
}
function goalsSheet() {
  const cg = S.class_goal;
  let html = "";
  if (cg) html += `<div class="class-goal"><b>🏆 Class goal: give ❤️ ${cg.need} hearts together</b><div class="meter"><b style="width:${Math.min(100, 100 * cg.have / cg.need)}%"></b></div>` +
    `<small>${cg.have} of ${cg.need} so far. Every heart on every ranch counts. Reach it and everyone gets a ✨ sparkly egg!</small></div>`;
  html += `<div class="rows">` + S.goals.map(g => `<div class="row ${g.done ? "done" : ""}"><span class="ico" aria-hidden="true">${g.icon}</span>` +
    `<div><b>${esc(g.text)}</b><div class="meter"><b style="width:${Math.min(100, 100 * g.have / g.need)}%"></b></div><small>${g.have} of ${g.need}</small></div>` +
    (g.done ? `<span class="tag">✓ Done</span>` : `<span class="tag">🍀 +${g.prize}</span>`) + `</div>`).join("") + `</div>`;
  return [`🏅 Goals`, html];
}
function visitSheet() {
  if (!S.friends.length) return ["👀 Visit a friend", `<p class="say">Nobody else has a ranch yet. When a friend runs a day on their ranch, they show up here.</p>`];
  return ["👀 Visit a friend", `<p class="say">Press a name to look at their ranch and read their code.</p><div class="friends">` +
    S.friends.map(f => `<button class="soft" data-ranch-visit="${esc(f.who)}">🐾 ${esc(f.name)}</button>`).join("") + `</div>`];
}
async function openVisit(who) {
  const out = await get(`/pixel/ranch/visit?id=${encodeURIComponent(me)}&who=${encodeURIComponent(who)}`).catch(() => null);
  if (!out || out.error) { toast("👀", "Not there", (out && out.error) || "That ranch didn't load. Try again."); return; }
  sheetName = "visit";
  $("sheetTitle").textContent = `👀 ${out.name}'s ranch`;
  $("sheetBody").innerHTML = `<button class="soft" data-ranch-panel="visit">← All ranches</button>` +
    `<p class="say" style="margin-top:8px">Day ${out.day} · 📖 ${out.found} of ${out.of} found${out.title ? ` · <b>${esc(out.title)}</b>` : ""}</p>` +
    `<div class="visit-field"><canvas id="visitCanvas" aria-label="${esc(out.name)}'s ranch"></canvas></div>` +
    `<h3>🧍 ${esc(out.name)}'s code</h3><p class="say">💡 <b>Copy an idea:</b> read it. Then type your own.</p>` +
    `<pre class="read-code">${esc(out.code || "(nothing yet)")}</pre>` +
    (out.rules_code && out.rules_code.trim() ? `<h3>🐾 Their creature rules</h3><pre class="read-code">${esc(out.rules_code)}</pre>` : "");
  $("sheetBody").scrollTop = 0;
  visitScene = {w: out.w, h: out.h, cells: out.cells, pets: out.pets, yard: out.yard, kinds, palPic: palPicture(out.pal),
                pal: {x: 0, y: 0, px: 0, py: 0}, fx: [], small: true};
}
function wordsSheet() {
  const row = w => {
    const cls = w.who === "creature" ? "creature" : "";
    return `<div class="word ${w.open ? "" : "locked"}"><button class="${cls}" data-ranch-word="${esc(w.word)}" ${w.open ? "" : "disabled"} title="${w.open ? "Put it in your code" : "Not open yet"}">${esc(w.example)}</button>` +
      `<span>${w.open ? fmt(w.say) : `🔒 ${fmt(w.locked)}`}</span></div>`;
  };
  const pal = S.words.filter(w => w.who === "pal"), critter = S.words.filter(w => w.who !== "pal");
  return ["❓ Words your pal knows", `<p class="say">Press a word to put it in your code. Grey words open when you finish more chapters in 💻 Code.</p>` +
    `<h3>🧍 Words for your pal</h3><div class="words">${pal.map(row).join("")}</div>` +
    `<h3>🐾 Words for creature rules</h3><div class="words">${critter.map(row).join("")}</div>`];
}
function useWord(word) {
  const w = S.words.find(x => x.word === word);
  if (!w || !w.open) return;
  closeSheet();
  if (w.who === "tab") { switchTab("rules"); return; }
  if (w.who === "creature") {
    switchTab("rules");
    if (!S.rules_open) return;
  } else switchTab("pal");
  insertWord(w.example);
}
async function buy(kind, what) {
  if (kind === "thing") {
    const t = S.shop.things.find(x => x.key === what);
    closeSheet();
    placing = {key: what, icon: t.icon, name: t.name};
    scene.placing = true;
    $("field").classList.add("placing");
    $("placeSay").textContent = `Tap a grass square for your ${t.icon} ${t.name}.`;
    $("placeBar").hidden = false;
    return;
  }
  const out = await post("/pixel/ranch/buy", {id: me, kind, what}).catch(() => null);
  if (!out) return;
  if (out.error) { toast("🛒", "Not yet", out.error); }
  else { SFX.play("coin"); toast("🛒", `You got: ${out.bought}!`, ""); }
  if (out.view) take(out.view);
}
function closePlacing() {
  placing = null;
  if (scene) scene.placing = false;
  $("field").classList.remove("placing");
  $("placeBar").hidden = true;
}
async function place(x, y) {
  const what = placing.key;
  const out = await post("/pixel/ranch/buy", {id: me, kind: "thing", what, x, y}).catch(() => null);
  if (!out) return;
  if (out.error) { toast("🛒", "Not there", out.error); return; }
  closePlacing();
  SFX.play("coin");
  toast("🛒", `Your ${out.bought} is on the ranch!`, "");
  if (out.view) take(out.view);
  pops[`${x},${y}`] = performance.now();
}
async function sell(what) {
  const out = await post("/pixel/ranch/sell", {id: me, what}).catch(() => null);
  if (!out) return;
  if (out.error) toast("🎒", "Not sold", out.error);
  else { SFX.play("coin"); toast("🎒", `Sold: 🍀 +${out.pay}`, ""); }
  if (out.view) take(out.view);
}

// ---- Tapping the ranch: name a creature, or put a thing down ---------------------------------
let fieldLayout = null;
function tapField(e) {
  if (!scene || !fieldLayout || play || night) return;
  const r = $("ranch").getBoundingClientRect(), L = fieldLayout;
  const x = Math.floor((e.clientX - r.left - L.ox) / L.c), y = Math.floor((e.clientY - r.top - L.oy) / L.c);
  if (x < 0 || y < 0 || x >= scene.w || y >= scene.h) return;
  const pet = Object.values(scene.pets).find(p => p.x === x && p.y === y), cell = cellAt(x, y) || ["grass"];
  if (placing) {
    if (pet || cell[0] !== "grass") { caption("Pick an empty grass square: no creature, egg or rock on it.", true, 2600); return; }
    place(x, y); return;
  }
  SFX.wake();
  if (pet) { petSheet(pet); return; }
  if (cell[0] === "egg") caption(cell[1] === "sparkly" ? "✨ A sparkly egg! Stand on it and write  hatch() . It needs a 💎 gem." : "🥚 An egg! Stand on it and write  hatch()", false, 3200);
  else if (cell[0] === "rock") caption(`🪨 Rock: ${plural(cell[1] || 1, "hit")} to break it. Stand next to it and  dig()  that way.`, false, 3200);
  else if (cell[0] === "feeder") caption("🥣 A feeder. A creature next to it can  eat()  in its own rule.", false, 3200);
  else if (cell[0] === "bowl") caption("💧 A water bowl. A creature next to it can  splash()  in its own rule.", false, 3200);
  else caption(`Grass. This square is x ${x}, y ${y}.`, false, 2200);
}
function petSheet(pet) {
  sheetName = "pet";
  document.querySelectorAll(".panel-buttons [data-ranch-panel]").forEach(b => b.classList.remove("on"));
  const needs = [pet.hungry && "🥕 hungry", pet.dirty && "💧 dirty", pet.bored && "🎾 bored"].filter(Boolean);
  const full = S.pets.find(p => String(p.id) === String(pet.id)) || pet;
  $("sheetTitle").textContent = `🏷️ ${pet.name || kindName(pet.kind)}`;
  $("sheetBody").innerHTML = `<div class="pet-card"><div class="e" aria-hidden="true">${pet.emoji || "🐾"}</div>` +
    `<div class="facts"><span>${pet.gold ? "⭐ Golden " : ""}${esc(kindName(pet.kind))}</span><span>❤️ ${pet.hearts || 0}</span>` +
    `<span>${needs.length ? `Needs: ${needs.join(", ")}` : "😊 Happy"}</span>${pet.gift ? `<span>🎁 a gift: 🍀 ${full.gift_pay || ""}</span>` : ""}</div>` +
    `<form class="name-form" id="nameForm"><input id="nameBox" maxlength="${S.name_max}" value="${esc(pet.name || "")}" aria-label="A name for this creature" autocomplete="off">` +
    `<button class="go" type="submit">🏷️ Name it</button></form><div class="msg" id="nameMsg">Type a name (up to ${S.name_max} letters), then press 🏷️ Name it.</div></div>`;
  $("sheet").hidden = false;
  $("nameForm").onsubmit = async ev => {
    ev.preventDefault();
    const out = await post("/pixel/ranch/name", {id: me, pet: String(pet.id), name: $("nameBox").value.trim()}).catch(() => null);
    if (!out) return;
    const kept = out.name || kindName(pet.kind);
    for (const p of [scene.pets[pet.id], S.pets.find(p => String(p.id) === String(pet.id))]) if (p) p.name = kept;
    $("nameBox").value = kept;
    $("sheetTitle").textContent = `🏷️ ${kept}`;
    $("nameMsg").textContent = out.error ? `${out.error} It keeps the name ${kept}.` : `✅ Now it's called ${kept}!`;
    if (!out.error) SFX.play("coin");
  };
  setTimeout(() => $("nameBox") && $("nameBox").focus({preventScroll: true}), 50);
}

// ---- The loop that draws --------------------------------------------------------------------------
let lazy = 0;
function loop(now) {
  requestAnimationFrame(loop);
  if (document.hidden || !scene) return;
  if (play) stepPlay(now);
  if (night) stepNight(now);
  scene.fx = scene.fx.filter(f => now - f.t0 < f.life);
  if (said && now > said.until) said = null;
  scene.said = said && said.text;
  if (captionUntil && now > captionUntil && !play) caption("");
  const moving = play || night || scene.fx.length || said || Object.values(pops).some(t => now - t < 500);
  if (!moving && calm() && ++lazy % 6) return;
  if (!moving && ++lazy % 3) return;
  fieldLayout = drawRanch($("ranch"), scene, now);
  if (visitScene && $("visitCanvas")) drawRanch($("visitCanvas"), visitScene, now);
}

// ---- Starting ------------------------------------------------------------------------------------
function gate(text) {
  $("app").hidden = true;
  $("gate").hidden = false;
  $("gateSay").innerHTML = fmt(text);
}
async function start() {
  if (!me) { gate("Open Pixel Pals first, then come back to the 🐾 Ranch."); return; }
  let state;
  try { state = await get("/pixel/ranch/state?id=" + encodeURIComponent(me)); }
  catch (_) { gate("The ranch didn't load. Check the computer is online, then reload the page."); return; }
  if (!state || state.you === null) { gate("Open Pixel Pals first, then come back to the 🐾 Ranch."); return; }
  if (!state.open) { gate(state.error || "The 🐾 Ranch isn't open yet."); return; }
  document.body.classList.toggle("calm", calm());
  S = state;
  // The code comes back: what was typed since the last day (kept on this computer), or what ran last.
  let saved = null;
  try { saved = JSON.parse(recall(`ranchCode:${me}`) || "null"); } catch (_) {}
  const local = saved && saved.day === state.day;
  codes.pal = local ? saved.pal || "" : state.code || "";
  codes.rules = local ? saved.rules || "" : state.rules_code || "";
  $("gate").hidden = true; $("app").hidden = false;
  take(state);
  renderTab();
  note("", state.day ? `☀️ Day ${state.day + 1} on your ranch` : "👋 Welcome to your ranch!",
       [state.day ? `<p>Press ▶ Run the day to run your code again.</p>` : `<p>Type the code from the yellow card into the box, then press <b>▶ Run the day</b>.</p>`]);
  requestAnimationFrame(loop);
  setInterval(checkForNews, 30000);
}
// Every half minute (when nothing plays): words opened by new chapters, the class goal, new friends.
async function checkForNews() {
  if (busy || play || night || document.hidden || !S) return;
  const state = await get("/pixel/ranch/state?id=" + encodeURIComponent(me)).catch(() => null);
  if (!state || busy || play || night) return;
  if (!state.open) { gate(state.error); return; }
  const was = new Set(S.words.filter(w => w.open).map(w => w.word));
  const fresh = state.words.filter(w => w.open && !was.has(w.word));
  take(state);
  if (fresh.length) toast("🔓", "New words for your pal!", fresh.map(w => `  ${w.example}  `).join(" ") + " Press ❓ Words to see them.");
}

// ---- Buttons and keys ----------------------------------------------------------------------------
document.addEventListener("click", e => {
  const t = e.target.closest("button");
  if (!t) return;
  if (t.dataset.ranchPanel) { SFX.play("click"); openSheet(t.dataset.ranchPanel); return; }
  if (t.dataset.ranchTab) { switchTab(t.dataset.ranchTab); return; }
  if (t.dataset.ranchBuy) { buy(t.dataset.ranchBuy, t.dataset.ranchWhat); return; }
  if (t.dataset.ranchSell) { sell(t.dataset.ranchSell); return; }
  if (t.dataset.ranchVisit) { openVisit(t.dataset.ranchVisit); return; }
  if (t.dataset.ranchWord) { useWord(t.dataset.ranchWord); return; }
});
$("sheetClose").addEventListener("click", closeSheet);
$("runButton").addEventListener("click", pressRun);
$("speedButton").addEventListener("click", () => { speed = speed === "slow" ? "fast" : "slow"; store("ranchSpeed", speed); if (play) play.ms = stepMs(play.out.steps.length); renderTop(); });
$("placeCancel").addEventListener("click", closePlacing);
$("foundOk").addEventListener("click", () => { $("found").hidden = true; showFound(); });
$("ranch").addEventListener("click", tapField);
editor.addEventListener("input", typed);
editor.addEventListener("keydown", codeKey);
editor.addEventListener("scroll", updateEditor);
document.addEventListener("keydown", e => {
  if (e.key !== "Escape") return;
  if (!$("found").hidden) { $("found").hidden = true; showFound(); }
  else if (!$("sheet").hidden) closeSheet();
  else if (placing) closePlacing();
});
addEventListener("resize", () => { lazy = 0; });
addEventListener("storage", e => { if (e.key === "pixelCalm") document.body.classList.toggle("calm", calm()); });

// For the projector and tests: the drawing functions, and what the page holds now.
window.RanchPage = {drawRanch, palPicture, sceneFrom, state: () => S, layout: () => fieldLayout, busy: () => busy || !!play || !!night, codes: () => Object.assign({}, codes, {[tab]: editor.value}), tab: () => tab};
start();
})();
