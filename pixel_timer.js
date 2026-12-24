// ⏱️ The class timer (server.py pixel_timer): the teacher picks how long, and what comes next.
// Every screen shows a small ring that empties, a gentle word at 2 minutes and at 30 seconds,
// then a friendly note with one button to go. Nothing is closed or moved by force: changing
// what you're doing is easier when you can see it coming.
const ClassTimer = (() => {
  const THEN = {hang: ["🎉", "Hang out time", "🎉 Go hang out", "hang"], code: ["💻", "Coding time", "💻 Go to Code", "stage"],
                stop: ["🧹", "Time to pack up", "", ""]};
  let t = null, endsAt = 0, said = {}, tick = 0;
  const chip = $("timerChip");
  const note = document.createElement("div");
  note.id = "timerNote";
  note.hidden = true;
  document.body.appendChild(note);
  function paint() {
    if (!t) { chip.hidden = true; return; }
    const left = Math.max(0, Math.ceil((endsAt - Date.now()) / 1000)), [icon] = THEN[t.then] || ["⏱️"];
    chip.hidden = false;
    const part = t.of ? left / t.of : 0;
    chip.style.setProperty("--part", `${Math.round(part * 360)}deg`);
    chip.querySelector("b").textContent = left ? `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}` : "0:00";
    chip.querySelector("i").textContent = icon;
    chip.classList.toggle("soon", left > 0 && left <= 120);
    const [, words] = THEN[t.then] || ["", ""];
    chip.title = left ? `${words} in ${Math.ceil(left / 60)} minute${left > 60 ? "s" : ""}` : `${words}!`;
    if (left <= 120 && left > 30 && !said[120]) { said[120] = true; if (t.of > 150) gentle(`⏱️ 2 minutes left<small>Then: ${words}</small>`); }
    else if (left <= 30 && left > 0 && !said[30]) { said[30] = true; gentle(`⏱️ 30 seconds<small>Finish what you're doing. Then: ${words}</small>`); }
    else if (!left && !said[0]) { said[0] = true; timeUp(); }
  }
  function gentle(html) {
    if (typeof banner === "function") banner(html, 4000, true);
    if (typeof StageSFX !== "undefined" && StageSFX.plink) StageSFX.plink(4);
  }
  function timeUp() {
    const [icon, words, button, view] = THEN[t.then] || THEN.stop;
    note.innerHTML = `<b>${icon} ${words}!</b>${t.then === "stop" ? "<small>Great work today! 🌟</small>" : ""}` +
      (button ? `<button class="btn main" data-timer-go="${view}">${button}</button>` : "") + `<button class="btn" data-timer-ok="1">OK</button>`;
    note.hidden = false;
    if (typeof StageSFX !== "undefined" && StageSFX.plink) { StageSFX.plink(5); setTimeout(() => StageSFX.plink(8), 250); }
  }
  note.addEventListener("click", e => {
    const go = e.target.closest("[data-timer-go]");
    if (go && typeof showView === "function") showView(go.dataset.timerGo);
    if (go || e.target.closest("[data-timer-ok]")) note.hidden = true;
  });
  function update(view) {
    if (!view) {
      if (t) { t = null; paint(); }
      return;
    }
    if (!t || t.n !== view.n) { said = {}; note.hidden = true; if (view.left > 120) said = {}; else if (view.left > 30) said = {120: true}; else if (view.left > 0) said = {120: true, 30: true}; }
    t = view;
    endsAt = Date.now() + view.left * 1000;
    paint();
    if (!tick) tick = setInterval(() => { if (t) paint(); }, 1000);
  }
  return {update};
})();

