// 📸 Class photo: anyone outside presses 📸 Class photo, friends tap Get in the photo, and everyone
// in it goes to the 📸 Photo studio and lines up in front of the green screen. They pick a pose at
// the top of the picture and can change the backdrop; when the countdown ends there's a flash.
// Everyone in it gets the picture to keep, and it goes in a frame on the 🖼️ Photo wall next door:
// tap the wall for all the class's photos. The teacher's 📸 Class photo works the same way.
"use strict";

const PHOTO_POSES = [["peace", "✌️", "Peace"], ["star", "🌟", "Star"], ["cool", "😎", "Cool"], ["silly", "🤪", "Silly"],
                     ["love", "💖", "Love"], ["strong", "💪", "Strong"], ["wow", "😮", "Wow"], ["shy", "🙈", "Shy"]];
const BACKDROP_WORDS = {green: "🟩 Green screen", beach: "🏖️ Beach", space: "🚀 Space", rainbow: "🌈 Rainbow", castle: "🏰 Castle", sea: "🐠 Under the sea", dino: "🦖 Dino land"};      // pixel.py STUDIO_BACKDROPS
let photoNow = null, photoEnds = 0, photoTimer = 0, photoKept = null;

// The button that starts one, for 👋 Do (`big` buttons) and 🎯 Games (wide buttons).
const photoButtonHtml = wide => wide
  ? `<button class="wide" data-photo="start"><b>📸 Class photo</b><small>In the Photo studio · friends get in · strike a pose · flash!</small></button>`
  : `<button data-photo="start"><span>📸</span>Class photo<small>In the Photo studio: friends get in, strike a pose, then flash!</small></button>`;

// The bar along the top of the picture while a photo is getting ready.
function paintPhotoBar(photo) {
  const bar = $("photoBar");
  photoNow = photo || null;
  if (!photo) {
    bar.hidden = true; bar.innerHTML = ""; bar.dataset.html = "";
    clearInterval(photoTimer); photoTimer = 0;
    return;
  }
  photoEnds = performance.now() + photo.left * 1000;
  const html = photo.in
    ? `<div class="photo-head">📸 Strike a pose! <b class="photo-left"></b></div>` +
      `<div class="photo-poses">${PHOTO_POSES.map(([key, icon, word]) =>
        `<button type="button" data-photo-pose="${key}" aria-pressed="${photo.pose === key}"><span>${icon}</span>${word}</button>`).join("")}` +
        `<button type="button" class="photo-back" data-photo="backdrop"><span>🎬</span>Backdrop</button></div>`
    : `<div class="photo-head">📸 ${photo.by ? `<b>${esc(photo.by)}</b> is taking` : "It's time for"} a class photo! <b class="photo-left"></b></div>` +
      `<button type="button" class="photo-join" data-photo="join">🙋 Get in the photo!</button>`;
  if (bar.dataset.html !== html) { bar.innerHTML = html; bar.dataset.html = html; }
  bar.hidden = false;
  photoTick();
  if (!photoTimer) photoTimer = setInterval(photoTick, 200);
}
function photoTick() {
  const left = Math.max(0, Math.ceil((photoEnds - performance.now()) / 1000)), el = $("photoBar").querySelector(".photo-left");
  if (el) el.textContent = left > 3 ? `${left}` : left ? `${left}…` : "Cheese!";
  $("photoBar").classList.toggle("soon", left <= 3);
}
// What a tap changed shows straight away; the next poll says the same.
const photoLocal = change => photoNow && paintPhotoBar(Object.assign({}, photoNow, change, {left: Math.max(0, (photoEnds - performance.now()) / 1000)}));

