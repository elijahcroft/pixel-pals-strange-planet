// Pixel Pals: 🐾 Pets. Tap an egg to warm it up and it hatches into a pet that follows your
// pal around the Hang out. Anyone can click a pet to pat it. Names are picked, not typed.
// The server side is server.py room_pet; the pictures are PalStage.PET_ART.
"use strict";

let petNaming = -1;           // which pet's name list is open
let petHats = false;          // the hat list for the pet that's out
let petCollars = false;       // the collar list
let petShopOpen = false;      // the egg shelf
let petBusy = false;          // a tap on its way, so a fast double tap doesn't count twice
// 🎓 Pet school (pixel_petschool.py): the code box for the pet that's out. What's typed survives the pane being rebuilt.
let petSchool = null;         // {code, chips, name} while the box is open
let schoolDraft = null, schoolCaret = null, schoolMsg = "";
const PET_TRICKS = [["fetch", "🎾", "Fetch"], ["hop", "🦘", "Hop"], ["spin", "🌀", "Spin"], ["love", "💕", "Hug"], ["nap", "💤", "Nap"]];
let petSelling = false;       // 🛒 the price list for the pet that's out
let petTradePick = false;     // 🤝 picking a friend to trade with
let petInside = "";           // 🔍 the egg whose "What's inside?" list is open
let tradeSeen = "";           // the trade as last drawn, so a poll that changes nothing doesn't rebuild
const PET_PRICES = [10, 25, 50, 100, 200, 500];
// 💎 How rare each pet is: server pixel.py PET_RARITIES, [key, name, colour, weight].
const rarityOf = kind => (petKinds()[kind] || {}).rarity || "common";
const rarityName = r => ((S.hang.pet_rarities || []).find(x => x[0] === r) || [r, r])[1];
const rarityTag = kind => { const r = rarityOf(kind); return `<i class="rar-tag rar-${r}">${r === "mythic" ? "🌈 " : ""}${esc(rarityName(r))}</i>`; };

// 💡 Neon pets (3 of a kind melted into one): a glow on every card, and a word before the name.
const glowAttr = p => p.glow ? ` data-glow="${p.glow}"` : "";
const neonWord = p => p.glow ? (p.glow > 1 ? "🌟 Mega Neon " : "💡 Neon ") : "";
// 🐘 A pet's size, if it isn't the normal one: "🐘 Huge ", for in front of its name.
const sizeWord = p => { const z = p.size && (S.hang.pet_sizes || []).find(x => x[0] === p.size); return z ? z[1] + " " : ""; };
const petKinds = () => S.hang.pet_kinds || {};
const eggKinds = () => S.hang.egg_kinds || {};
const myPets = () => S.hang.pets || [];
const myEggs = () => S.hang.eggs || [];
const petName = kind => (petKinds()[kind] || {name: kind}).name;
function petTake(out) {
  if (!out) return;
  if (out.owners) S.hang.pet_owners = out.owners;
  if (out.pets) S.hang.pets = out.pets;
  if (out.eggs) S.hang.eggs = out.eggs;
  if (out.out !== undefined) S.hang.pet_out = out.out;
  if (out.today) S.hang.today = out.today;
  if (out.berries !== undefined) S.hang.berries = out.berries;
  if (out.riding !== undefined) S.hang.riding = out.riding;
  if (out.luck) S.hang.luck = out.luck;
  if (out.pages) S.hang.pages = out.pages;
  if (out.collars) S.hang.collars = out.collars;
  if (out.coins !== undefined) { S.hang.coins = out.coins; coinsSeen = out.coins; paintCoins(); }
}
/** Draws a pet (or its dark shape, for one not found yet) into a canvas. */
function petPictureInto(cv, kind, zoom = 3, shadow = false, shiny = false) {
  const img = PalStage.petPicture(kind, 1, shiny);
  if (!img) return;
  cv.width = img.width * zoom; cv.height = img.height * zoom;
  const g = cv.getContext("2d");
  g.imageSmoothingEnabled = false;
  g.drawImage(img, 0, 0, cv.width, cv.height);
  if (shadow) { g.globalCompositeOperation = "source-in"; g.fillStyle = "#b9b2c9"; g.fillRect(0, 0, cv.width, cv.height); }
}
// An egg, drawn here so it can wobble and crack as it warms up.
const EGG_INK = {egg: ["#fff7e6", "#f0dcb4"], spotty: ["#e8f6ff", "#7ab8ff"], golden: ["#ffe58a", "#f2b630"], snow: ["#f4fbff", "#9fd8ee"], holiday: ["#e8294f", "#4fc46a"], frost: ["#e6f6ff", "#8fd8f0"], legend: ["#6a4fd0", "#ffd93b"]};
function eggPictureInto(cv, egg, warm, zoom = 4) {
  const rows = ["....kkkk....", "...kwwwwk...", "..kwwwwwwk..", ".kwwswwwwwk.", ".kwwwwwwswk.", "kwwwwwwwwwwk",
                "kwswwwwwwwwk", "kwwwwwswwwwk", "kwwwwwwwwswk", ".kwwswwwwwk.", "..kwwwwwwk..", "...kkkkkk..."];
  const [w, s] = EGG_INK[egg] || EGG_INK.egg, ink = {k: "#1b1530", w, s: egg === "egg" ? w : s};
  const crack = [[3, 5], [4, 6], [5, 5], [6, 6], [7, 7], [6, 4], [5, 3], [8, 6]].slice(0, Math.max(0, warm * 2 - 2));
  cv.width = 12 * zoom; cv.height = 12 * zoom;
  const g = cv.getContext("2d");
  rows.forEach((row, y) => Array.from(row).forEach((ch, x) => {
    if (ch === ".") return;
    g.fillStyle = crack.some(([cy, cx]) => cy === y && cx === x) ? "#1b1530" : ink[ch];
    g.fillRect(x * zoom, y * zoom, zoom, zoom);
  }));
}

