"use strict";
// 💡 Understanding, not just typing. Three small things in the guide about what code means:
//   👀 Try it first   before a new idea: tap one part of some code, and watch what changes
//   🤔 Which line?    before one line of a kind they know: pick it by what it does
//   labels            under the keys, what each piece of the line is for
// Nothing here can be failed, nothing is timed, and each one has a way past it.
// It uses pixel_page.js's view, stage and guide.

// ---- 👀 Try it first ------------------------------------------------------------------------
let tryDone = false, tryTapped = new Set(), tryOn = -1, tryWatched = false, tryTicket = 0, tryOops = "";
function graspReset() {
  tryDone = false; tryTapped = new Set(); tryOn = -1; tryWatched = false; tryTicket++; tryOops = "";
  pickDone = false; pickWrong = -1; pickEarly = false;
  xpOn = null;
}
function tryShowing() {
  return !!view && !!view.try_first && !tryDone && !view.best[0] && coachMode() === "type" && !$("code").value;
}
function paintTry(box) {
  const t = view.try_first, slot = tryOn < 0 ? "?" : t.choices[tryOn].slot;
  if (xpOn && xpOn.where !== "try") xpOn = null;
  // The whole code from the start, with the one part that changes in yellow.
  const code = [...`${t.before}${"\u0001"}${slot}${"\u0002"}${t.after}`.trimEnd().split("\n")];
  let inSlot = false;
  const paintLine = (line, n) => {
    let out = "", k = 0;
    for (const part of line.split(/([\u0001\u0002])/)) {
      if (part === "\u0001") inSlot = true;
      else if (part === "\u0002") inSlot = false;
      else if (part) out += inSlot ? `<mark>${esc(part)}</mark>` : xpCode(part, `${n}.${k++}`);
    }
    return out || " ";
  };
  box.innerHTML = stepList(["👀 Try it", "Type it", "▶ Show time!"], 0) +
    `<p class="try-new">📖 <b>New:</b> ${fmt(view.pip)}</p>
     <p class="coach-say">${tryWatched ? `💡 ${fmt(t.found)}`
       : tryTapped.size ? "👆 Now tap a different button. 👀 What does your pal do differently?"
       : `👆 Tap a button. It goes in the yellow <mark>?</mark> in the code. 👀 Then watch your pal.`} <button class="hear" data-coach="hear" title="Read this to me" aria-label="Read this to me">🔈</button></p>
     <div class="try-row">${t.choices.map((c, i) => `<button class="btn${i === tryOn ? " on" : ""}" data-coach="try" data-n="${i}" aria-pressed="${i === tryOn}">${tryTapped.has(i) ? "✓ " : ""}${esc(c.label)}${CHOICE_WORDS[c.label] ? ` <small>${CHOICE_WORDS[c.label]}</small>` : ""}</button>`).join("")}</div>` +
    `<div class="try-code">${code.map((l, i) => `<div data-try-line="${i + 1}">${paintLine(l, i)}</div>`).join("")}</div>` +
    xpCard("try") +
    (tryWatched ? `<p class="coach-next">👇 Next you type code like this yourself. Press <b>⌨️ Type it</b>.</p>` : "") +
    (tryOops ? `<p class="coach-oops soft" role="status">${fmt(tryOops)}</p>` : "") +
    `<div class="coach-row"><button class="btn${tryWatched ? " main" : ""}" data-coach="tryDone">${tryWatched ? "⌨️ Type it" : "Skip"}</button></div>`;
}
async function tryTap(n) {
  if (!tryShowing()) return;
  const card = view.try_first, level = mode, ticket = ++tryTicket;
  dropRun();
  tryOn = n;
  tryOops = "";
  paintCoach();
  StageSFX.wake();
  const out = await post("/pixel/try", {id: me, level, n}).catch(() => null);
  if (ticket !== tryTicket || view.try_first !== card || !tryShowing()) return;
  if (!out || out.error || !out.steps) {           // never stuck: they can always go on to typing
    tryOops = "That didn't work. Press Skip.";
    paintCoach();
    return;
  }
  resetStage();
  const all = await stage.play(out.steps, {onStep(s) {
    if (ticket !== tryTicket) return;
    document.querySelectorAll("[data-try-line]").forEach(el => el.classList.toggle("now", Number(el.dataset.tryLine) === s.line));
    const text = captionFor(s);
    if (text) $("caption").innerHTML = text;
  }});
  if (!all || ticket !== tryTicket) return;
  tryTapped.add(n);                                 // watched to the end, so the difference has been seen
  if (tryTapped.size >= 2) tryWatched = true;
  paintCoach();
}
function tryEnd() {
  tryDone = true;
  tryTicket++;
  dropRun();
  resetStage();
  $("caption").textContent = "Press Show time! to see your code run.";
  updateEditor();
  coachFocus();
}