// ❄️ Freeze and 🕐 the hour in blocks (server.py hush_view), asked every 3 seconds.
// Freeze covers the whole page with 👀 Eyes on the teacher: no clicks or keys get through, and
// nothing on the page is touched, so a student's work is just where they left it.
// The blocks are the class as 6 boxes: the teacher's start and length (11:30, 30 minutes = 5 each),
// or else the clock's hour (10 each). A box colours in as its minutes pass, so the empty boxes
// are the time left, without reading a clock.
const ClassHush = (() => {
  const cover = document.createElement("div");
  cover.id = "freezeCover";
  cover.hidden = true;
  cover.setAttribute("role", "alertdialog");
  cover.setAttribute("aria-label", "Eyes on the teacher");
  cover.tabIndex = -1;
  cover.innerHTML = `<div><b>👀 Eyes on the teacher</b><small>Hands off the keyboard and mouse. Your work is safe, just as you left it.</small></div>`;
  document.body.appendChild(cover);
  const strip = document.createElement("span");
  strip.id = "hourBlocks";
  strip.className = "hour-blocks";
  strip.hidden = true;
  strip.setAttribute("role", "img");
  strip.innerHTML = `${"<i><s></s></i>".repeat(6)}<b></b>`;
  const bar = document.querySelector(".bar");     // the places go left, the blocks at the far right
  if (bar) bar.append(strip);
  let frozen = false, blocks = false, at = "";
  const admin = () => typeof S !== "undefined" && S && S.you && S.you.admin;     // 👑 ej's own account is never frozen
  function stop(e) {
    if (!frozen) return;
    e.preventDefault();
    e.stopImmediatePropagation();
  }
  for (const kind of ["keydown", "keyup", "keypress", "wheel", "contextmenu"]) window.addEventListener(kind, stop, {capture: true, passive: false});
  function freeze(on) {
    on = on && !admin();
    if (on === frozen) return;
    frozen = on;
    cover.hidden = !on;
    document.body.classList.toggle("frozen", on);
    if (on) {
      if (document.activeElement && document.activeElement !== document.body) document.activeElement.blur();      // the Arcade game too
      cover.focus();
      if ("speechSynthesis" in window) speechSynthesis.cancel();
    }
  }
  function paintBlocks() {
    strip.hidden = !blocks;
    if (!blocks) return;
    // The teacher's start and length (11:30 for 30 minutes), or else the clock's hour
    const now = new Date(), clock = now.getHours() * 60 + now.getMinutes() + now.getSeconds() / 60;
    const [start, mins] = blocksAt(clock), into = Math.max(0, Math.min(mins, clock - start)), each = mins / 6;
    strip.querySelectorAll("i").forEach((box, n) => {
      const part = Math.max(0, Math.min(1, (into - n * each) / each));
      box.querySelector("s").style.width = `${Math.round(part * 100)}%`;
      box.classList.toggle("now", part > 0 && part < 1);
    });
    const left = Math.ceil(mins - into), size = Math.round(each * 10) / 10;
    strip.querySelector("b").textContent = now.toLocaleTimeString([], {hour: "numeric", minute: "2-digit"});
    strip.title = `${left} minute${left === 1 ? "" : "s"} left${at ? "" : " in this hour"}. Each box is ${size} minutes. Empty boxes are the time left.`;
    strip.setAttribute("aria-label", strip.title);
  }
  function blocksAt(clock) {
    const [start, mins] = at.split("/"), [h, m] = (start || "").split(":").map(Number);
    if (!start || isNaN(h)) return [Math.floor(clock / 60) * 60, 60];
    return [h * 60 + (m || 0), Number(mins) || 60];
  }
  function ask() {
    const app = document.getElementById("app");
    if (document.hidden || (app && app.hidden)) return;
    fetch("/pixel/hush").then(r => r.json()).then(o => {
      freeze(!!o.freeze);
      const was = `${blocks}${at}`;
      blocks = !!o.blocks; at = o.blocks_at || "";
      if (`${blocks}${at}` !== was) paintBlocks();
      if (typeof bugDaySync === "function") bugDaySync(o.bug_day || null);       // 🐛
      if (typeof classPuzzleSync === "function") classPuzzleSync(o.class_puzzle || null);       // 🧩
      if (o.symbol_race && typeof Symbols !== "undefined") Symbols.race(...o.symbol_race);     // ⌨️
    }).catch(() => {});
  }
  setInterval(ask, 3000);
  setInterval(paintBlocks, 15000);
  setTimeout(ask, 800);
  document.addEventListener("visibilitychange", ask);
  return {ask, get frozen() { return frozen; }};
})();
