// 🌲 Tree Lane (pixel_lane.py): everyone's own tree (or 🕎 menorah), in a row in a winter place.
// Click the 🌱 spot to plant yours. Click your tree to decorate it with a little program
// (lights, topper, tinsel, snowy), take ornaments down, and 🫨 shake or 🎁 open the presents
// under it. Click anyone's tree to hang one of your ✏️ Make ornaments on it, or to leave a
// present: a thing from your bag, or something from the Shop. pixel_hangout.js paints the trees.
const Lane = (() => {
  let view = null;            // what the server says about my tree (lane_view)
  let target = null;          // the tree the pane is about: its id, "plant", or null for "pick a tree"
  let draft = null;           // the tree code being written, kept while the pane is painted again
  let armed = null;           // 🎄 an ornament picked in ✏️ Make, waiting for a tree
  let note = "", bad = false;
  let giving = false;         // 🎁 the pane is picking a present for the tree in `target`
  let wrap = "red", hush = false, buyPick = null;     // the paper, 🤫 wait for Present day, a Shop thing clicked once
  const hints = {};           // 🫨 what shaking each present told me, by its id
  let crafting = null, tune = null, boxColour = "red", craftArt = null;
  let inside = null, globeWords = "";
  let icing = null, icingInk = "0";         // 🍪 16 rows of icing ("." or a colour's number), and the colour being used       // 🔮 the picture in the snow globe (a ✏️ Make design's key) and what it says      // ✨ a new kind of present being made: which, and what's in it so far
  // pixel_hangout.js WRAP_INK: the paper's colour, for the buttons
  const PAPER = {snow: "#bfe6ff", red: "#e8294f", green: "#35b55a", blue: "#2f6fe4", gold: "#ffc83d", pink: "#ff8fc7", purple: "#a05ce8"};

  const GIFT_PAPER = {ej: "#2a1f6e", hanukkah: "#2f6fe4"};      // 🎁 ej's presents only: not paper a student can pick
  const rows = () => (roomStage && roomStage.state.lane) || [];
  const myId = () => roomStage && roomStage.state.laneMe;
  const ornaments = () => (S.hang.made || []).filter(t => t.kind === "ornament" && !t.sale);
  const say = (text, isBad = false) => { note = text; bad = isBad; };
  // 🕎 A spot holds a tree or a menorah: how to say which, and its icon.
  const word = r => r && r.kind === "menorah" ? "menorah" : "tree";
  const icon = r => r && r.kind === "menorah" ? "🕎" : "🌲";
  const myWord = () => word(view && view.mine);

  async function load() {
    const out = await tap("lane", {do: "view"});
    if (out && out.ok) view = out.lane;
    if (out && out.ok && out.lane.mine && roomStage) roomStage.state.laneMe = out.lane.mine.id;      // 🎁 it may have been planted for me
    return view;
  }
  function took(out) {
    if (out.lane) view = out.lane;
    if (out.made && typeof mkTakeBag === "function") mkTakeBag(out);
  }
  function open(what) {
    if (what !== target) giving = crafting = false;
    target = what;
    buyPick = null;
    roomPane = "lane";
    note = ""; bad = false;
    buildRoomButtons();
    load().then(() => { if (roomPane === "lane") buildRoomButtons(); });
  }

  /** A click on a tree or on the 🌱 spot in the lane (PalHang.laneAt). */
  function click(spot, mine) {
    walkTo(spot.x + (mine.x < spot.x ? -20 : 20), spot.y);
    const row = rows()[spot.n];
    if (spot.what === "plant") { open(myId() ? null : "plant"); return; }
    if (row && armed && row.id !== myId()) { open(row.id); hang(row.id); return; }
    open(row ? row.id : null);
  }

  // ---- The pane --------------------------------------------------------------------------------
  function ornamentButtons(treeId) {
    const list = ornaments();
    if (!list.length) return `<p class="me-note">You have no ornaments yet. Draw one in ✏️ Make: pick 🎄 Ornament.</p>` +
      `<button class="wide" data-pane="make"><span>✏️</span>Make an ornament<small>🪙 ${(S.hang.made_kinds.ornament || {price: 5}).price}</small></button>`;
    return list.map(t => `<button data-lane-hang="${esc(t.key)}" data-lane-tree="${treeId}"${armed === t.key ? ' aria-pressed="true"' : ""}><canvas data-lanepic="${esc(t.key)}"></canvas>${esc(t.name)}<small>Hang it here</small></button>`).join("");
  }
  function myTreeHtml() {
    const t = view && view.mine;
    if (!t) return `<p class="me-note">Loading your tree...</p>`;
    if (draft === null) draft = t.code;
    const colours = Object.keys(view.colours).map(c => `<span class="lane-dot" style="background:${view.colours[c]}"></span>${c}`).join(" ");
    const gifts = t.gifts || [];
    const w = word(t), other = w === "tree" ? "menorah" : "tree";
    const presents = gifts.length ? `<h4>🎁 Presents under my ${w}: ${gifts.length}</h4>` + gifts.map(g =>
      `<div class="lane-gift${g.wrap === "snow" ? " snow-gift" : ""}" data-gift-row="${g.id}"><span class="lane-paper" style="background:${PAPER[g.wrap] || GIFT_PAPER[g.wrap] || PAPER.red}">${g.wrap === "snow" ? "❄️" : "🎁"}</span><b>${g.wrap === "snow" ? "❄️ Snow Day present from your teacher" : `From ${esc(g.from)}`}</b>` +
      (hints[g.id] ? `<small>🫨 ${esc(hints[g.id])}</small>` : g.wait && !view.present_day && !g.board ? "<small>🤫 Wait for Present day!</small>" : "") +
      `<button data-lane-shake="${g.id}">🫨 Shake</button>` + (g.board ? `<small>📺 Opens on the big screen!</small></div>` : g.wrap === "snow" ? `<button data-snow-gift="${g.id}">🎁 Open</button></div>`
        : `<button data-lane-unwrap="${g.id}"${g.wait && !view.present_day ? " disabled" : ""}>🎁 Open</button></div>`)).join("") : "";
    return presents + `<h4>${icon(t)} My ${w}</h4>
      <p class="me-note">Your ${w} does what your code says. Press ▶ Try it to see it on your ${w}, then 💾 Save so everyone sees it.</p>
      <textarea id="laneCode" class="lane-code" rows="6" spellcheck="false" autocapitalize="off" autocomplete="off">${esc(draft)}</textarea>
      <div class="lane-chips">${view.usage.map(u => `<button type="button" class="chip" data-lane-chip="${esc(u)}">${esc(u)}</button>`).join("")}</div>
      <p class="me-note lane-note${bad ? " bad" : ""}" id="laneNote">${esc(note || `Up to ${view.lines} lines. A for loop over a list of colours makes stripes!`)}</p>
      <div class="lane-row"><button data-lane-try="1"><span>▶</span>Try it</button><button data-lane-save="1"><span>💾</span>Save</button></div>
      <p class="me-note lane-help">🎨 Colours: ${colours}<br>⭐ Toppers: ${view.toppers.join(", ")}<br>✨ Tinsel: ${view.tinsels.join(", ")}</p>
      <h4>${icon(t)} Ornaments on my ${w}: ${t.orn.length}/${view.orn_max}</h4>` +
      (t.orn.length ? t.orn.map((o, i) => `<button data-lane-down="${i}"><canvas data-lanetree="${i}"></canvas>${esc(o.name || "Ornament")}<small>${o.mine ? "From you" : `From ${esc(o.by)}`} · ✖ Take it down</small></button>`).join("")
        : `<p class="me-note">None yet! Hang one of yours, or wait for a friend to hang one.</p>`) +
      `<h4>✨ Hang one of mine</h4>` + ornamentButtons(t.id) +
      `<button class="wide" data-lane-kind="${other}"><span>${other === "menorah" ? "🕎" : "🌲"}</span>Change it to a ${other === "menorah" ? "Hanukkah menorah" : "tree"}<small>Your code, ornaments and presents stay</small></button>`;
  }
  function otherTreeHtml(row) {
    const left = view ? view.left : 0, under = (row.gifts || []).length;
    if (crafting) return craftHtml(row);
    if (giving) return giveHtml(row);
    return `<h4>${icon(row)} ${esc(row.by)}'s ${word(row)}</h4>
      <p class="me-note">${row.orn.length} ornament${row.orn.length === 1 ? "" : "s"} on it${row.orn.length ? ` from ${[...new Set(row.orn.map(o => o.by))].map(esc).join(", ")}` : ""}. ${under ? `🎁 ${under} present${under === 1 ? "" : "s"} under it.` : ""}</p>
      <button class="wide" data-lane-giving="1"${left > 0 ? "" : " disabled"}><span>🎁</span>Leave a present<small>${left > 0 ? `From your bag, or buy one in the Shop · ${left} left today` : "You've given 5 today. More tomorrow!"}</small></button>
      <h4>✨ Hang an ornament on it <small>· ${left} left today</small></h4>` + ornamentButtons(row.id);
  }
  // 🎁 Picking a present: the paper, 🤫, then a thing from the bag or from the Shop.
  function giveHtml(row) {
    const coins = S.hang.coins || 0, mine = [...(S.hang.made || []), ...(S.hang.mywear || [])].filter(t => !t.sale);
    const shop = Object.entries(S.hang.shop || {}).filter(([k, i]) => ["wear", "furniture"].includes(i.kind) && !i.needs && !i.legend && i.price <= coins && (!i.xmas || winterOn()))
      .sort(([, a], [, b]) => (b.xmas ? 1 : 0) - (a.xmas ? 1 : 0) || a.price - b.price);
    const thing = t => `<button data-lane-give="${esc(t.key)}"><canvas data-lanepic="${esc(t.key)}"></canvas>${esc(t.name)}<small>From my bag</small></button>`;
    const buy = ([k, i]) => `<button data-lane-buy="${esc(k)}"${buyPick === k ? ' aria-pressed="true"' : ""}><canvas ${i.kind === "wear" ? "data-pic" : "data-furnpic"}="${esc(k)}"></canvas>${esc(i.name)}<small>${buyPick === k ? `Click again to buy it for 🪙 ${i.price}` : `${i.xmas ? "❄️ " : ""}🪙 ${i.price}`}</small></button>`;
    return `<h4>🎁 A present for ${esc(row.by)}</h4>
      <p class="me-note">1. Pick the wrapping paper. 2. Pick what goes inside. ${esc(row.by)} sees it's from you, but not what it is until they open it!</p>
      <div class="lane-row">${view.wraps.map(w => `<button class="lane-wrap" data-lane-wrap="${w}" aria-pressed="${w === wrap}" style="background:${PAPER[w]}" title="${w}">🎁</button>`).join("")}</div>
      <label class="lane-hush"><input type="checkbox" id="laneHush"${hush ? " checked" : ""}> 🤫 Wait for Present day: they can't open it until then</label>
      <h4>🎒 From my bag</h4>` + (mine.length ? mine.map(thing).join("") : `<p class="me-note">Your bag is empty. Draw something in ✏️ Make!</p>`) +
      `<h4>✨ Make one for them</h4>` + Object.entries(view.crafts).map(([k, c]) =>
        `<button class="wide" data-lane-craft="${k}"><span>${c.icon}</span>${esc(c.name)}<small>${CRAFT_WORDS[k] || ""} · 🪙 ${c.price}</small></button>`).join("") +
      `<h4>🛍️ Buy one <small>· you have 🪙 ${coins}</small></h4>` + (shop.length ? shop.map(buy).join("") : `<p class="me-note">You need more coins to buy a present. A coding mission pays the most!</p>`) +
      `<button class="wide" data-lane-giving=""><span>✖</span>Not now</button>`;
  }
  const CRAFT_WORDS = {musicbox: "Code a tune. It plays when they tap it in their home",
                       globe: "Put one of your drawings inside. It snows when they tap it",
                       gingerbread: "Ice a gingerbread person. They can eat it in the Hang out"};
  // ✨ Making a new kind of present for the tree in `target`.
  function craftHtml(row) {
    const c = view.crafts[crafting], short = c.price - (S.hang.coins || 0);
    let html = `<h4>${c.icon} A ${esc(c.name.toLowerCase())} for ${esc(row.by)}</h4>`;
    if (crafting === "musicbox") {
      if (tune === null) tune = view.tune.starter;
      html += `<p class="me-note">Write the tune it plays. It starts as Jingle Bells: press ▶ Play it to hear it, then change the notes to make it yours!</p>
        <div class="lane-row">${Object.keys(PAPER).map(w => `<button class="lane-wrap" data-lane-box="${w}" aria-pressed="${w === boxColour}" style="background:${PAPER[w]}" title="${w}">🎶</button>`).join("")}</div>
        <textarea id="laneTune" class="lane-code" rows="7" spellcheck="false" autocapitalize="off" autocomplete="off">${esc(tune)}</textarea>
        <div class="lane-chips">${view.tune.usage.map(u => `<button type="button" class="chip" data-lane-chip="${esc(u)}" data-chip-for="laneTune">${esc(u)}</button>`).join("")}</div>`;
    }
    if (crafting === "globe") {
      const mine = (S.hang.designs || []).filter(d => d.art).slice().reverse();
      html += `<p class="me-note">1. Pick the colour of the base. 2. Pick a drawing from ✏️ Make to go inside. You keep your drawing!</p>
        <div class="lane-row">${Object.keys(PAPER).map(w => `<button class="lane-wrap" data-lane-box="${w}" aria-pressed="${w === boxColour}" style="background:${PAPER[w]}" title="${w}">🔮</button>`).join("")}</div>` +
        (mine.length ? mine.map(d => `<button data-lane-inside="${esc(d.key)}"${d.key === inside ? ' aria-pressed="true"' : ""}><canvas data-lanedesign="${esc(d.key)}"></canvas>${esc(d.name)}</button>`).join("")
                     : `<p class="me-note">You haven't drawn anything yet. Draw something in ✏️ Make first!</p>`) +
        `<label class="lane-hush">💬 It says (you can leave this empty): <input id="laneGlobeSay" maxlength="40" value="${esc(globeWords)}" autocomplete="off"></label>`;
    }
    if (crafting === "gingerbread") {
      if (!icing) icing = Array(16).fill(".".repeat(16));
      html += `<p class="me-note">Pick an icing colour, then tap or drag on the gingerbread to ice it. 🧽 wipes icing off.</p>
        <div class="lane-row">${view.ginger.icing.map((c, i) => `<button class="lane-wrap" data-lane-icing="${i}" aria-pressed="${icingInk === String(i)}" style="background:${c}" title="icing"></button>`).join("")}` +
        `<button class="lane-wrap" data-lane-icing="." aria-pressed="${icingInk === "."}" title="wipe">🧽</button></div>
        <canvas id="laneGinger" class="lane-ginger" width="16" height="16"></canvas>`;
    }
    const tip = crafting === "gingerbread" ? "Tap the cookie to ice it!" : crafting === "musicbox" ? "Notes: C D E F G A B C2, and \"rest\" for a gap. A number after it makes it longer: note(\"E\", 2)"
                                        : "Press ▶ Try it to see your snow globe.";
    html += `<p class="me-note lane-note${bad ? " bad" : ""}">${esc(note || tip)}</p>` +
      (craftArt ? `<canvas id="laneCraftPic" class="lane-craft-pic"></canvas>` : "") +
      `<div class="lane-row">${crafting === "gingerbread" ? "" : `<button data-lane-play="1"><span>▶</span>${crafting === "musicbox" ? "Play it" : "Try it"}</button>`}` +
      `<button data-lane-wrapit="1"${short > 0 ? " disabled" : ""}><span>🎁</span>${short > 0 ? `${short} more 🪙` : `Wrap it · 🪙 ${c.price}`}</button></div>` +
      `<p class="me-note">Paper: <span class="lane-dot" style="background:${PAPER[wrap]}"></span>${wrap}${hush ? " · 🤫 wait for Present day" : ""}</p>` +
      `<button class="wide" data-lane-craft=""><span>✖</span>Back</button>`;
    return html;
  }
  const PLANT_BUTTONS = `<button class="wide" data-lane-plant="tree"><span>🌲</span>Plant a tree<small>Free!</small></button>` +
    `<button class="wide" data-lane-plant="menorah"><span>🕎</span>Put up a Hanukkah menorah<small>Free!</small></button>`;
  function pickTreeHtml() {
    const list = rows().filter(r => r.id !== myId());
    return `<h4>🌲 Which tree?</h4><p class="me-note">Click a tree in Tree Lane, or pick one here.</p>` +
      (myId() ? `<button data-lane-open="${myId()}"><span>${icon(rows().find(r => r.id === myId()))}</span>My ${word(rows().find(r => r.id === myId()))}</button>` : PLANT_BUTTONS) +
      (list.length ? list.map(r => `<button data-lane-open="${r.id}"><span>${icon(r)}</span>${esc(r.by)}<small>${r.orn.length} ornament${r.orn.length === 1 ? "" : "s"}</small></button>`).join("")
        : `<p class="me-note">Nobody else has planted a tree yet.</p>`);
  }
  function pane(box) {
    box.classList.add("me-pane");
    if (!winterOn()) { box.innerHTML = `<p class="me-note">Tree Lane is closed until next winter.</p>`; return; }
    const focus = document.activeElement && ["laneCode", "laneTune"].includes(document.activeElement.id) ? document.activeElement : null;
    const typing = focus ? [focus.id, focus.selectionStart, focus.selectionEnd] : null;
    const row = rows().find(r => r.id === target);
    let html;
    const waiting = view && view.gift_waiting && !myId() ? `<p class="me-note lane-snowgift">❄️ <b>Your teacher left a Snow Day present for you!</b> Plant your tree or menorah and it'll be right under it.</p>` : "";
    if (target === "plant" && !myId()) html = waiting + `<h4>🌱 Your own spot in Tree Lane</h4><p class="me-note">It's free! Pick a tree or a Hanukkah menorah. Then decorate it with code, and friends can hang ornaments on it.</p>` +
      PLANT_BUTTONS;
    else if (row && row.id === myId()) html = myTreeHtml();
    else if (row) html = otherTreeHtml(row);
    else html = waiting + pickTreeHtml();
    if (armed && !ornaments().some(t => t.key === armed)) armed = null;
    if (armed && !(row && row.id === myId())) html = `<p class="me-note lane-armed">✨ Click a tree to hang your ornament on it.</p>` + html;
    if (target !== null) html += `<button class="wide" data-lane-open=""><span>🌲</span>Other trees</button>`;
    box.innerHTML = html;
    box.querySelectorAll("[data-lanedesign]").forEach(cv => { const d = (S.hang.designs || []).find(d => d.key === cv.dataset.lanedesign); if (d) mkPictureInto(cv, d.art, 28); });
    box.querySelectorAll("[data-lanepic]").forEach(cv => { const t = madeThing(cv.dataset.lanepic); if (t) mkPictureInto(cv, t.art, 28); });
    paintPanePictures(box);
    box.querySelectorAll("[data-lanetree]").forEach(cv => { const o = view && view.mine && view.mine.orn[+cv.dataset.lanetree]; if (o) mkPictureInto(cv, o.art, 28); });
    if (typing && $(typing[0])) { const c = $(typing[0]); c.focus(); c.setSelectionRange(typing[1], typing[2]); }
    if (craftArt && $("laneCraftPic")) mkPictureInto($("laneCraftPic"), craftArt, 64);
    if ($("laneGinger")) paintGinger();
  }
  // 🍪 The gingerbread with its icing, one canvas pixel a square (CSS makes it big).
  function paintGinger() {
    const cv = $("laneGinger"), g = cv.getContext("2d"), {base, ink, icing: ice} = view.ginger;
    g.clearRect(0, 0, 16, 16);
    base.forEach((r, y) => [...r].forEach((c, x) => {
      if (c === ".") return;
      const on = icing[y][x];
      g.fillStyle = on !== "." ? ice[+on] : ink[+c];
      g.fillRect(x, y, 1, 1);
    }));
  }
  function iceAt(e) {
    const cv = $("laneGinger"), r = cv.getBoundingClientRect();
    const x = Math.floor((e.clientX - r.left) / r.width * 16), y = Math.floor((e.clientY - r.top) / r.height * 16);
    if (x < 0 || y < 0 || x > 15 || y > 15 || view.ginger.base[y][x] === "." || icing[y][x] === icingInk) return;
    icing[y] = icing[y].slice(0, x) + icingInk + icing[y].slice(x + 1);
    craftArt = null;
    if (bad) {               // "Ice it first!" is done with once they start
      say("");
      const n = document.querySelector("#roomButtons .lane-note");
      if (n) { n.classList.remove("bad"); n.textContent = "Tap the cookie to ice it!"; }
    }
    paintGinger();
  }

  // ---- What the buttons do ---------------------------------------------------------------------
  async function plant(kind) {
    PalStage.SFX.wake();
    const out = await tap("lane", {do: "plant", kind});
    if (!out || out.error) { tipFor(out ? out.error : "The computer didn't answer. Try again."); return; }
    took(out);
    roomStage.state.laneMe = out.lane.mine.id;
    PalStage.SFX.play("yay");
    if (S.hang.winter && S.hang.winter.gift === "plant") {      // ❄️ the Snow Day present was waiting for a tree
      S.hang.winter.gift = "tree";
      setTimeout(() => banner(`❄️ Look under your ${kind === "menorah" ? "menorah" : "tree"}!<small>Your Snow Day present is there. Tap 🎁 Open!</small>`, 6000, true), 3600);
    }
    banner(kind === "menorah" ? `🕎 You put up a menorah!<small>Now decorate it with code</small>` : `🌱 You planted a tree!<small>Now decorate it with code</small>`, 3500);
    draft = null;
    open(out.lane.mine.id);
  }
  async function setKind(kind) {         // 🕎 my tree becomes a menorah, or back
    PalStage.SFX.wake();
    const out = await tap("lane", {do: "kind", kind});
    if (!out || out.error) { tipFor(out ? out.error : "The computer didn't answer. Try again."); return; }
    took(out);
    roomStage.state.lane = rows().map(r => r.id === myId() ? Object.assign({}, r, {kind}) : r);
    PalStage.SFX.play("yay");
    buildRoomButtons();
  }
  function showDeco(deco) {         // ▶ Try it: my tree in the world looks like this, on my screen only
    roomStage.state.lane = rows().map(r => r.id === myId() ? Object.assign({}, r, {deco}) : r);
  }
  async function tryIt(save) {
    PalStage.SFX.wake();
    draft = $("laneCode") ? $("laneCode").value : draft;
    const out = await tap("lane", {do: save ? "deco" : "try", code: draft});
    if (!out) { say("The computer didn't answer. Press the button again.", true); buildRoomButtons(); return; }
    if (out.error) { say(out.error, true); buildRoomButtons(); return; }
    if (save) {
      took(out);
      draft = null;
      say(`💾 Saved! Everyone sees your ${myWord()} like this now.`);
      PalStage.SFX.play("gift");
    } else {
      showDeco(out.deco);
      say(`👀 That's your ${myWord()}! Only you can see it. Press 💾 Save to show everyone.`);
      PalStage.SFX.play("ding");
    }
    buildRoomButtons();
  }
  async function hang(treeId, key = armed) {
    if (!key) return;
    PalStage.SFX.wake();
    const out = await tap("lane", {do: "hang", item: key, tree: treeId});
    if (!out || out.error) { tipFor(out ? out.error : "The computer didn't answer. Try again.", 5000); return; }
    took(out);
    armed = null;
    PalStage.SFX.play("gift");
    const r = rows().find(r => r.id === treeId);
    tipFor(out.to ? `${icon(r)} You hung it on ${out.to}'s ${word(r)}!` : `${icon(r)} It's on your ${word(r)}!`, 4000);
    if (roomPane === "lane") buildRoomButtons();
  }
  async function give(key, shop) {
    PalStage.SFX.wake();
    const hushBox = $("laneHush");
    if (hushBox) hush = hushBox.checked;
    const out = await tap("lane", Object.assign({do: "give", tree: target, wrap, wait: hush}, shop ? {shop: key} : {item: key}));
    if (!out || out.error) { tipFor(out ? out.error : "The computer didn't answer. Try again.", 5000); return; }
    took(out);
    giving = false; buyPick = null; hush = false;
    PalStage.SFX.play("gift");
    tipFor(`🎁 You left a present under ${out.to}'s ${word(rows().find(r => r.id === target))}!`, 4000);
    buildRoomButtons();
  }
  // ▶ The tune, played here on this computer only.
  let playing = 0;
  async function playSteps(steps) {
    const run = ++playing, sleep = ms => new Promise(r => setTimeout(r, ms));
    for (const s of steps) {
      if (run !== playing) return;
      if (s.do === "note") { if (s.name !== "rest") PalStage.SFX.note(s.name, s.beats || 1); await sleep((s.beats || 1) * 340 + 40); }
      else if (s.do === "wait") await sleep(Math.min(5, s.beats || 1) * 340);
      else if (s.do === "say") { say(`💬 “${s.text}”`); buildRoomButtons(); await sleep(900); }
      else await sleep(250);
    }
  }
  function craftWhat() {
    if (crafting === "musicbox") { tune = $("laneTune") ? $("laneTune").value : tune; return {make: "musicbox", tune, colour: boxColour}; }
    if (crafting === "gingerbread") return {make: "gingerbread", icing};
    if (crafting === "globe") { globeWords = $("laneGlobeSay") ? $("laneGlobeSay").value : globeWords; return {make: "globe", inside, colour: boxColour, words: globeWords}; }
    return {make: crafting};
  }
  async function craftPlay() {
    PalStage.SFX.wake();
    const out = await tap("lane", Object.assign({do: "craft"}, craftWhat()));
    if (!out) { say("The computer didn't answer. Press the button again.", true); buildRoomButtons(); return; }
    if (out.error) { say(out.error, true); buildRoomButtons(); return; }
    craftArt = out.art;
    say(crafting === "musicbox" ? "🎶 That's how it'll sound! Change it, or press 🎁 Wrap it." : "🔮 That's your snow globe! When they tap it, it shakes and snows.");
    buildRoomButtons();
    playSteps(out.steps);
  }
  async function craftWrap() {
    PalStage.SFX.wake();
    const out = await tap("lane", Object.assign({do: "give", tree: target, wrap, wait: hush}, craftWhat()));
    if (!out || out.error) { say(out ? out.error : "The computer didn't answer. Try again.", true); buildRoomButtons(); return; }
    took(out);
    playing++;
    crafting = giving = false; buyPick = null; hush = false; tune = null; craftArt = null; note = ""; inside = null; globeWords = ""; icing = null;
    PalStage.SFX.play("gift");
    tipFor(`🎁 You left a present under ${out.to}'s ${word(rows().find(r => r.id === target))}!`, 4000);
    buildRoomButtons();
  }
  async function shake(id) {
    PalStage.SFX.wake();
    const out = await tap("lane", {do: "shake", gift: id});
    if (!out || out.error) { tipFor(out ? out.error : "Try again."); return; }
    PalStage.SFX.play("pop");
    hints[id] = out.hint;
    buildRoomButtons();
    const row = document.querySelector(`[data-gift-row="${id}"]`);
    if (row) row.classList.add("shaking");
  }
  async function unwrap(id) {
    PalStage.SFX.wake();
    const out = await tap("lane", {do: "open", gift: id});
    if (!out || out.error) { tipFor(out ? out.error : "Try again.", 6000); return; }
    took(out);
    Object.assign(S.hang, {gifts: out.owned, stuff: out.stuff});
    PalStage.SFX.play("yay");
    const got = out.got;
    if (got.egg) {          // ❄️ Snow Day's present: an egg, straight to 🐾 Pets to hatch it
      if (typeof petTake === "function") petTake({eggs: got.eggs});
      Joy.burst(120);
      PalStage.SFX.play("fanfare");
      banner(`❄️ A ${esc(got.name)}!<small>Every pet in it is ✨ Legendary. Tap it in 🐾 Pets to hatch it!</small>`, 7000, true);
      roomPane = "pets";
      buildRoomButtons();
      $("roomButtons").scrollTop = 0;
      return;
    }
    if (got.made) showMade(got.made, out.from);
    else if (got.coins) banner(`🎁 From ${esc(out.from)}: ${esc(got.name)}!<small>You had one already, so it turned into 🪙 ${got.coins} coins</small>`, 6000, true);
    else banner(`🎁 From ${esc(out.from)}: ${esc(got.name)}!<small>${got.kind === "wear" ? "Put it on in 🧢 Me" : "Put it in your home from 🏠 Home"}</small>`, 6000, true);
    buildRoomButtons();
  }
  /** 🎁 The present card from ✏️ Make (pixel_make.js), for a thing that came out of the wrapping. */
  function showMade(t, from) {
    const el = $("giftCard"), kind = t.kind || t.slot, k = (S.hang.made_kinds || {})[kind] || {icon: "🎁", do: "Use it"};
    mkGiftCard = {sort: kind, key: t.key};
    el.innerHTML = `<h3>🎁 A present from ${esc(from)}!</h3><canvas id="giftPic"></canvas>
      <p>${esc(from)} gave you ${esc(t.name)}${t.name === "Gingerbread" && kind === "snack" ? ". They iced it for you!" : t.name === "Snow globe" && t.code ? ". Put it in your home and tap it to make it snow!" : t.code ? ". They coded its tune! Put it in your home and tap it to hear it." : t.by && t.by !== from ? `. ${esc(t.by)} drew it!` : ". They drew it!"}</p>
      <div class="gift-row"><button class="gift-use" data-gift="use"><span>${k.icon}</span> ${esc(k.do)}</button>
      <button data-gift="thanks"><span>💕</span> Say thank you</button>
      <button data-gift="keep">Keep it for later</button></div>`;
    mkPictureInto($("giftPic"), t.art, 72);
    el.hidden = false;
  }
  async function down(i) {
    PalStage.SFX.wake();
    const out = await tap("lane", {do: "down", i});
    if (!out || out.error) { tipFor("Couldn't take it down. Please try again."); return; }
    took(out);
    buildRoomButtons();
  }
  /** ✏️ Make → 🎄 Hang it on a tree: off to Tree Lane, with this ornament ready to hang. */
  function armHang(key) {
    armed = key;
    if (!(roomStage.state.places || []).includes("lane")) { tipFor("Tree Lane is closed until next winter."); return; }
    tap("go", {name: "lane"}).then(out => { if (out && out.error) tipFor(out.error); });
    open(null);
  }

  $("roomButtons").addEventListener("click", e => {
    const b = e.target.closest("[data-lane-plant], [data-lane-kind], [data-lane-try], [data-lane-save], [data-lane-hang], [data-lane-down], [data-lane-open], [data-lane-chip], " +
                               "[data-lane-giving], [data-lane-wrap], [data-lane-give], [data-lane-buy], [data-lane-shake], [data-lane-unwrap], [data-snow-gift], " +
                               "[data-lane-craft], [data-lane-box], [data-lane-inside], [data-lane-icing], [data-lane-play], [data-lane-wrapit]");
    if (!b) return;
    const d = b.dataset;
    if (d.lanePlant) plant(d.lanePlant === "menorah" ? "menorah" : "tree");
    else if (d.laneKind) setKind(d.laneKind);
    else if (d.laneTry) tryIt(false);
    else if (d.laneSave) tryIt(true);
    else if (d.laneHang) hang(+d.laneTree, d.laneHang);
    else if (d.laneDown !== undefined) down(+d.laneDown);
    else if (d.laneOpen !== undefined) { PalStage.SFX.wake(); open(d.laneOpen ? +d.laneOpen : null); }
    else if (d.laneGiving !== undefined) { PalStage.SFX.wake(); giving = !!d.laneGiving; buyPick = null; buildRoomButtons(); $("roomButtons").scrollTop = 0; }
    else if (d.laneWrap) { wrap = d.laneWrap; hush = !!($("laneHush") && $("laneHush").checked); PalStage.SFX.play("click"); buildRoomButtons(); }
    else if (d.laneGive) give(d.laneGive, false);
    else if (d.laneBuy) {
      if (buyPick !== d.laneBuy) { buyPick = d.laneBuy; hush = !!($("laneHush") && $("laneHush").checked); PalStage.SFX.play("click"); buildRoomButtons(); return; }
      give(d.laneBuy, true);
    }
    else if (d.laneCraft !== undefined) {
      PalStage.SFX.wake();
      hush = !!($("laneHush") ? $("laneHush").checked : hush);
      crafting = d.laneCraft || null; note = ""; bad = false; craftArt = null; playing++;
      buildRoomButtons(); $("roomButtons").scrollTop = 0;
    }
    else if (d.laneIcing) {
      icingInk = d.laneIcing;
      document.querySelectorAll("#roomButtons [data-lane-icing]").forEach(b => b.setAttribute("aria-pressed", b.dataset.laneIcing === icingInk));
      PalStage.SFX.play("click");
    }
    else if (d.laneBox || d.laneInside) {
      craftWhat();             // keeps what's typed
      if (d.laneBox) boxColour = d.laneBox; else inside = d.laneInside;
      craftArt = null; PalStage.SFX.play("click"); buildRoomButtons();
    }
    else if (d.lanePlay) craftPlay();
    else if (d.laneWrapit) craftWrap();
    else if (d.laneShake) shake(+d.laneShake);
    else if (d.laneUnwrap) unwrap(+d.laneUnwrap);
    else if (d.snowGift) snowOpen(+d.snowGift);
    else if (d.laneChip) {          // a chip types its command where the cursor is
      const c = $(d.chipFor || "laneCode");
      if (!c) return;
      const at = c.selectionStart, text = d.laneChip + "\n";
      c.value = c.value.slice(0, at) + text + c.value.slice(c.selectionEnd);
      if (c.id === "laneCode") draft = c.value; else tune = c.value;
      c.focus(); c.setSelectionRange(at + text.length, at + text.length);
    }
  });
  let icingDown = false;
  $("roomButtons").addEventListener("pointerdown", e => {
    if (e.target.id !== "laneGinger") return;
    e.preventDefault();
    icingDown = true;
    if (e.target.setPointerCapture && e.isTrusted) e.target.setPointerCapture(e.pointerId);
    PalStage.SFX.play("click");
    iceAt(e);
  });
  $("roomButtons").addEventListener("pointermove", e => { if (icingDown && e.target.id === "laneGinger") iceAt(e); });
  ["pointerup", "pointercancel"].forEach(k => $("roomButtons").addEventListener(k, () => { icingDown = false; }));
  $("roomButtons").addEventListener("input", e => {
    if (e.target.id === "laneCode") draft = e.target.value;
    if (e.target.id === "laneTune") tune = e.target.value;
    if (e.target.id === "laneGlobeSay") globeWords = e.target.value;
  });

  /** The lane changed for everyone (a tree planted, decorated or given an ornament). */
  function changed(e) {
    roomStage.state.lane = e.lane;
    if (roomPane === "lane") load().then(() => { if (roomPane === "lane") buildRoomButtons(); });
    else if (!roomStage.state.laneMe) load();          // 🎁 a tree may have been planted for me (the teacher's presents)
  }
  /** 🎁 Present day, from the teacher: everyone can open everything. */
  function presentDay(e) {
    if (S.hang.winter) S.hang.winter.present_day = true;
    if (view) view.present_day = true;
    if (e && e.snow && S.hang.winter && S.hang.winter.gift) presentTime();      // ❄️ Snow Day: the big moment
    else banner(`🎁 It's Present day!<small>Open your presents under your tree in 🌲 Tree Lane</small>`, 7000, true);
    if (roomPane === "lane") load().then(() => { if (roomPane === "lane") buildRoomButtons(); });
  }

  // ---- ❄️ Snow Day's present: a big unwrap on top of everything ----------------------------------
  // Tap the box (it shakes harder each time), it bursts into snow, the ❄️ Snowflake egg pops out, tap
  // that until it hatches, and the big hatch reveal (pixel_pets.js hatchShow) takes over.
  const BOX_TAPS = 3;
  let sg = null;          // {gift, taps, stage: "box" | "egg" | "busy", egg}
  const sgEl = () => {
    let el = $("snowGift");
    if (!el) {
      el = document.createElement("div");
      el.id = "snowGift";
      el.setAttribute("role", "dialog");
      el.setAttribute("aria-label", "Your Snow Day present");
      document.body.appendChild(el);
      el.addEventListener("click", sgClick);
    }
    return el;
  };
  const FLAKES = Array.from({length: 26}, (_, i) => `<i style="left:${(i * 37) % 100}%;animation-delay:-${(i * 0.73) % 6}s;animation-duration:${5 + i % 5}s;font-size:${14 + (i * 7) % 22}px">❄</i>`).join("");
  function sgClose() {
    const el = $("snowGift");
    if (el) el.hidden = true;
    sg = null;
  }
  function sgPaint(words, sub) {
    const el = sgEl(), open = !!(S.hang.winter && S.hang.winter.present_day) || !!(view && view.present_day);
    el.hidden = false;
    const left = BOX_TAPS - sg.taps;
    el.className = "sg-" + sg.stage;
    el.innerHTML = `<div class="sg-flakes" aria-hidden="true">${FLAKES}</div><button class="sg-x" type="button" data-sg="close" aria-label="Close">✖</button>
      <div class="sg-card"><h2>${words || "❄️ Your Snow Day present! ❄️"}</h2><p class="sg-from">From your teacher</p>` +
      (sg.stage === "egg" ? `<button class="sg-egg" type="button" data-sg="egg" aria-label="Tap the egg"><canvas id="sgEgg"></canvas></button>`
        : `<button class="sg-box" type="button" data-sg="box" aria-label="Tap the present" style="--shake:${1 + sg.taps * .6}"><span class="sg-lid"></span><span class="sg-body"></span><span class="sg-bow">🎀</span></button>`) +
      `<p class="sg-say">${sub || (sg.stage === "egg" ? `Tap the egg to hatch it! <b>${(S.hang.pet_warm || 5) - (sg.egg ? sg.egg.warm : 0)}</b> more` : open ? `Tap it to open! <b>${left}</b>` : "🤫 Not yet! Your teacher says when it's Present day. Tap it to shake it!")}</p></div>`;
    if (sg.stage === "egg") eggPictureInto($("sgEgg"), "frost", sg.egg ? sg.egg.warm : 0, 12);
  }
  function snowOpen(id) {
    PalStage.SFX.wake();
    sg = {gift: id, taps: 0, stage: "box"};
    PalStage.SFX.play("ding");
    sgPaint();
  }
  async function sgClick(e) {
    const b = e.target.closest("[data-sg]");
    if (!b || !sg) return;
    const what = b.dataset.sg, at = b.getBoundingClientRect(), mid = {x: at.left + at.width / 2, y: at.top + at.height / 2};
    if (what === "close") { sgClose(); return; }
    if (what === "box" && sg.stage === "box") {
      if (!(S.hang.winter && S.hang.winter.present_day) && !(view && view.present_day)) {      // before Present day: it only wiggles
        b.classList.remove("sg-wiggle"); void b.offsetWidth; b.classList.add("sg-wiggle");
        PalStage.SFX.play("boing");
        sgPaint(null, ["Something cold is wiggling inside... ❄️", "It feels like an egg! 🥚", "Brrr! It's chilly! 🧊", "🤫 Wait for Present day!"][Math.floor(Math.random() * 4)]);
        return;
      }
      sg.taps += 1;
      PalStage.SFX.plink(2 + sg.taps * 2);
      Joy.party(10 + sg.taps * 12, mid);
      if (sg.taps < BOX_TAPS) { sgPaint(); return; }
      sg.stage = "busy";
      const out = await tap("lane", {do: "open", gift: sg.gift});
      if (!sg) return;
      if (!out || out.error) { sg.stage = "box"; sg.taps = 0; sgPaint("Oh!", esc(out ? out.error : "The computer didn't answer. Try again.")); return; }
      took(out);
      if (typeof petTake === "function") petTake({eggs: out.got.eggs});
      if (S.hang.winter) S.hang.winter.gift = null;
      const eggs = S.hang.eggs || [];
      sg.stage = "egg";
      sg.egg = eggs[eggs.length - 1];
      PalStage.SFX.play("fanfare");
      Joy.party(160, mid);
      sgPaint("❄️ A Snowflake egg! ❄️", `Every pet in it is <span class="sg-gold">✨ Legendary</span>! Tap the egg to hatch it! <b>${S.hang.pet_warm || 5}</b> more`);
      buildRoomButtons();
      return;
    }
    if (what === "egg" && sg.stage === "egg") {
      const eggs = S.hang.eggs || [], i = eggs.indexOf(sg.egg) >= 0 ? eggs.indexOf(sg.egg) : eggs.map(x => x.egg).lastIndexOf("frost");
      if (i < 0) { sgClose(); return; }
      sg.stage = "busy";
      b.classList.remove("sg-wiggle"); void b.offsetWidth; b.classList.add("sg-wiggle");
      PalStage.SFX.play("boing");
      const out = await tap("pet", {do: "warm", egg: i});
      if (!sg) return;
      sg.stage = "egg";
      if (!out || out.error) { sgPaint(null, esc(out ? out.error : "Try again.")); return; }
      petTake(out);
      PalStage.SFX.plink(3 + (sg.egg.warm || 0) * 2);
      Joy.party(8 + (sg.egg.warm || 0) * 8, mid);
      if (out.hatched) {
        sgClose();
        petNaming = -1;
        roomPane = "pets";
        buildRoomButtons();
        hatchShow(out.hatched, "frost");
        return;
      }
      sg.egg = (S.hang.eggs || [])[i] || sg.egg;
      sgPaint("❄️ A Snowflake egg! ❄️");
    }
  }
  /** 🎁 From anywhere: off to my tree, and open my present (or plant a tree to find it under). */
  async function myPresent() {
    PalStage.SFX.wake();
    const out = await tap("go", {name: "mytree"});
    if (out && out.error) { tipFor(out.error); return; }
    if (!myId()) { open("plant"); return; }
    open(myId());
    await load();
    const g = view && view.mine && (view.mine.gifts || []).find(g => g.wrap === "snow");
    if (g) snowOpen(g.id);
  }
  /** 🎁 Present day on Snow Day: a big card on every screen, one button to the present. */
  function presentTime() {
    sg = {gift: null, taps: 0, stage: "time"};
    const el = sgEl(), plant = S.hang.winter.gift === "plant";
    el.hidden = false;
    el.className = "sg-time";
    el.innerHTML = `<div class="sg-flakes" aria-hidden="true">${FLAKES}</div><button class="sg-x" type="button" data-sg="close" aria-label="Close">✖</button>
      <div class="sg-card"><h2>🎁 It's present time! 🎁</h2><p class="sg-from">Everyone can open their Snow Day present now</p>
      <button class="sg-go" type="button" data-sg="go">${plant ? "🌱 Plant my tree to find it" : "🎁 Open my present!"}</button></div>`;
    PalStage.SFX.play("fanfare");
    Joy.party(140);
    el.querySelector("[data-sg=go]").addEventListener("click", () => { sgClose(); myPresent(); });
  }
  return {click, open, pane, changed, armHang, presentDay, myPresent};
})();