// ---- 🔍 Tap a part of the code: what it means, in more words ------------------------------------
// In 👀 Try it and on the line to copy. One part at a time, and the typing box keeps the keys.
const CHOICE_WORDS = {"==": "the same", "!=": "not the same"};
let xpOn = null;        // {where, id, key, text}: the part that was tapped
const XP = {
  "(": ["Brackets", "Brackets <code>( )</code> come in twos, right after a command's name. What is between them is what the command uses. Nothing to use? Still type both: <code>jump()</code>"],
  ":": ["Colon", "The <code>:</code> goes at the end of a <code>for</code>, <code>if</code>, <code>while</code> or <code>def</code> line. It means: the next lines, pushed in, belong to me."],
  ",": ["Comma", "A comma goes between two things, so Python can tell where one stops and the next one starts."],
  "[": ["Square brackets", "A list goes inside <code>[ ]</code>, with a comma between the things. Right after a name, like <code>toys[0]</code>, they pick one thing out. 0 is the first one."],
  "{": ["Curly brackets", "<code>{ }</code> make a card of facts. Inside words that start with <code>f</code>, a name in <code>{ }</code> is swapped for what it keeps."],
  ".": ["Dot", "A dot joins a thing to something it can do, like <code>names.append(\"Mo\")</code>"],
  "=": ["One equals sign: keep", "One <code>=</code> keeps something in a name, like a box with a label on it. Later, the name gives it back. It does <b>not</b> ask a question. Asking needs two: <code>==</code>"],
  "==": ["Two equals signs: the same?", "<code>==</code> asks a question: are these two the same? Yes or no. It is the <code>=</code> key pressed 2 times. One <code>=</code> alone does not ask. It keeps something in a name."],
  "!=": ["! then =: not the same?", "<code>!=</code> asks: are these two <b>not</b> the same? It is 2 keys, one after the other: <code>!</code> then <code>=</code>. Read the <code>!</code> as the word <b>not</b>. So <code>mood != \"sad\"</code> is yes for happy, and no for sad. For <code>!</code> hold Shift and press 1."],
  ">": ["More than?", "<code>&gt;</code> asks: is the left one more than the right one? <code>7 &gt; 5</code> is yes. The open side points at the bigger one."],
  "<": ["Less than?", "<code>&lt;</code> asks: is the left one less than the right one? <code>3 &lt; 5</code> is yes. The open side points at the bigger one."],
  ">=": ["This much or more?", "<code>&gt;=</code> asks: is the left one more than the right one, or the same? <code>5 &gt;= 5</code> is yes."],
  "<=": ["This much or less?", "<code>&lt;=</code> asks: is the left one less than the right one, or the same? <code>5 &lt;= 5</code> is yes."],
  "+=": ["Add on", "<code>+=</code> adds to what the name already keeps. <code>points += 2</code> makes points 2 bigger."],
  "-=": ["Take away", "<code>-=</code> takes away from what the name keeps. <code>lives -= 1</code> makes lives 1 smaller."],
  "+": ["Plus", "<code>+</code> adds two numbers. With words, it sticks them together: <code>\"Hi \" + \"Mo\"</code> is Hi Mo."],
  "-": ["Minus", "<code>-</code> takes one number away from another."],
  "*": ["Times", "<code>*</code> is times: <code>3 * 2</code> is 6. With words, it says them again and again: <code>\"Ha\" * 3</code> is HaHaHa."],
  for: ["for: a loop", "<code>for</code> starts a loop. A loop does the pushed-in lines under it again and again, so you only type them once."],
  range: ["range: count", "<code>range</code> counts for the loop. <code>range(5)</code> goes round 5 times and counts 0, 1, 2, 3, 4. With two numbers, <code>range(1, 6)</code> counts 1 to 5. It stops just before the last number."],
  if: ["if: a question", "<code>if</code> asks a yes or no question. The pushed-in lines under it only happen when the answer is yes. When it is no, Python skips them."],
  elif: ["elif: or else if", "<code>elif</code> asks one more question, but only when the <code>if</code> above it said no."],
  else: ["else: if not", "<code>else</code> has no question. Its pushed-in lines happen when everything above it said no."],
  while: ["while: keep going", "<code>while</code> is a loop with a question. It does the lines under it again and again, for as long as the answer is yes."],
  def: ["def: a new command", "<code>def</code> makes your own command. The pushed-in lines under it are what it does. Nothing happens until you use its name lower down."],
  return: ["return: hand back", "<code>return</code> hands an answer back out of a command, so the code that used the command can keep it or say it."],
  break: ["break: stop the loop", "<code>break</code> stops the loop right away, even if there is more to go."],
  and: ["and: both", "<code>and</code> joins two questions. The answer is only yes when both of them are yes."],
  or: ["or: either one", "<code>or</code> joins two questions. One yes is enough."],
  not: ["not: flip it", "<code>not</code> turns a yes into a no, and a no into a yes."],
  True: ["True: yes", "<code>True</code> is Python's word for yes. It needs a big T."],
  False: ["False: no", "<code>False</code> is Python's word for no. It needs a big F."],
  len: ["len: how many", "<code>len( )</code> counts: how many things are in a list, or how many letters are in a word."],
  choice: ["choice: surprise pick", "<code>choice( )</code> picks one thing from a list by surprise. It can pick a different one every time."],
  randint: ["randint: surprise number", "<code>randint(1, 6)</code> picks a surprise number from 1 to 6, like a dice."],
  append: ["append: add to a list", "<code>.append( )</code> puts one more thing on the end of a list."],
  class: ["class: a plan", "<code>class</code> is a plan for a new kind of thing. Every thing made from it gets the same commands."],
  self: ["self: this one", "<code>self</code> means this one thing, the one the command is working for."],
};
XP[")"] = XP["("]; XP["]"] = XP["["]; XP["}"] = XP["{"];
const XP_NUM = {range: "This number is how many times the loop goes round. Make it bigger and it repeats more.",
  right: "This number is how many steps your pal walks.", left: "This number is how many steps your pal walks.",
  wait: "This number is how many seconds your pal waits."};