function schoolKeep() {
  const t = $("schoolCode");
  if (!t) return;
  schoolDraft = t.value;
  schoolCaret = document.activeElement === t ? [t.selectionStart, t.selectionEnd] : null;
}
function schoolHtml(pet) {
  const code = schoolDraft !== null ? schoolDraft : petSchool.code;
  return `<div class="school-head"><canvas data-petpic="${esc(pet.kind)}" data-zoom="2"${pet.shiny ? ' data-shiny="1"' : ""}></canvas><b>🎓 Teach ${esc(pet.name)} a routine</b></div>
    <div class="card-box school-box">
      <textarea id="schoolCode" rows="4" spellcheck="false" autocapitalize="off" aria-label="${esc(pet.name)}'s routine">${esc(code)}</textarea>
      <button class="wide school-run" data-school-run="1"><span>▶</span>Show me, ${esc(pet.name)}!</button>
      <p id="schoolMsg" class="me-note" role="status">${schoolMsg || `Each line is one trick. ${esc(pet.name)} does it for everyone here.`}</p>
      <div class="school-chips">${petSchool.chips.map(c => `<button class="chip" data-school-chip="${esc(c)}">${esc(c)}</button>`).join("")}</div>
      ${petSchool.class_example ? `<button class="wide" data-school-class="1"><span>🐣</span>Make it a class, like in My Own Kind of Thing</button>` : ""}
      <p class="me-note">💡 Try a loop: <code>for i in range(3):</code> then push the trick in under it. Up to 8 tricks.</p>
    </div>
    <button class="wide" data-school-close="1"><span>✔</span>Done</button>`;
}
function schoolBack() {
  const t = $("schoolCode");
  if (!t || !schoolCaret) return;
  t.focus({preventScroll: true});
  t.setSelectionRange(...schoolCaret);
}
async function schoolOpen() {
  const out = await tap("pet", {do: "school"});
  if (!out || !out.ok) { if (out && out.error) tipFor(out.error, 4000); return; }
  petSchool = {code: out.code, chips: out.chips, class_example: out.class_example};
  schoolDraft = schoolCaret = null; schoolMsg = "";
  PalStage.SFX.play("click");
  buildRoomButtons();
  $("roomButtons").scrollTop = 0;
}
async function schoolRun() {
  const t = $("schoolCode");
  if (!t) return;
  const code = t.value, out = await tap("pet", {do: "school", code});
  if (!out) { schoolMsg = "Couldn't reach the game. Try again."; }
  else if (out.error) schoolMsg = esc(out.error);
  else if (!out.ran) {
    schoolMsg = `🐞 ${esc(out.message)}${out.bug ? `<br><i class="bug-wiggle">${out.bug.emoji}</i> A <b>${esc(out.bug.name)}</b>! Fix it to catch it for your 🫙 jar.` : ""}`;
    PalStage.SFX.play("nope");
  } else {
    petTake(out);
    petSchool.code = code; schoolDraft = null;
    schoolMsg = esc(out.message) + (out.paid ? ` +${out.paid} 🪙` : "");
    if (out.bug) { schoolMsg = `${out.bug.emoji} You caught a <b>${esc(out.bug.name)}</b>! ` + schoolMsg; if (S.bugs) S.bugs[out.bug.key] = out.bug.count; }
    if (out.badges && out.badges.length) showRewards({badges: out.badges});
    PalStage.SFX.play("pop");
  }
  schoolKeep();
  buildRoomButtons();
}
function buildPetPane(box) {
  if (!S.hang.pet_kinds) { box.innerHTML = `<p class="me-note">Reload the page to see your 🐾 Pets.</p>`; return; }
  const pets = myPets(), eggs = myEggs(), need = S.hang.pet_warm || 5;
  let html = "";
  if (petSchool && pets[S.hang.pet_out]) {
    schoolKeep();
    box.innerHTML = schoolHtml(pets[S.hang.pet_out]);
    paintPetPictures(box);
    schoolBack();
    return;
  }
  petSchool = null;
  if (petInside && eggKinds()[petInside]) { box.innerHTML = eggInsideHtml(petInside); paintPetPictures(box); return; }
  const trade = S.hang.trade;
  if (trade || petTradePick) { box.innerHTML = tradeHtml(trade); paintPetPictures(box); return; }
  if (eggs.length) {
    html += `<h4>🥚 Your eggs: tap one to warm it up!</h4>`;
    html += eggs.map((e, i) => `<button class="pet-egg" data-pet-warm="${i}"><canvas data-eggpic="${i}"></canvas>` +
      `${esc((eggKinds()[e.egg] || {}).name || "Egg")}<small>${"🔥".repeat(e.warm)}${"·".repeat(Math.max(0, need - e.warm))} ${need - e.warm} more ${need - e.warm === 1 ? "tap" : "taps"}</small></button>`).join("");
  }
  const outI = S.hang.pet_out;
  if (petNaming >= 0 && pets[petNaming]) {
    const pet = pets[petNaming];
    html = `<div class="mk-card"><canvas data-petpic="${esc(pet.kind)}" data-zoom="4"></canvas><p><b>Pick a name for your ${esc(petName(pet.kind).toLowerCase())}</b><br><small>Now: ${esc(pet.name)}</small></p></div>
      <div class="mk-chips">` + [petName(pet.kind), ...(S.hang.pet_names || [])].map(n =>
        `<button data-pet-name="${esc(n)}" aria-pressed="${n === pet.name}">${esc(n)}</button>`).join("") +
      `</div><button class="wide" data-pet-naming="-1"><span>✔</span>Done</button>`;
    box.innerHTML = html;
    paintPetPictures(box);
    return;
  }
  if (petCollars && pets[outI]) {
    const pet = pets[outI], kinds = S.hang.collar_kinds || {}, have = S.hang.collars || [];
    html = `<div class="mk-card"><canvas data-petpic="${esc(pet.kind)}" data-zoom="4"></canvas><p><b>A collar for ${esc(pet.name)}</b><br><small>Buy one once, then any pet can wear it.</small></p></div>` +
      `<button data-pet-collar="" aria-pressed="${!pet.collar}"><span>🚫</span>No collar</button>` +
      Object.entries(kinds).map(([k, c]) => `<button data-pet-collar="${k}" aria-pressed="${pet.collar === k}"${have.includes(k) || S.hang.coins >= c.price ? "" : ' aria-disabled="true" class="dear"'}>` +
        `<span class="collar-swatch collar-${k}"></span>${c.legend ? "👑 " : ""}${esc(c.name)}<small>${pet.collar === k ? "✅ On" : have.includes(k) ? "Yours" : `🪙 ${c.price}`}</small></button>`).join("") +
      `<button class="wide" data-pet-collars="0"><span>✔</span>Done</button>`;
    box.innerHTML = html;
    paintPetPictures(box);
    return;
  }
  if (petSelling && pets[outI]) { box.innerHTML = petSellHtml(pets[outI], outI); paintPetPictures(box); return; }
  if (petHats && pets[outI]) {
    const pet = pets[outI], hats = (S.hang.gifts || []).filter(k => (S.hang.catalog[k] || {}).slot === "hat");
    html = `<div class="mk-card"><canvas data-petpic="${esc(pet.kind)}" data-zoom="4"></canvas><p><b>Pick a hat for ${esc(pet.name)}</b><br><small>Any hat you have!</small></p></div>` +
      `<button data-pet-hat="" aria-pressed="${!pet.hat}"><span>🚫</span>No hat</button>` +
      hats.map(k => `<button data-pet-hat="${esc(k)}" aria-pressed="${pet.hat === k}"><canvas data-pic="${esc(k)}"></canvas>${esc(S.hang.catalog[k].name)}</button>`).join("") +
      petDressHtml(pet) +
      (hats.length ? "" : `<p class="me-note">No hats yet! Finish a mission to open a gift box, or buy one in 🛍️ Shop.</p>`) +
      `<button class="wide" data-pet-hats="0"><span>✔</span>Done</button>`;
    box.innerHTML = html;
    paintPetPictures(box);
    box.querySelectorAll("[data-pic]").forEach(cv => wearInto(cv, cv.dataset.pic, 2));
    return;
  }
  if (pets[outI]) html = Quest.growHtml(pets[outI], outI) + html;
  html += boltCardHtml() + `<h4>🐾 Your pets: ${pets.length}</h4>` + petLuckHtml();
  if (!pets.length) html += `<p class="me-note">${eggs.length ? "Tap your egg above! Something is inside… 👀" : "Get an egg below and hatch a pet!"}</p>`;
  else {
    html += `<p class="me-note">Your pet follows you around. Friends can click it to pat it! 💕</p>`;
    html += pets.map((pet, i) => `<button class="pet-card rar-${rarityOf(pet.kind)}" data-pet-out="${i}" aria-pressed="${i === outI}"><canvas data-petpic="${esc(pet.kind)}"${pet.shiny ? ' data-shiny="1"' : ""}${glowAttr(pet)}></canvas>` +
      `${pet.first ? "🥇 " : ""}${pet.shiny ? "✨ " : ""}${pet.locked ? "🔒 " : ""}${pet.glow ? (pet.glow > 1 ? "🌟 " : "💡 ") : ""}${pet.size ? sizeWord(pet).split(" ")[0] + " " : ""}${esc(pet.name)}<small>${rarityTag(pet.kind)} ${i === outI ? "✅ With you" : pet.sale ? `🛒 🪙 ${pet.sale.price}` : "Take it out"}${pet.love ? ` · 💕${pet.love}` : ""}</small></button>`).join("");
    html += `<button class="wide trade-open" data-trade-pick="1"><span>🤝</span>Trade pets with a friend<small>Walk up close to them first</small></button>`;
    if (outI >= 0 && pets[outI]) html += petLoveHtml(pets[outI]) + `<h4>🎾 Play with ${esc(pets[outI].name)}</h4>` +
      `<button class="wide school-open" data-school-open="1"><span>🎓</span>Pet school: code a routine for ${esc(pets[outI].name)}<small>${pets[outI].routine ? "✅ It knows one! Friends see it when they pat it." : "Friends see it when they pat your pet"}</small></button>` +
      PET_TRICKS.map(([name, icon, word]) => `<button data-pet-trick="${name}"><span>${icon}</span>${word}</button>`).join("") +
      petSnacksHtml() +
      `<button data-pet-hats="1"><span>🎩</span>Hats and bows</button>` +
      `<button data-pet-collars="1"><span>🎀</span>Collars</button>` +
      `<button data-pet-naming="${outI}"><span>✏️</span>Give it a name</button>` +
      petNeonHtml(pets[outI], outI) +
      `<button data-pet-lock="${outI}" aria-pressed="${!!pets[outI].locked}"><span>${pets[outI].locked ? "🔒" : "🔓"}</span>${pets[outI].locked ? "Locked" : "Lock it"}<small>${pets[outI].locked ? "Can't be traded or sold. Tap to unlock" : "So it can't be traded or sold"}</small></button>` +
      `<button data-pet-selling="1"><span>🛒</span>${pets[outI].sale ? `On your stall: 🪙 ${pets[outI].sale.price}` : "Sell it at my stall"}</button>` +
      `<button data-pet-out="${outI}"><span>🏠</span>Leave it at home</button>`;
  }
  html += `<h4>🛒 Get an egg</h4>` + nextChapterEggHtml() + eggShopHtml();
  const kinds = Object.entries(petKinds()), plain = kinds.filter(([, p]) => p.rarity !== "mythic"), mythic = kinds.filter(([, p]) => p.rarity === "mythic");
  const slot = ([k, p]) => {
    const have = pets.some(x => x.kind === k), egg = eggKinds()[p.egg] || {name: "any egg"}, n = (S.hang.pet_owners || {})[k] || 0;
    return `<button class="pet-slot rar-${p.rarity}${have ? " got" : ""}" data-pet-book="${k}" title="${have ? esc(p.name) : p.odds ? `About 1 in ${p.odds} eggs` : `A ${esc(egg.name.toLowerCase())} might have this one`}"><canvas data-petpic="${k}" data-zoom="2"${have ? "" : " data-shadow=\"1\""}></canvas><small>${have ? esc(p.name) : "?"}</small><small class="owners">👥 ${n}</small></button>`;
  };
  const prize = S.hang.book_prize || {}, pages = S.hang.pages || [];
  html += `<h4>📖 Pet book: ${new Set(pets.filter(p => rarityOf(p.kind) !== "mythic").map(p => p.kind)).size} of ${plain.length}</h4>
    <p class="me-note">👥 is how many in your class have one. The fewer, the rarer!<br>🪙 Find every pet in one egg and win coins: ${Object.entries(prize).map(([egg, c]) =>
      `${pages.includes(egg) ? "✅" : "🥚"} ${esc(((eggKinds()[egg] || {}).name || egg).replace(/ egg$/i, ""))} ${c}`).join(" · ")}</p>
    <div class="pet-book">` + plain.map(slot).join("") + `</div>` +
    `<h4 class="mythic-head">🌈 Mythic pets: super rare!</h4><p class="me-note">Any egg might hatch one. Golden and Legend eggs are luckier. Or trade for one!</p>` +
    `<div class="pet-book">` + mythic.map(slot).join("") + `</div>`;
  box.innerHTML = html;
  paintPetPictures(box);
}
// 🔍 What's inside an egg: every pet it can give and the real chance of each for YOUR next hatch, worked
// out the same way as server.py pet_hatch (Mythics first, then a pet you haven't found, rarer ones less often).
function eggOdds(key) {
  const kinds = petKinds(), luck = S.hang.luck || {shiny: 0, mythic: 0}, have = new Set(myPets().map(p => p.kind));
  const eggLuck = (S.hang.egg_luck || {})[key] || 1, sureMythic = luck.mythic + 1 >= (S.hang.mythic_luck || 75);
  const mythic = Object.entries(kinds).filter(([, p]) => p.rarity === "mythic"), odds = {};
  let left = 1;
  if (sureMythic) {
    const pick = mythic.filter(([k]) => !have.has(k)).length ? mythic.filter(([k]) => !have.has(k)) : mythic;
    const total = pick.reduce((t, [, p]) => t + 1 / p.odds, 0);
    pick.forEach(([k, p]) => { odds[k] = 1 / p.odds / total; });
    left = 0;
  } else mythic.forEach(([k, p]) => { const c = Math.min(1, eggLuck / p.odds); odds[k] = left * c; left *= 1 - c; });
  const pool = Object.entries(kinds).filter(([, p]) => p.egg === key), pick = pool.filter(([k]) => !have.has(k)).length ? pool.filter(([k]) => !have.has(k)) : pool;
  const weight = r => ((S.hang.pet_rarities || []).find(x => x[0] === r) || [0, 0, 0, 1])[3];
  const total = pick.reduce((t, [, p]) => t + weight(p.rarity), 0);
  pool.forEach(([k, p]) => { odds[k] = pick.some(([q]) => q === k) && total ? left * weight(p.rarity) / total : 0; });
  return {odds, pool, mythic, sureMythic, sureShiny: luck.shiny + 1 >= (S.hang.shiny_luck || 20)};
}
const pct = x => x <= 0 ? "0%" : x >= .995 ? "100%" : x >= .095 ? Math.round(x * 100) + "%" : x >= .01 ? (x * 100).toFixed(1) + "%" : `1 in ${Math.round(1 / x)}`;
function eggInsideHtml(key) {
  const egg = eggKinds()[key], {odds, pool, mythic, sureMythic, sureShiny} = eggOdds(key), have = new Set(myPets().map(p => p.kind));
  const row = ([k, p]) => `<div class="inside-row rar-${p.rarity}${have.has(k) ? " got" : ""}"><canvas data-petpic="${k}" data-zoom="2"${have.has(k) ? "" : ' data-shadow="1"'}></canvas>` +
    `<span><b>${have.has(k) ? esc(p.name) : "???"}</b> ${rarityTag(k)}${have.has(k) ? " ✅" : ""}</span><b class="inside-pct">${pct(odds[k] || 0)}</b></div>`;
  const sizes = (S.hang.pet_sizes || []).map(([, name, , n]) => `${name} 1 in ${n}`).join(" · ");
  return `<h4>🔍 What's inside the ${esc(egg.name.toLowerCase())}?</h4>
    <p class="me-note">The real chances for <b>your</b> next one. Pets you haven't found come first, so they're likelier!</p>` +
    pool.map(row).join("") + `<h4 class="mythic-head">🌈 Any egg can be a Mythic${sureMythic ? ": your next one IS one! 🌈" : ""}</h4>` + mythic.map(row).join("") +
    `<p class="me-note">✨ Shiny: ${sureShiny ? "<b>100%, your luck is full!</b>" : `1 in ${S.hang.shiny_odds || 15}`}<br>🐘 Sizes: ${esc(sizes)}<br>🍀 Every mission you win makes your luck go up.</p>` +
    `<button class="wide" data-pet-inside=""><span>✔</span>Back</button>`;
}
// 🍀 The luck meters: every egg that isn't shiny (or a Mythic) brings the sure one closer.
function petLuckHtml() {
  const luck = S.hang.luck || {shiny: 0, mythic: 0}, sl = S.hang.shiny_luck || 20, ml = S.hang.mythic_luck || 75;
  return `<div class="pet-luck"><b>🍀 Your luck</b>
    <span>✨ Shiny luck: ${luck.shiny} of ${sl}</span><i class="goal-bar"><i style="width:${Math.round(100 * luck.shiny / sl)}%"></i></i>
    <span>🌈 Mythic luck: ${luck.mythic} of ${ml}</span><i class="goal-bar mythic"><i style="width:${Math.round(100 * luck.mythic / ml)}%"></i></i>
    <small>Every egg you hatch fills them. When one is full, your next egg is ✨ shiny or 🌈 Mythic for sure! Eggs come from coding.</small></div>`;
}
// 💡 Neon: 3 of the same pet melt into one that glows. Shows how many more are needed.
function petNeonHtml(pet, i) {
  const names = S.hang.neon_names || ["", "Neon", "Mega Neon"], need = S.hang.neon_fuse || 3, glow = pet.glow || 0;
  if (glow >= names.length - 1) return `<button disabled><span>🌟</span>${esc(pet.name)} is a Mega Neon!<small>The brightest a pet can glow</small></button>`;
  const free = myPets().filter(q => q !== pet && q.kind === pet.kind && (q.glow || 0) === glow && !q.locked && !q.sale).length + 1;
  const kind = petName(pet.kind).toLowerCase(), word = glow ? names[glow] + " " : "";
  return `<button data-pet-neon="${i}"${free >= need ? ' class="neon-ready"' : ""}><span>${glow ? "🌟" : "💡"}</span>Make it ${names[glow + 1]}<small>${free >= need ? `✅ Ready! ${need} ${word}${kind}s melt into one that glows` : `Needs ${need} ${word}${kind}s: you have ${free}`}</small></button>`;
}
// 🎀 What love won the pet (bow, sparkles, crown): each can come off and go back on.
function petDressHtml(pet) {
  const icons = {bow: "🎀", sparkle: "✨", crown: "👑"}, off = pet.off || [];
  return (S.hang.pet_steps || []).filter(([need]) => (pet.love || 0) >= need).map(([, key, words]) =>
    `<button data-pet-dress="${key}" aria-pressed="${!off.includes(key)}"><span>${icons[key] || "💕"}</span>${({bow: "Bow", sparkle: "Sparkles", crown: "Tiny crown"})[key] || esc(words)}<small>${off.includes(key) ? "Off: tap to put it back" : "✅ On: tap to take it off"}</small></button>`).join("");
}
// 💕 How much love the pet out has, and what it wins next.
function petLoveHtml(pet) {
  const love = pet.love || 0, steps = S.hang.pet_steps || [], next = steps.find(([need]) => love < need);
  const icons = {bow: "🎀", sparkle: "✨", crown: "👑"};
  const won = steps.filter(([need]) => love >= need).map(([, key]) => icons[key] || "").join(" ");
  const today = pet.love_day && pet.love_day[0] === S.hang.today ? pet.love_day[1] : 0;
  const full = today >= (S.hang.pet_love_day || 15);
  return `<div class="pet-love"><b>💕 ${esc(pet.name)}: ${love} love</b>${won ? ` <span>${won}</span>` : ""}` +
    (next ? `<i class="goal-bar"><i style="width:${Math.round(100 * love / next[0])}%"></i></i><small>${icons[next[1]]} ${esc(pet.name)} wins ${esc(next[2])} at ${next[0]} 💕. Pats from friends count too!</small>`
          : `<small>👑 ${esc(pet.name)} has won everything! So loved!</small>`) +
    (full ? `<small>😴 ${esc(pet.name)} is full of love for today. More tomorrow!</small>` : "") + `</div>`;
}
function petSnacksHtml() {
  const snacks = (S.hang.made || []).filter(t => t.kind === "snack");
  return snacks.slice(0, 3).map(t => `<button data-pet-snack="${esc(t.key)}"><canvas data-mkpic="${esc(t.key)}"></canvas>Feed it the ${esc(t.name.toLowerCase())}<small>+${3} 💕</small></button>`).join("");
}
// 💻 The next free egg from coding: the first chapter with an egg that isn't finished yet.
function nextChapterEggHtml() {
  const eggs = S.hang.chapter_eggs || {};
  const ch = (S.chapters || []).find(c => eggs[c.key] && c.levels.some(l => !l.stars[0]));
  if (!ch) return "";
  return `<p class="me-note">💻 A free ${esc((eggKinds()[eggs[ch.key]] || {name: "egg"}).name.toLowerCase())} when you finish the ${esc(ch.icon || "")} ${esc(ch.name)} missions!</p>`;
}
function eggShopHtml() {
  const have = new Set(myPets().map(p => p.kind));
  return Object.entries(eggKinds()).filter(([, egg]) => !egg.gift && (egg.season !== "winter" || (S.hang.winter && S.hang.winter.on))).map(([key, egg]) => {
    const inside = Object.entries(petKinds()).filter(([, p]) => p.egg === key), got = inside.filter(([k]) => have.has(k)).length;
    return `<button class="pet-buy${egg.legend ? " legend" : ""}" data-pet-buy="${key}" ${S.hang.coins < egg.price ? "aria-disabled=\"true\"" : ""}><canvas data-eggshop="${key}"></canvas>` +
      `${egg.season ? "❄️ " : egg.legend ? "👑 " : ""}${esc(egg.name)}<small>🪙 ${egg.price} · found ${got} of ${inside.length}${(S.hang.egg_luck || {})[key] > 1 ? ` · 🌈 ×${S.hang.egg_luck[key]} luck` : ""}</small></button>` +
      `<button class="egg-inside" data-pet-inside="${key}" aria-label="What's inside the ${esc(egg.name.toLowerCase())}?"><span>🔍</span>What's inside?</button>`;
  }).join("");
}
function paintPetPictures(box) {
  if (typeof mkPictureInto === "function") box.querySelectorAll("[data-mkpic]").forEach(cv => { const t = madeThing(cv.dataset.mkpic); if (t) mkPictureInto(cv, t.art, 30); });
  paintBotPictures(box);
  box.querySelectorAll("[data-petpic]").forEach(cv => { petPictureInto(cv, cv.dataset.petpic, +(cv.dataset.zoom || 3), !!cv.dataset.shadow, !!cv.dataset.shiny); if (cv.dataset.glow) cv.classList.add("neon-" + cv.dataset.glow); });
  box.querySelectorAll("[data-eggpic]").forEach(cv => { const e = myEggs()[+cv.dataset.eggpic]; if (e) eggPictureInto(cv, e.egg, e.warm); });
  box.querySelectorAll("[data-eggshop]").forEach(cv => eggPictureInto(cv, cv.dataset.eggshop, 0, 3));
}