function photoDo(what, more = {}) {
  PalStage.SFX.wake();
  tap("photo", Object.assign({do: what}, more)).then(out => {
    if (!out) return;
    if (out.error) { tipFor(out.error, 4000); return; }
    if (what === "start") paintPhotoBar({by: "", in: true, pose: null, left: out.seconds, count: 1});
    else if (what === "join") { photoLocal({in: true}); PalStage.SFX.play("pop"); }
    else if (what === "pose") photoLocal({pose: more.name});
    else if (what === "backdrop") { PalStage.SFX.play("pop"); tipFor(`🎬 ${BACKDROP_WORDS[out.name] || "A new backdrop"}! Click the screen for the next one.`, 3000); }
  });
}
$("photoBar").addEventListener("click", e => {
  const pose = e.target.closest("[data-photo-pose]"), go = e.target.closest("[data-photo]");
  if (pose) photoDo("pose", {name: pose.dataset.photoPose});
  else if (go) photoDo(go.dataset.photo);
});
$("roomButtons").addEventListener("click", e => {
  const b = e.target.closest("[data-photo]");
  if (b && !b.disabled) photoDo(b.dataset.photo);
});

// 📸 The flash. Everyone in the photo gets the picture from their own screen.
function photoEvent(e) {
  if (e.style === "ready") { PalStage.SFX.play("ding"); return; }
  paintPhotoBar(null);
  const flash = document.createElement("div");
  flash.className = "photo-flash";
  $("roomHost").appendChild(flash);
  flash.animate([{opacity: 1}, {opacity: 0}], {duration: 800, easing: "ease-out"}).onfinish = () => flash.remove();
  PalStage.SFX.play("click");
  setTimeout(() => PalStage.SFX.play("chime"), 120);
  if (!(e.who || []).includes(roomInfo && roomInfo.you)) { tipFor("📸 Click! Your friends took a class photo.", 4000); return; }
  const caption = e.caption || "📸 Our class photo";
  photoKept = photoShoot(caption);
  if (e.keep) photoSendIn(e.keep, photoKept, e.maker === roomInfo.you);
  showPhotoCard(photoKept.toDataURL("image/png"), caption, e.keep ? `📌 It goes up on the 🖼️ Photo wall, next to the studio!` : "");
}
// The card over the picture: the photo, a line under it, 💾 Save and Close.
function showPhotoCard(src, caption, note, file) {
  const card = $("photoCard");
  card.dataset.file = file || "";
  card.innerHTML = `<div class="photo-print"><img alt="${esc(caption)}" src="${esc(src)}"></div>` + (note ? `<p class="photo-note">${note}</p>` : "") +
    `<div class="photo-row"><button type="button" class="photo-save" data-photo-save="1">💾 Save my photo</button>` +
    (roomPane === "photos" ? "" : `<button type="button" data-photo-all="1">📸 All our photos</button>`) + `<button type="button" data-photo-close="1">Close</button></div>`;
  card.hidden = false;
}
// 📌 Sends the picture in for the Photo wall. One screen in the photo is asked to; the others
// wait a moment and send theirs only if the board still doesn't have it.
function photoSendIn(n, shot, first) {
  const small = document.createElement("canvas"), k = Math.min(1, 960 / shot.width);
  small.width = Math.round(shot.width * k); small.height = Math.round(shot.height * k);
  const g = small.getContext("2d");
  g.drawImage(shot, 0, 0, small.width, small.height);
  const img = small.toDataURL("image/jpeg", .85);
  const send = () => tap("photo", {do: "keep", n, img});
  if (first) send();
  else setTimeout(() => { if (!((roomStage && roomStage.state.photos) || []).some(p => p.n === n)) send(); }, 4000 + Math.random() * 3000);
}
// The picture on this screen, with the name tags drawn in and the caption along the bottom.
function photoShoot(caption) {
  const host = $("roomHost").getBoundingClientRect(), k = 2, sceneH = Math.round(host.height * k), bandH = 30 * k;
  const out = document.createElement("canvas");
  out.width = Math.round(host.width * k); out.height = sceneH + bandH;
  const g = out.getContext("2d");
  g.imageSmoothingEnabled = false;
  for (const cv of [$("hangBack"), $("roomCanvas")]) g.drawImage(cv, 0, 0, out.width, sceneH);
  g.font = `800 ${13 * k}px ui-rounded, system-ui, sans-serif`;
  g.textAlign = "center"; g.textBaseline = "middle";
  for (const tag of $("roomHost").querySelectorAll(".tag")) {
    const r = tag.getBoundingClientRect();
    if (!r.width || getComputedStyle(tag).display === "none") continue;
    const x = (r.left - host.left + r.width / 2) * k, y = (r.top - host.top + r.height / 2) * k, w = g.measureText(tag.textContent).width + 14 * k;
    g.fillStyle = "#fffdf6e8"; g.beginPath(); g.roundRect(x - w / 2, y - 10 * k, w, 20 * k, 8 * k); g.fill();
    g.fillStyle = "#2c5352"; g.fillText(tag.textContent, x, y);
  }
  g.fillStyle = "#fffdf6"; g.fillRect(0, sceneH, out.width, bandH);
  g.font = `800 ${15 * k}px ui-rounded, system-ui, sans-serif`;
  g.fillStyle = "#2c5352"; g.fillText(caption, out.width / 2, sceneH + bandH / 2);
  return out;
}
$("photoCard").addEventListener("click", e => {
  const file = $("photoCard").dataset.file;
  if (e.target.closest("[data-photo-save]") && (file || photoKept)) {
    const a = document.createElement("a");
    a.href = file || photoKept.toDataURL("image/png");
    a.download = file ? `class-photo-${file.match(/\d+/)[0]}.jpg` : `class-photo-${new Date().toISOString().slice(0, 10)}.png`;
    a.click();
  } else if (e.target.closest("[data-photo-all]")) { closePhotoCard(); openPhotoPane(); }
  else if (e.target.closest("[data-photo-close]")) closePhotoCard();
});
function closePhotoCard() { $("photoCard").hidden = true; $("photoCard").innerHTML = ""; }