const XP_TEXT = {say: "Your pal says these words. You can change them to any words you like, as long as the <code>\" \"</code> stay around them."};
/** [name, words] for one part of a line, or null when there's nothing more to say about it. */
function xpInfo(key, text) {
  const [kind, on] = key.split("~"), t = esc(text);
  if (kind === "text") return ["Words in quote marks", `Words go inside quote marks <code>" "</code>. The marks tell Python: these are just words, not a command. ` +
    (XP_TEXT[on] || (TEXT_WORDS[on] ? `Here the word picks ${TEXT_WORDS[on]}. It has to be one that <code>${on}()</code> knows.` : "")) + ` For <code>"</code> hold Shift and press the ' key.`];
  if (kind === "num") return ["A number", (XP_NUM[on] || "A number.") + " Numbers never have quote marks around them."];
  if (kind === "loopvar") return [`${text}: the loop's name`, `<code>${t}</code> is a name the loop uses. Each time round it keeps the next one: the next number, or the next thing in the list. The lines under the loop can use it.`];
  if (kind === "in") return on === "for" ? ["in", "<code>in</code> goes between the loop's name and what the loop goes through."]
    : ["in: is it there?", "<code>in</code> asks: is this thing in the list? Yes or no."];
  if (kind === "cmd") return [`${text}( ): a command`, `<code>${t}</code> is a command: something your pal can do. ${WORDS[text] || ""} Always put <code>( )</code> right after its name.`];
  if (kind === "mine") return [`${text}: a new command's name`, `<code>${t}</code> is the name of a command made in this code with <code>def</code>. You can pick any name. Using the name lower down does its lines.`];
  if (kind === "name") return [`${text}: a name`, `<code>${t}</code> is a made-up name. It keeps something, so the code can use it again later. Spell it the same way every time.`];
  return XP[kind] || null;
}
/** A line of code in parts: [text, the key of what to say about it or ""]. Every letter is in one part. */
function xpParts(line) {
  const out = [], calls = [], loop = /^\s*for\b/.test(line);
  let last = "";
  for (const t of line.match(/\s+|f?"(?:[^"\\]|\\.)*"|f?'(?:[^'\\]|\\.)*'|\d+|[A-Za-z_]\w*|[=!<>+\-*]=|\S/g) || []) {
    const call = calls[calls.length - 1] || "";
    let key = "";
    if (t === "(") calls.push(last);
    else if (t === ")") calls.pop();
    if (!t.trim()) key = "";
    else if (/^f?["']/.test(t)) key = `text~${call}`;
    else if (/^\d/.test(t)) key = `num~${call}`;
    else if (t === "in") key = `in~${loop ? "for" : "if"}`;
    else if (Object.hasOwn(XP, t)) key = t;
    else if (/^[A-Za-z_]/.test(t)) key = last === "for" ? "loopvar" : last === "def" ? "mine" : Object.hasOwn(WORDS, t) ? "cmd" : "name";
    if (t.trim()) last = t;
    out.push([t, key]);
  }
  return out;
}
const xpAttr = (key, text, id) => ` data-xp="${esc(key)}" data-xt="${esc(text)}" data-xi="${id}"`;
/** Code with its colours, and every part that has more to say can be tapped. */
function xpCode(code, id) {
  return xpParts(code).map(([t, key], i) => {
    const inner = paintCode(t).replace(/\n$/, "");
    return key ? `<span class="xp${xpOn && xpOn.id === `${id}.${i}` ? " xp-on" : ""}"${xpAttr(key, t, `${id}.${i}`)}>${inner}</span>` : inner;
  }).join("");
}
/** The same for the line to copy, whose parts are cut up its own way: what to say about the letter at each place. */
function xpAt(line) {
  const at = [];
  let n = 0;
  for (const [t, key] of xpParts(line)) { for (let i = 0; i < t.length; i++) at[n + i] = key && {key, text: t, id: `ease.${n}`}; n += t.length; }
  return at;
}
/** Under the code: what the tapped part means, or a line saying parts can be tapped. */
function xpCard(where) {
  const info = xpOn && xpOn.where === where && xpInfo(xpOn.key, xpOn.text);
  if (!info) return `<p class="xp-tip">🔍 Tap any part of the code to see what it means.</p>`;
  return `<div class="xp-card" role="status"><b>🔍 ${esc(info[0])}</b> <button class="hear" data-coach="hear" title="Read this to me" aria-label="Read this to me">🔈</button><button class="xp-x" data-xp-close="1" aria-label="Close">✕</button><p>${info[1]}</p></div>`;
}
document.addEventListener("click", e => {
  const part = e.target.closest && e.target.closest("#coach [data-xp]"), shut = e.target.closest && e.target.closest("#coach [data-xp-close]");
  if (!part && !shut) return;
  xpOn = shut || (xpOn && xpOn.id === part.dataset.xi) ? null
    : {where: part.closest(".try-code") ? "try" : `ease${$("code").value.split("\n").length - 1}`, id: part.dataset.xi, key: part.dataset.xp, text: part.dataset.xt};
  paintCoach();
  coachFocus();
});

// ---- 🤔 Which line? -------------------------------------------------------------------------
let pickDone = false, pickWrong = -1, pickEarly = false;
function pickShowing() {
  const p = view && view.pick;
  if (!p || pickDone || view.best[0] || coachMode() !== "type" || tryShowing()) return false;
  const lines = $("code").value.split("\n"), before = coachTarget().split("\n").slice(0, p.line).join("\n");
  return lines.length - 1 === p.line && !lines[p.line].trim() && lines.slice(0, p.line).join("\n") === before;
}
function paintPick(box, names) {
  const p = view.pick, right = pickWrong >= 0;
  box.innerHTML = stepList(names, p.line) +
    `<p class="coach-say">🤔 Which one? <b class="want">${fmt(p.want)}</b> <button class="hear" data-coach="hear" title="Read this to me" aria-label="Read this to me">🔈</button></p>
     <div class="pick-row">${p.choices.map((c, i) => `<button class="pick-code" data-coach="pick" data-n="${i}"${i === pickWrong ? " disabled" : ""}>${c.split("\n").map(l => paintCode(l).trimEnd()).join("\n")}</button>`).join("")}</div>` +
    (right ? `<p class="coach-oops soft" role="status">That is: <b>${fmt(p.does)}</b>. Tap the other one!</p>`
      : pickEarly ? `<p class="coach-oops soft" role="status">👆 Tap one first. Or press Skip.</p>` : "") +
    `<div class="coach-row"><button class="btn" data-coach="pickSkip">Skip</button></div>`;
}
function pickTap(n) {
  if (!pickShowing()) return;
  const p = view.pick;
  if (pickWrong < 0) post("/pixel/picked", {id: me, level: mode, n}).catch(() => null);      // only the first one tells the teacher anything
  if (n !== p.right) { pickWrong = n; pickEarly = false; paintCoach(); return; }
  pickEnd("✅ Yes! Now type it.");
}
function pickEnd(said) {
  pickDone = true;
  easeSaid = said;
  updateEditor();
  coachFocus();
}
/** A key or Show time! while one of these cards is up. True if it was dealt with. */
function graspHolds(e) {
  if (e && (e.ctrlKey || e.metaKey || e.altKey || e.key === "Tab" || e.key === "Shift")) return false;
  if (tryShowing()) {                                // a key is often just habit, so it doesn't close the card: it points at it
    if (e) e.preventDefault();
    if (!e || e.key.length === 1 || e.key === "Enter") { tryOops = tryWatched ? "👇 Press the pink button." : "👆 Tap one first. Or press Skip."; paintCoach(); }
    return true;
  }
  if (!pickShowing()) return false;
  if (e && e.key === "Backspace") return false;
  if (e) e.preventDefault();
  if (!e || e.key.length === 1 || e.key === "Enter") { pickEarly = true; paintCoach(); }
  return true;
}

// ---- What each piece is for, under its keys ----------------------------------------------------
const PIECE_WORDS = {say: "talk", right: "walk right", left: "walk left", feel: "face", wait: "wait", wear: "put on", pet: "bring a pet",
  pet_trick: "pet does a trick", look: "eyes look", note: "sing", for: "repeat", if: "only if", elif: "or only if", else: "if not", while: "keep going while",
  def: "new command", return: "hand back", range: "count", len: "how many", choice: "surprise pick", randint: "surprise number",
  clicks: "clicks so far", x: "pal's spot", append: "add to the list", upper: "BIG letters", and: "both", or: "either one"};
const NUMBER_WORDS = {right: "step", left: "step", range: "time"};        // said with the number: 5 times
const TEXT_WORDS = {say: "the words", feel: "which face", wear: "which one", pet: "which pet", pet_trick: "which trick", look: "which way", note: "which note"};
/** A guide line in pieces: [text, what it's for or ""]. Every letter of the line is in one piece. */
function linePieces(line) {
  const out = [], calls = [];
  let last = "";
  for (const t of line.match(/\s+|f?"(?:[^"\\]|\\.)*"|f?'(?:[^'\\]|\\.)*'|\d+|[A-Za-z_]\w*|[=!<>+\-*]=|\S/g) || []) {
    const call = calls[calls.length - 1] || "", two = /^\s*for .*range\(\d+\):/.test(line);
    let words = "";
    if (t === "(") calls.push(last);
    else if (t === ")") calls.pop();
    else if (/^f?["']/.test(t)) words = TEXT_WORDS[call] || "";
    else if (/^\d/.test(t)) words = NUMBER_WORDS[call] && (call !== "range" || two) ? `${t} ${NUMBER_WORDS[call]}${t === "1" ? "" : "s"}` : "";
    else if (t === "=") words = "keeps";
    else if (t === "==") words = "same?";
    else if (t === "!=") words = "not the same?";
    else if (t === "+=") words = "add";
    else words = t in PIECE_WORDS && (t !== "range" || !two) && Object.hasOwn(PIECE_WORDS, t) ? PIECE_WORDS[t] : "";
    if (t.trim()) last = t;
    out.push([t, words]);
  }
  // A label is wider than a lone 5, so its brackets go in the same piece: ( 5 ) has room for "5 times".
  for (let i = out.length - 2; i > 0; i--) {
    if (/^["'\d]/.test(out[i][0]) && out[i][1] && out[i - 1][0] === "(" && out[i + 1][0] === ")") out.splice(i - 1, 3, [`(${out[i][0]})`, out[i][1]]);
  }
  return out;
}
/** The keys of a line, in pieces. A label shows once its piece is reached, and its room is kept till then, so nothing jumps. */
function pieceKeys(line, typed, tile) {
  let at = 0;
  const labels = !!view.grasp;
  return linePieces(line).map(([text, words]) => {
    const from = at, keys = [...text].map(ch => tile(ch, at++)).join("");
    if (!labels) return keys;
    const on = typed >= from && typed < at, seen = typed >= from;
    return words ? `<span class="piece${on ? " on" : ""}"><span>${keys}</span><small>${seen ? esc(words) : "&nbsp;"}</small></span>` : keys;
  }).join("");
}

// ---- 🐢 Show me slowly: after a guess that wasn't it, the same show again, counted out loud ----------
let lastShow = null;
function keepShow(out) { lastShow = {steps: out.steps, out, level: mode, code: $("code").value}; }
function slowButton() { return ` <button class="btn" data-why-slow="1">🐢 Show me slowly</button>`; }
async function showSlowly() {
  if (running || !lastShow || lastShow.level !== mode || $("code").value !== lastShow.code) return;
  const won = !$("win").hidden;            // the win card comes back after, with its gift still on it
  $("win").hidden = true;
  const show = lastShow, seen = {};
  stopPokes();
  running = true;
  const ticket = ++runTicket;
  paintCoach();
  $("runButton").disabled = true;
  $("palSelect").disabled = true;
  $("doRow").classList.add("playing");
  resetStage();
  stage.slow(true);
  await stage.play(show.steps, {onStep(s) {
    setRunLine(s.line);
    const text = captionFor(s);
    if (!text) return;
    seen[s.do] = (seen[s.do] || 0) + 1;
    $("caption").innerHTML = text + (seen[s.do] > 1 || show.steps.filter(o => o.do === s.do).length > 1 ? ` <b class="count">${seen[s.do]}</b>` : "");
  }});
  stage.slow($("slow").getAttribute("aria-pressed") === "true");
  if (ticket !== runTicket) return;
  finishRun();
  setRunLine(0);
  listenForPokes(show.out);
  if (won) $("win").hidden = false;
}