// 🛒 A pet on my stall: pick a price (or type one), change it, or take it back.
function petSellHtml(pet, i) {
  const max = S.hang.pet_price_max || 2000, on = pet.sale;
  return `<div class="mk-card"><canvas data-petpic="${esc(pet.kind)}" data-zoom="4"${pet.shiny ? ' data-shiny="1"' : ""}></canvas><p><b>Sell ${pet.shiny ? "✨ " : ""}${esc(pet.name)}?</b><br>${rarityTag(pet.kind)}<br><small>${on ? `On your stall for 🪙 ${on.price}. A new price changes it.` : "It goes on your 🛒 stall on Market Street. A friend who buys it gets it, and you get the coins."}</small></p></div>` +
    (pet.locked ? `<p class="me-note">🔒 ${esc(pet.name)} is locked. Unlock it first.</p>` :
      `<div class="mk-chips">${PET_PRICES.map(n => `<button data-pet-price="${n}" aria-pressed="${!!on && on.price === n}">🪙 ${n}</button>`).join("")}</div>` +
      `<div class="mk-sign" style="grid-column: 1 / -1"><input id="petPriceBox" type="number" min="1" max="${max}" inputmode="numeric" placeholder="Your own price" value="${on ? on.price : ""}"><button data-pet-price="box">🛒 Sell</button></div>` +
      `<p class="me-note">🌈 How many in your class have a ${esc(petName(pet.kind).toLowerCase())}? ${(S.hang.pet_owners || {})[pet.kind] || 0}. Rare ones are worth more!</p>`) +
    (on ? `<button data-pet-unsell="${i}"><span>📦</span>Take it off my stall</button>` : "") +
    `<button class="wide" data-pet-selling="0"><span>✔</span>Done</button>`;
}
// 🤝 Trading: pick a friend close by, then both put pets (and coins) in and both press ✅.
function tradeFriends() {
  const st = roomStage && roomStage.state, me = st && (st.room || []).find(m => m.me);
  if (!me) return [];
  return st.room.filter(m => !m.me && Math.abs(m.x - me.x) <= (S.hang.trade_near || 120)).sort((a, b) => Math.abs(a.x - me.x) - Math.abs(b.x - me.x));
}
function tradePetsHtml(side, empty) {
  return side.pets.length || side.coins ? side.pets.map(p => `<span class="trade-pet rar-${p.rarity}"><canvas data-petpic="${esc(p.kind)}" data-zoom="2"${p.shiny ? ' data-shiny="1"' : ""}${glowAttr(p)}></canvas>${p.first ? "🥇" : ""}${p.shiny ? "✨" : ""}${neonWord(p)}${sizeWord(p)}${esc(p.name)}<small>${rarityTag(p.kind)}</small></span>`).join("") +
    (side.coins ? `<span class="trade-pet">🪙 ${side.coins}</span>` : "") : `<p class="me-note">${empty}</p>`;
}
function tradeHtml(t) {
  const stop = `<button class="wide" data-trade="stop"><span>✖</span>Stop the trade</button>`;
  if (!t) {
    const near = tradeFriends();
    return `<h4>🤝 Trade pets: who with?</h4>` + (near.length ? `<p class="me-note">Friends standing close to you. Tap one to ask them.</p>` +
      near.map(m => `<button data-trade-ask="${m.seat}"><span>🙋</span>${esc(m.name)}</button>`).join("")
      : `<p class="me-note">Nobody is close to you. Walk right up to a friend, then try again!</p>`) +
      `<button class="wide" data-trade-pick="0"><span>✔</span>Not now</button>`;
  }
  if (t.state === "ask") return t.asked
    ? `<h4>🤝 Asking ${esc(t.with)}…</h4><p class="me-note">Waiting for ${esc(t.with)} to say yes.</p>` + stop
    : `<h4>🤝 ${esc(t.with)} wants to trade pets with you!</h4><button class="wide mk-go" data-trade="yes"><span>✅</span>Let's trade</button><button class="wide" data-trade="no"><span>✖</span>No thanks</button>`;
  if (t.state === "done") {
    const got = t.got.map(g => g.coins ? `🪙 ${g.coins}` : `${g.shiny ? "✨ " : ""}${esc(g.name)}`).join(", ") || "nothing";
    return `<h4>🎉 You traded with ${esc(t.with)}!</h4><p class="me-note">You got: <b>${got}</b></p>` +
      `<div class="trade-box"><div><b>You got</b>${tradePetsHtml({pets: t.got.filter(g => !g.coins), coins: (t.got.find(g => g.coins) || {}).coins || 0}, "Nothing")}</div></div>` +
      `<button class="wide" data-trade-done="1"><span>🎉</span>Yay!</button>`;
  }
  const mine = t.mine.pets.map(p => p.id), most = S.hang.trade_pets || 3;
  return `<h4>🤝 Trading with ${esc(t.with)}</h4>
    <div class="trade-box"><div><b>You give</b>${tradePetsHtml(t.mine, "Tap your pets below")}</div>
      <div><b>${esc(t.with)} gives</b>${tradePetsHtml(t.theirs, "Nothing yet…")}</div></div>
    <p class="me-note">Tap a pet to put it in or take it out (up to ${most}). 🔒 locked pets stay home.</p>` +
    myPets().map(p => `<button class="pet-card rar-${rarityOf(p.kind)}" data-trade-pet="${esc(p.id)}" aria-pressed="${mine.includes(p.id)}"${p.locked || p.sale ? " disabled" : ""}><canvas data-petpic="${esc(p.kind)}" data-zoom="2"${p.shiny ? ' data-shiny="1"' : ""}${glowAttr(p)}></canvas>${p.locked ? "🔒 " : ""}${p.first ? "🥇 " : ""}${p.shiny ? "✨ " : ""}${neonWord(p)}${sizeWord(p)}${esc(p.name)}<small>${rarityTag(p.kind)}${p.sale ? " · 🛒 on your stall" : ""}</small></button>`).join("") +
    `<div class="trade-coins"><b>🪙 Coins you give: ${t.mine.coins}</b>${[-50, -10, 10, 50].map(n => `<button data-trade-coins="${n}">${n > 0 ? "+" : "−"}${Math.abs(n)}</button>`).join("")}</div>` +
    `<button class="wide mk-go" data-trade="ready" aria-pressed="${t.ready}"><span>✅</span>${t.ready ? "You're happy with it!" : "I'm happy with this trade"}</button>` +
    `<p class="me-note">${t.they_ready ? `✅ ${esc(t.with)} is happy with it.` : `⏳ Waiting for ${esc(t.with)} to press ✅.`} When you both press ✅, the pets swap. Any change takes the ✅ off, so you can look again.</p>` + stop;
}
async function tradeDo(action, data = {}) {
  const out = await tap("trade", Object.assign({action}, data));
  if (!out || out.error) { if (out && out.error && out.error !== "bad") { tipFor(out.error, 5000); PalStage.SFX.play("nope"); } return null; }
  petTake(out);
  if ("trade" in out) tradeState(out.trade, true);
  return out;
}
/** The trade from each poll (server trade_view). A friend asking brings 🐾 Pets up. */
function tradeState(t, mine) {
  const key = JSON.stringify(t || null);
  if (key === tradeSeen) return;
  const was = tradeSeen ? JSON.parse(tradeSeen) : null;
  tradeSeen = key;
  S.hang.trade = t || null;
  if (t) petTradePick = false;
  if (t && t.state === "ask" && !t.asked && (!was || was.id !== t.id)) {
    roomPane = "pets"; PalStage.SFX.play("ding");
    tipFor(`🤝 ${t.with} wants to trade pets with you!`, 6000);
    buildRoomButtons(); $("roomButtons").scrollTop = 0;
    return;
  }
  if (t && t.state === "done" && was && was.state !== "done") {
    PalStage.SFX.play("jackpot"); Joy.party(160);
    tap("pet", {do: "list"}).then(out => { petTake(out); if (roomPane === "pets") buildRoomButtons(); });
  }
  if (t && t.state === "open" && was && was.state === "ask" && was.asked) { roomPane = "pets"; PalStage.SFX.play("yay"); tipFor(`🤝 ${t.with} said yes! Put your pets in.`, 5000); }
  if (!t && was && was.state !== "done" && !mine) tipFor("🤝 The trade stopped.", 4000);
  if (roomPane === "pets") buildRoomButtons();
}
async function petWarm(i, el) {
  if (petBusy) return;
  petBusy = true;
  // Each tap shakes the egg harder and rings a higher note, and sparks fly off it.
  const warm = (myEggs()[i] || {}).warm || 0, box = el.getBoundingClientRect();
  el.style.setProperty("--shake", 1 + warm * .3);
  if (!document.body.classList.contains("calm")) { el.classList.remove("wobble"); void el.offsetWidth; el.classList.add("wobble"); }
  PalStage.SFX.play("boing");
  const out = await tap("pet", {do: "warm", egg: i});
  petBusy = false;
  if (!out || out.error) { if (out && out.error && out.error.length > 8) tipFor(out.error); return; }
  PalStage.SFX.plink(3 + warm * 2);
  Joy.party(out.hatched ? 90 : 6 + warm * 5, {x: box.left + box.width / 2, y: box.top + box.height / 3});
  petTake(out);
  if (out.hatched) {
    petNaming = -1;
    hatchShow(out.hatched, out.hatched.egg);
  }
  buildRoomButtons();
}
// 🥚 The big hatch: the egg glows up through the rarities one step at a time, as far as the pet really
// is (never further), then cracks open. A shiny gets one more "…wait!" beat. A tap skips to the end.
const RAR_ORDER = ["common", "uncommon", "rare", "epic", "legendary", "mythic"];
const RAR_COLOUR = {common: "#cfc8e6", uncommon: "#4fc46a", rare: "#5ab8ff", epic: "#c46bff", legendary: "#ffb547", mythic: "#ff5fa8"};
const RAR_SHOUT = {common: "Cute!", uncommon: "Uncommon!", rare: "RARE!", epic: "EPIC!!", legendary: "LEGENDARY!!!", mythic: "🌈 MYTHIC!!! 🌈"};
let hatchTimers = [];
function hatchShow(h, eggKind) {
  let el = $("hatchShow");
  if (!el) { el = document.createElement("div"); el.id = "hatchShow"; document.body.appendChild(el); }
  hatchTimers.forEach(clearTimeout); hatchTimers = [];
  const rar = h.rarity || rarityOf(h.kind), top = RAR_ORDER.indexOf(rar), i = myPets().length - 1;
  const steps = RAR_ORDER.slice(0, top + 1), calm = PalStage.calm;
  el.className = "hs-wait"; el.hidden = false;
  el.style.setProperty("--rar", RAR_COLOUR.common);
  el.innerHTML = `<div class="hs-rays"></div><div class="hs-glow"></div>
    <canvas class="hs-egg" id="hsEgg"></canvas><canvas class="hs-pet" id="hsPet" hidden></canvas>
    <div class="hs-shout" id="hsShout">Something is hatching…</div>
    <div class="hs-end" id="hsEnd" hidden></div><small class="hs-skip">Tap to skip</small>`;
  eggPictureInto($("hsEgg"), eggKind || h.egg || "egg", 4, 12);
  let done = false;
  const later = (ms, fn) => hatchTimers.push(setTimeout(fn, calm ? 0 : ms));
  const tier = n => {        // one step up: a new colour, a higher note, a harder shake
    const r = steps[n];
    el.style.setProperty("--rar", RAR_COLOUR[r]);
    el.style.setProperty("--shake", 1 + n * .5);
    el.className = "hs-wait hs-" + r;
    const s = $("hsShout"); s.textContent = n ? RAR_SHOUT[r].replace(/!+$/, "…?") : "Something is hatching…";
    s.classList.remove("hs-bump"); void s.offsetWidth; s.classList.add("hs-bump");
    PalStage.SFX.plink(3 + n * 2);
  };
  const open = () => {
    if (done) return;
    done = true;
    hatchTimers.forEach(clearTimeout); hatchTimers = [];
    el.className = "hs-open hs-" + rar + (h.shiny ? " hs-shiny" : "") + ((h.glow || 0) ? " hs-neon" : "");
    el.style.setProperty("--rar", RAR_COLOUR[rar]);
    $("hsEgg").hidden = true;
    const pic = $("hsPet"); pic.hidden = false;
    petPictureInto(pic, h.kind, 9, false, false);
    $("hsShout").textContent = RAR_SHOUT[rar];
    PalStage.SFX.play("crack");
    setTimeout(() => { PalStage.SFX.play(rar === "mythic" ? "jackpot" : top >= 3 ? "levelup" : "fanfare"); }, calm ? 0 : 180);
    Joy.party([60, 90, 140, 200, 300, 450][top]);
    const end = $("hsEnd"), luck = S.hang.luck || {}, sl = S.hang.shiny_luck || 20, ml = S.hang.mythic_luck || 75;
    const pages = (h.pages || []).map(pg => `<p class="hs-page">📖 You found every pet in the ${esc(pg.name.toLowerCase())}! <b>+${pg.coins} 🪙</b></p>`).join("");
    const kind = petKinds()[h.kind] || {};
    end.innerHTML = `<h3>${h.new ? '<i class="hs-new">NEW!</i> ' : ""}<span id="hsShinyWord"></span>${esc(petName(h.kind))}</h3>
      <p>${rarityTag(h.kind)} ${rar === "mythic" ? `About 1 in ${kind.odds || 100} eggs hatches one!` : rar === "legendary" ? "One of the rarest pets there is!" : rar === "epic" ? "Not many people have one of these!" : h.new ? "A new one for your 📖 Pet book!" : ""}
      ${h.first ? "" : (S.hang.pet_owners || {})[h.kind] <= 1 ? "<br><b>Nobody else in your class has one!</b>" : ""}</p>${h.first ? `<p class="hs-first">🥇 FIRST IN YOUR CLASS to find one! It wears a gold ribbon forever.</p>` : ""}${pages}
      <p class="hs-luck">🍀 ${h.shiny ? "Shiny luck used up! It starts again." : `Shiny luck ${luck.shiny || 0} of ${sl}: when it's full your next egg is ✨ shiny for sure!`}<br>
      🌈 ${h.mythic ? "Mythic luck used up! It starts again." : `Mythic luck ${luck.mythic || 0} of ${ml}.`}</p>
      <div class="gift-row"><button class="gift-use" data-hs="name"><span>✏️</span> Give it a name</button><button data-hs="ok">Yay! 🎉</button></div>`;
    end.hidden = false;
    if (h.shiny) later(1100, () => {       // ✨ …wait!
      el.classList.add("hs-shine");
      $("hsShout").textContent = "…wait! ✨ It's SHINY! ✨";
      petPictureInto($("hsPet"), h.kind, 9, false, true);
      const w = $("hsShinyWord"); if (w) w.textContent = "✨ Shiny ";
      PalStage.SFX.play("shine"); Joy.party(220);
    });
    if (h.pages && h.pages.length) later(h.shiny ? 2000 : 900, () => PalStage.SFX.play("coin"));
    if (h.size) later(h.shiny ? 2300 : 1100, () => {        // 🐘 …and it's HUGE!
      const word = sizeWord(h).trim(), [icon, name] = [word.split(" ")[0], word.split(" ").slice(1).join(" ")];
      el.classList.add("hs-size", "hs-" + h.size);
      $("hsShout").textContent = h.size === "tiny" ? `…and it's TINY! ${icon}` : `…and it's ${name.toUpperCase()}!!! ${icon}`;
      const w = $("hsShinyWord"); if (w) w.textContent += word + " ";
      PalStage.SFX.play(h.size === "tiny" ? "pop" : "drum"); Joy.party(h.size === "titanic" ? 300 : 120);
    });
  };
  el.onclick = e => {
    const b = e.target.closest("[data-hs]");
    if (!done) { open(); return; }
    if (!b) return;
    el.hidden = true;
    hatchTimers.forEach(clearTimeout); hatchTimers = [];
    PalStage.SFX.play("click");
    if (b.dataset.hs === "name") { petNaming = i; roomPane = "pets"; buildRoomButtons(); $("roomButtons").scrollTop = 0; }
    if (h.badges && h.badges.length) setTimeout(() => showRewards({badges: h.badges}), 300);
  };
  if (calm) { open(); return; }
  PalStage.SFX.play("rise");
  steps.forEach((_, n) => later(700 + n * 650, () => tier(n)));
  later(700 + steps.length * 650 + (top >= 4 ? 500 : 150), open);      // a Legendary or a Mythic waits a breath longer
}
// 💡 Melting into a Neon: the pets spin into one, and it comes out glowing.
function neonShow(n, pet) {
  if (!pet) return;
  let el = $("hatchShow");
  if (!el) { el = document.createElement("div"); el.id = "hatchShow"; document.body.appendChild(el); }
  hatchTimers.forEach(clearTimeout); hatchTimers = [];
  const colour = n.glow > 1 ? "#ff4fd8" : "#3ff0ff";
  el.className = "hs-open" + (n.glow > 1 ? " hs-mythic" : ""); el.hidden = false;
  el.style.setProperty("--rar", colour);
  el.innerHTML = `<div class="hs-rays"></div><div class="hs-glow"></div><canvas class="hs-pet neon-${n.glow}" id="hsPet"></canvas>
    <div class="hs-shout">${n.glow > 1 ? "🌟 MEGA NEON! 🌟" : "💡 NEON! 💡"}</div>
    <div class="hs-end"><h3>${esc(pet.name)} glows now!</h3><p>${n.used + 1} ${esc(petName(pet.kind).toLowerCase())}s melted into one ${esc(n.word)} ${esc(petName(pet.kind).toLowerCase())}.
      It kept its name, love and growing.${n.glow < 2 ? ` Melt 3 Neon ones for a 🌟 Mega Neon!` : ""}</p>
      <div class="gift-row"><button data-hs="ok">Wow! 🎉</button></div></div>`;
  petPictureInto($("hsPet"), pet.kind, 9, false, !!pet.shiny);
  PalStage.SFX.play("shine");
  setTimeout(() => PalStage.SFX.play(n.glow > 1 ? "jackpot" : "levelup"), PalStage.calm ? 0 : 250);
  Joy.party(n.glow > 1 ? 400 : 220);
  el.onclick = e => {
    if (!e.target.closest("[data-hs]")) return;
    el.hidden = true; PalStage.SFX.play("click");
    if (n.badges && n.badges.length) setTimeout(() => showRewards({badges: n.badges}), 300);
  };
}
$("roomButtons").addEventListener("click", async e => {
  if (roomPane !== "pets" && roomPane !== "shop") return;     // 🥚 eggs are in the Shop list too
  const el = e.target.closest("button");
  if (!el || el.disabled) return;
  const d = el.dataset;
  if (d.schoolOpen !== undefined) { schoolOpen(); return; }
  if (d.schoolClose !== undefined) { petSchool = null; schoolDraft = null; schoolMsg = ""; PalStage.SFX.play("click"); buildRoomButtons(); return; }
  if (d.schoolRun !== undefined) { schoolRun(); return; }
  if (d.schoolClass !== undefined) {        // 🐣 the routine as a class: the box gets an example to change
    const t = $("schoolCode");
    if (t && petSchool && petSchool.class_example) { t.value = petSchool.class_example; schoolKeep(); t.focus(); }
    schoolMsg = "🐣 Now it's a class! Change the tricks in show(), or the name in MyPet( ). Then press Show me.";
    const m = $("schoolMsg"); if (m) m.textContent = schoolMsg;
    return;
  }
  if (d.schoolChip !== undefined) {         // a chip adds its line under the last one, pushed in like the line above
    const t = $("schoolCode"), lines = t.value.replace(/\s+$/, "").split("\n"), last = lines[lines.length - 1] || "";
    const pad = /:\s*$/.test(last) ? (last.match(/^\s*/)[0] + "    ") : last.match(/^\s*/)[0];
    t.value = (t.value.trim() ? t.value.replace(/\s+$/, "") + "\n" : "") + pad + d.schoolChip + "\n";
    t.focus(); t.setSelectionRange(t.value.length, t.value.length);
    PalStage.SFX.plink(2 + lines.length);
    return;
  }
  if (d.tradePick !== undefined) { petTradePick = d.tradePick === "1"; PalStage.SFX.play("click"); buildRoomButtons(); $("roomButtons").scrollTop = 0; return; }
  if (d.tradeAsk !== undefined) {
    const out = await tradeDo("ask", {seat: +d.tradeAsk});
    if (out) { PalStage.SFX.play("pop"); buildRoomButtons(); }
    return;
  }
  if (d.trade !== undefined) {
    if (await tradeDo(d.trade)) PalStage.SFX.play(d.trade === "ready" ? "ding" : "click");
    if (!S.hang.trade) { petTradePick = false; buildRoomButtons(); }
    return;
  }
  if (d.tradeDone !== undefined) { S.hang.trade = null; PalStage.SFX.play("click"); buildRoomButtons(); return; }
  if (d.tradePet !== undefined || d.tradeCoins !== undefined) {
    const t = S.hang.trade;
    if (!t) return;
    let pets = t.mine.pets.map(p => p.id), coins = t.mine.coins;
    if (d.tradePet !== undefined) pets = pets.includes(d.tradePet) ? pets.filter(x => x !== d.tradePet) : [...pets, d.tradePet];
    else coins = Math.max(0, Math.min(S.hang.coins, coins + +d.tradeCoins));
    if (pets.length > (S.hang.trade_pets || 3)) { tipFor(`Up to ${S.hang.trade_pets || 3} pets in one trade!`, 3000); return; }
    if (await tradeDo("offer", {pets, coins})) PalStage.SFX.play("pop");
    return;
  }
  if (d.petInside !== undefined) { petInside = d.petInside; if (petInside) roomPane = "pets"; PalStage.SFX.play("click"); buildRoomButtons(); $("roomButtons").scrollTop = 0; return; }
  if (d.petNeon !== undefined) {
    const out = await tap("pet", {do: "neon", pet: +d.petNeon});
    if (!out || out.error) { if (out && out.error && out.error !== "bad") { tipFor(out.error, 6000); PalStage.SFX.play("nope"); } return; }
    petTake(out);
    S.hang.pet_out = out.neon.i;
    buildRoomButtons();
    neonShow(out.neon, myPets()[out.neon.i]);
    return;
  }
  if (d.petLock !== undefined) {
    const out = await tap("pet", {do: "lock", pet: +d.petLock});
    if (out && out.ok) { petTake(out); PalStage.SFX.play("click"); buildRoomButtons(); } else if (out && out.error && out.error !== "bad") tipFor(out.error, 4000);
    return;
  }
  if (d.petSelling !== undefined) { petSelling = d.petSelling === "1"; PalStage.SFX.play("click"); buildRoomButtons(); $("roomButtons").scrollTop = 0; return; }
  if (d.petPrice !== undefined) {
    const price = d.petPrice === "box" ? Math.round(+(($("petPriceBox") || {}).value || 0)) : +d.petPrice;
    if (!(price >= 1 && price <= (S.hang.pet_price_max || 2000))) { tipFor(`Type a price from 1 to ${S.hang.pet_price_max || 2000}.`, 4000); return; }
    const out = await tap("pet", {do: "sell", pet: S.hang.pet_out, price});
    if (!out || out.error) { if (out && out.error && out.error !== "bad") { tipFor(out.error, 5000); PalStage.SFX.play("nope"); } return; }
    petTake(out); PalStage.SFX.play("ding");
    tipFor(`🛒 It's on your stall for 🪙 ${price}! Friends buy it on Market Street.`, 5000);
    buildRoomButtons();
    return;
  }
  if (d.petUnsell !== undefined) {
    const out = await tap("pet", {do: "unsell", pet: +d.petUnsell});
    if (out && out.ok) { petTake(out); PalStage.SFX.play("click"); buildRoomButtons(); }
    return;
  }
  if (d.petBook !== undefined) {        // 📖 a pet you have comes out; a grey one says which egg might have it
    const i = myPets().findIndex(p => p.kind === d.petBook), kind = petKinds()[d.petBook] || {};
    const n = (S.hang.pet_owners || {})[d.petBook] || 0, who = n ? ` ${n} in your class ${n === 1 ? "has" : "have"} one.` : " Nobody in your class has one yet!";
    if (i < 0 && kind.odds) { tipFor(`🌈 ${kind.name}: a Mythic! About 1 in ${kind.odds} eggs hatches one.${who}`, 6000); PalStage.SFX.play("click"); return; }
    if (i < 0) { tipFor(`📖 A ${((eggKinds()[kind.egg] || {}).name || "egg").toLowerCase()} might have a ${(kind.name || "pet").toLowerCase()} inside!${who}`, 5000); PalStage.SFX.play("click"); return; }
    if (i !== S.hang.pet_out) petTake(await tap("pet", {do: "out", pet: i}));
    PalStage.SFX.play("pop"); buildRoomButtons();
  } else if (d.petWarm !== undefined) petWarm(+d.petWarm, el);
  else if (d.petFeed !== undefined) Quest.feedCard(+d.petFeed);
  else if (d.petRide !== undefined) {
    const out = await tap("pet", {do: "ride"});
    if (out && out.ok) { petTake(out); PalStage.SFX.play("boing"); buildRoomButtons(); if (S.hang.riding) tipFor(`🐾 You ride ${myPets()[S.hang.pet_out].name}! Click the ground to go.`, 4500); }
    else if (out && out.error && out.error.length > 5) tipFor(out.error, 4000);
  } else if (d.petOut !== undefined) {
    PalStage.SFX.play("click");
    petTake(await tap("pet", {do: "out", pet: +d.petOut}));
    buildRoomButtons();
  } else if (d.petCollars !== undefined) { petCollars = d.petCollars === "1"; petHats = false; PalStage.SFX.play("click"); buildRoomButtons(); $("roomButtons").scrollTop = 0; }
  else if (d.petCollar !== undefined) {
    const out = await tap("pet", {do: "collar", pet: S.hang.pet_out, collar: d.petCollar || null});
    if (!out || out.error) { if (out && out.error) { tipFor(out.error, 6000); PalStage.SFX.play("nope"); } return; }
    petTake(out); PalStage.SFX.play("pop"); buildRoomButtons();
  } else if (d.petHats !== undefined) { petHats = d.petHats === "1"; PalStage.SFX.play("click"); buildRoomButtons(); $("roomButtons").scrollTop = 0; }
  else if (d.petHat !== undefined) {
    const out = await tap("pet", {do: "hat", pet: S.hang.pet_out, hat: d.petHat || null});
    if (out && out.ok) { petTake(out); PalStage.SFX.play("pop"); buildRoomButtons(); }
  } else if (d.petDress !== undefined) {
    const out = await tap("pet", {do: "dress", pet: S.hang.pet_out, key: d.petDress});
    if (out && out.ok) { petTake(out); PalStage.SFX.play("pop"); buildRoomButtons(); }
  } else if (d.petNaming !== undefined) { petNaming = +d.petNaming; PalStage.SFX.play("click"); buildRoomButtons(); $("roomButtons").scrollTop = 0; }
  else if (d.petTrick !== undefined) {
    const out = await tap("pet", {do: "trick", name: d.petTrick});
    if (out && out.error === "wait") PalStage.SFX.play("click");
    else if (out && out.ok) { petTake(out); buildRoomButtons(); }
  } else if (d.petSnack !== undefined) {
    const out = await tap("pet", {do: "snack", item: d.petSnack});
    if (out && out.ok) { petTake(out); mkTakeBag(out); buildRoomButtons(); }
  } else if (d.petName !== undefined) {
    const out = await tap("pet", {do: "name", pet: petNaming, name: d.petName});
    petTake(out);
    PalStage.SFX.play("pop");
    buildRoomButtons();
  } else if (d.petBuy !== undefined) {
    const egg = eggKinds()[d.petBuy];
    if (S.hang.coins < egg.price) { tipFor(`🪙 The ${egg.name.toLowerCase()} costs ${egg.price}. You need ${egg.price - S.hang.coins} more. A coding mission pays the most!`, 6000); PalStage.SFX.play("nope"); return; }
    const out = await tap("pet", {do: "buy", egg: d.petBuy});
    if (!out || out.error) { if (out && out.error) tipFor(out.error, 6000); return; }
    petTake(out);
    PalStage.SFX.play("gift");
    tipFor(`🥚 You got a ${egg.name.toLowerCase()}! Tap it to warm it up.`, 5000);
    roomPane = "pets";      // bought in the Shop: straight to the egg
    buildRoomButtons();
    $("roomButtons").scrollTop = 0;
  }
});
/** The pet under a click in the Hang out, if there is one: a click pats it. */
function petAt(x, y) {
  const home = roomStage && roomStage.homePets ? roomStage.homePets() : [];
  return [...home, ...((roomStage && roomStage.state.room) || []).map(m => m.pet).filter(Boolean)].reverse().find(p => {
    const k = PalStage.scaleAt(p.y), base = PalStage.groundOf(p);
    return Math.abs(x - p.x) < 15 * k * PalStage.petSize(p.stage) / 2 && y > base - 15 * k * PalStage.petSize(p.stage) && y < base + 4;
  });
}