// ---- 📸 All our photos: the album behind the Photo wall -- -------------------------------------
let photoAlbum = null, photoMineOnly = false;
function openPhotoPane() {
  roomPane = "photos";
  buildRoomButtons();
  $("roomButtons").scrollTop = 0;
}
function buildPhotoPane(box) {
  if (!photoAlbum) box.innerHTML = `<p class="me-note">📸 Getting the photos…</p>`;
  tap("photo", {do: "album"}).then(out => {
    if (!out || !out.ok || roomPane !== "photos") return;
    photoAlbum = out.photos;
    paintPhotoPane($("roomButtons"));
  });
  if (photoAlbum) paintPhotoPane(box);
}
function paintPhotoPane(box) {
  const all = photoAlbum || [], mine = all.filter(p => p.me), shown = photoMineOnly ? mine : all;
  box.innerHTML = `<p class="me-note">📸 The class photos, newest first. Tap one to see it big and 💾 save it.</p>` +
    (all.length ? `<div class="photo-pick"><button type="button" data-photo-mine="0" aria-pressed="${!photoMineOnly}">All (${all.length})</button>` +
      `<button type="button" data-photo-mine="1" aria-pressed="${photoMineOnly}">⭐ With me (${mine.length})</button></div>` : "") +
    (shown.length ? shown.map(p => `<button type="button" class="photo-thumb" data-photo-n="${p.n}">` +
        `<img alt="${esc(p.caption)}" src="/pixel/photo/${p.n}.jpg" loading="lazy">` +
        `<small>${p.me ? "⭐ You're in it · " : ""}${esc(p.names.join(", "))}</small></button>`).join("")
      : `<p class="me-note">${all.length ? "You're not in a photo yet. " : "No photos yet! "}Press 📸 Class photo in 👋 Do, and ask friends to get in.</p>`);
}
$("roomButtons").addEventListener("click", e => {
  const pick = e.target.closest("[data-photo-mine]"), shot = e.target.closest("[data-photo-n]");
  if (pick) { photoMineOnly = pick.dataset.photoMine === "1"; paintPhotoPane($("roomButtons")); }
  else if (shot) {
    const p = (photoAlbum || []).find(x => x.n === +shot.dataset.photoN);
    if (p) showPhotoCard(`/pixel/photo/${p.n}.jpg`, p.caption, p.me ? "⭐ You're in this one!" : "", `/pixel/photo/${p.n}.jpg`);
  }
});