// ---- 🎁 Today's surprise -------------------------------------------------------------------------
let dailyBusy = false;
function paintDaily() {
  const el = $("dailyGift");
  if (!el || !S || !S.hang || el.classList.contains("daily-shake")) return;     // it's being opened
  const d = S.hang.daily;
  el.hidden = !(d && d.ready && roomInfo && roomInfo.open && roomInfo.you !== null && roomInfo.you !== undefined &&
                !$("hangView").hidden && $("hangNews").hidden && $("giftCard").hidden &&
                performance.now() > welcomeUntil + 2000);       // one new thing at a time: after the welcome
}
setInterval(paintDaily, 1000);
$("dailyGift").addEventListener("click", async () => {
  if (dailyBusy) return;
  dailyBusy = true;
  PalStage.SFX.wake();
  const out = await tap("daily");
  dailyBusy = false;
  if (!out || out.error) { if (out && out.error) tipFor(out.error); S.hang.daily = Object.assign({}, S.hang.daily, {ready: false}); paintDaily(); return; }
  S.hang.daily = out.daily;
  if (out.gifts) S.hang.gifts = out.gifts;
  petTake(out);
  // The present shakes three times, a note higher each time... then bursts open.
  const box = $("dailyGift"), wait = PalStage.calm ? 0 : 900;
  dailyBusy = true;
  if (wait) {
    box.classList.add("daily-shake");
    [0, 300, 600].forEach((t, i) => setTimeout(() => PalStage.SFX.plink(4 + i * 3), t));
  }
  setTimeout(() => {
    const r = box.getBoundingClientRect();
    box.classList.remove("daily-shake");
    box.hidden = true;
    dailyBusy = false;
    Joy.party(70, {x: r.left + r.width / 2, y: r.top + r.height / 2});
    showDailyPrize(out.prize, out.daily);
    if (roomPane === "pets" || roomPane === "me") buildRoomButtons();
  }, wait);
});
function showDailyPrize(prize, daily) {
  const el = $("giftCard"), left = daily.every - daily.count % daily.every;
  const next = left === daily.every ? "" : left === 1 ? "Tomorrow's surprise is a 🥚 golden egg!" : `${left} more days and a surprise is a 🥚 golden egg!`;
  let title = "", text = "", go = "";
  if (prize.kind === "coins") { title = `🪙 ${prize.coins} coins!`; text = "Spend them in 🛍️ Shop, or on an egg in 🐾 Pets."; }
  else if (prize.kind === "egg") { title = `🥚 A ${esc(prize.name.toLowerCase())}!`; text = "Tap it in 🐾 Pets to hatch it."; go = "pets"; }
  else { title = `🎉 ${esc(prize.name)}!`; text = "Something new to wear. Put it on in 🧢 Me."; go = "me"; }
  el.innerHTML = `<h3>🎁 Today's surprise</h3><canvas id="dailyPic"></canvas><p style="font-size:20px;color:#d9477e">${title}</p>
    <p>${text}${next ? `<br><small>${next}</small>` : ""}</p>
    <div class="gift-row">${go ? `<button class="gift-use" data-daily-go="${go}"><span>👉</span> Show me</button>` : ""}<button data-daily-go="">Yay! 🎉</button></div>`;
  const cv = $("dailyPic");
  if (prize.kind === "egg") eggPictureInto(cv, prize.egg, 0, 5);
  else if (prize.kind === "wear") {
    const img = PalStage.wearPicture(prize.key);
    if (img) { cv.width = img.width * 4; cv.height = img.height * 4; const g = cv.getContext("2d"); g.imageSmoothingEnabled = false; g.drawImage(img, 0, 0, cv.width, cv.height); }
  } else cv.hidden = true;
  el.hidden = false;
  PalStage.SFX.play("gift");
}
$("giftCard").addEventListener("click", e => {
  const b = e.target.closest("[data-daily-go]");
  if (!b) return;
  e.stopPropagation();
  $("giftCard").hidden = true;
  PalStage.SFX.play("click");
  if (b.dataset.dailyGo) { roomPane = b.dataset.dailyGo; buildRoomButtons(); $("roomButtons").scrollTop = 0; }
});
