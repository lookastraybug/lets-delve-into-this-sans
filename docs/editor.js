// A plain-text editor that breaks its own lines.
// Browsers decide where to wrap by measuring words one at a time, but this font changes words depending on
// their neighbours. So lines are measured whole here, and each one is laid out as its own block.
const src = document.getElementById("src"), page = document.getElementById("page"), was = document.getElementById("was"), flip = document.getElementById("flip"), KEY = "delve.text";
const FAMILY = `"Let's Delve Into This Sans"`;
let text = "This is a test. I think the font is good, but my boss said the idea is bad.";
try { text = localStorage.getItem(KEY) ?? text } catch {}
let lines = [], original = false, composing = false;      // lines: {el, at, s} at = offset of the line in text

// ---- layout
const pen = document.createElement("canvas").getContext("2d");
const probe = document.createElement("span");
probe.ariaHidden = "true"; probe.style.cssText = `position:fixed;left:0;top:0;white-space:pre;visibility:hidden;font-family:${FAMILY};font-feature-settings:"calt" 1`;
const byCanvas = s => pen.measureText(s).width;
const byPage = s => { probe.textContent = s; return probe.getBoundingClientRect().width };
// Safari's canvas sees a line the way it is painted, Chrome's page layout does. "a lot" is one swap, so whichever
// method gives it a different width from its two words is the one to trust.
let ruler = byPage;
const choose = () => {
  const whole = f => Math.abs(f("a lot") - f("a") - f(" ") - f("lot")) > 1;
  ruler = whole(byPage) || !whole(byCanvas) ? byPage : byCanvas;
};
let widths = new Map(), broken = new Map(), font = "", room = 0;
const width = s => {
  s = s.trimEnd();
  if (!widths.has(s)) widths.set(s, ruler(s));
  return widths.get(s);
};
const wrap = p => {                                       // one paragraph -> its lines
  if (original) return [p];                               // without swaps the browser wraps correctly by itself
  if (broken.has(p)) return broken.get(p);
  const words = p.match(/\s*\S+\s*/g) ?? [p], out = [];
  let line = "";
  for (const w of words) {
    if (line && width(line + w) > room) { out.push(line); line = w } else line += w;
  }
  out.push(line);
  if (broken.size > 4000) broken.clear();
  broken.set(p, out);
  return out;
};
const measure = () => {
  const c = getComputedStyle(src), f = `${c.fontWeight} ${c.fontSize} ${FAMILY}`;
  const r = src.clientWidth - parseFloat(c.paddingLeft) - parseFloat(c.paddingRight);
  if (f === font && r === room) return false;
  if (f !== font) { widths = new Map(); plain = new Map() }
  if (widths.size > 20000) widths.clear();
  broken = new Map(); font = f; room = r; pen.font = f; probe.style.fontSize = c.fontSize; probe.style.fontWeight = c.fontWeight;
  document.body.append(probe); choose();
  return true;
};
const draw = () => {
  let at = 0;
  const want = [];
  for (const p of text.split("\n")) { for (const s of wrap(p)) { want.push({ s, at }); at += s.length } at++ }
  want.forEach((l, i) => {
    let el = src.children[i];
    if (!el) { el = document.createElement("div"); src.append(el) }
    const ok = l.s ? el.childNodes.length === 1 && el.firstChild.nodeType === 3 && el.firstChild.data === l.s
      : el.childNodes.length === 1 && el.firstChild.nodeName === "BR";
    if (!ok) el.replaceChildren(l.s ? document.createTextNode(l.s) : document.createElement("br"));
    l.el = el;
  });
  while (src.children.length > want.length) src.lastChild.remove();
  for (const n of [...src.childNodes]) if (n.nodeName !== "DIV") n.remove();
  lines = want; wipe();
  src.classList.toggle("empty", !text);
};

// ---- selection, as offsets into text
const toOffset = (node, off) => {
  if (node === src) return off >= lines.length ? text.length : lines[off].at;
  const l = lines.find(l => l.el.contains(node));
  if (!l) return text.length;
  return l.at + (node.nodeType === 3 ? Math.min(off, l.s.length) : off ? l.s.length : 0);
};
const caret = () => {
  const s = getSelection();
  if (!s.rangeCount || !src.contains(s.anchorNode)) return null;
  const a = toOffset(s.anchorNode, s.anchorOffset), b = toOffset(s.focusNode, s.focusOffset);
  return { a, b, lo: Math.min(a, b), hi: Math.max(a, b) };
};
const place = o => {
  let i = lines.length - 1;
  while (i && lines[i].at > o) i--;
  const l = lines[i], n = l.el.firstChild;
  return n.nodeType === 3 ? [n, Math.min(o - l.at, l.s.length)] : [l.el, 0];
};
const select = (a, b = a) => {
  getSelection().setBaseAndExtent(...place(a), ...place(b));
  const [n] = place(b), el = n.nodeType === 3 ? n.parentNode : n, r = el.getBoundingClientRect(), v = page.getBoundingClientRect();
  if (r.bottom > v.bottom - 24) page.scrollTop += r.bottom - v.bottom + 24;
  else if (r.top < v.top) page.scrollTop -= v.top - r.top;
};

// ---- pointing at text
// Safari also sizes the selection highlight, and works out what was clicked, from the width of the words before
// they were swapped. It does know where the cursor goes, so both are worked out from that.
const spot = document.createRange();
const edge = (l, i) => {                                  // where the cursor sits before character i of a line
  const n = l.el.firstChild, left = l.el.getBoundingClientRect().left;
  if (!i || n.nodeType !== 3) return left;
  const end = left + width(l.s);
  if (i >= l.s.trimEnd().length) return end;
  spot.setStart(n, i); spot.collapse(true);
  return Math.min(spot.getBoundingClientRect().left, end);
};
const highlight = () => {
  const c = original || composing ? null : caret(), on = new Map();
  if (c && c.lo < c.hi) for (const l of lines) {
    const stop = l.at + l.s.length;
    if (c.lo > stop || c.hi <= l.at) continue;
    const from = Math.max(0, c.lo - l.at), to = Math.min(l.s.length, c.hi - l.at), left = l.el.getBoundingClientRect().left;
    const a = edge(l, from) - left, more = c.hi > stop || (c.hi === stop && l.s.endsWith(" "));
    on.set(l, { from, to, a, b: Math.max(a, edge(l, to) - left) + (more ? 6 : 0) });
  }
  reveal(on);
  for (const l of lines) {
    const h = on.get(l);
    l.el.classList.toggle("lit", !!h);
    if (!h) continue;
    l.el.style.setProperty("--from", h.a + "px");
    l.el.style.setProperty("--to", h.b - h.a + "px");
  }
};
document.addEventListener("selectionchange", highlight);

// ---- the original words, shown over the slop while it is selected
// They lie on top of the text, never in it, and stay inside the highlight, so nothing else moves. Each word has a
// patch that hides its slop and the word itself, and both fade.
let plain = new Map(), covers = new Map();
const WORDS = /\s*\S+\s*/g;
const plainly = list => {                                 // widths of words as typed, measured in one go
  const rest = [...new Set(list)].filter(w => !plain.has(w));
  if (!rest.length) return;
  const box = document.createElement("div");
  box.className = "ruler";
  box.append(...rest.map(w => Object.assign(document.createElement("span"), { textContent: w })));
  was.append(box);
  rest.forEach((w, i) => plain.set(w, box.children[i].getBoundingClientRect().width));
  box.remove();
};
const reveal = on => {
  const view = page.getBoundingClientRect(), want = new Map(), rows = [];
  for (const [l, h] of on) {
    const r = l.el.getBoundingClientRect();
    if (r.bottom < view.top - view.height || r.top > view.bottom + view.height) continue;
    const words = [];
    for (const m of l.s.matchAll(WORDS)) {
      const i = Math.max(m.index, h.from), j = Math.min(m.index + m[0].length, h.to);
      if (i < j) words.push({ key: l.at + m.index, s: l.s.slice(i, j), x: i === h.from ? h.a : edge(l, i) - r.left });
    }
    rows.push({ words, end: h.b, left: l.el.offsetLeft, top: l.el.offsetTop, tall: l.el.offsetHeight });
  }
  plainly(rows.flatMap(r => r.words.map(w => w.s)));
  for (const { words, end, left, top, tall } of rows) {
    if (!words.length) continue;
    const from = words[0].x, total = words.reduce((n, w) => n + plain.get(w.s), 0) - (/\s$/.test(words.at(-1).s) ? 6 : 0);
    const squeeze = Math.min(1, (end - from) / total);    // now and then the slop is the shorter one
    let x = from;
    words.forEach((w, k) => {
      want.set(w.key, { s: w.s, patch: `left:${left + w.x}px;top:${top}px;width:${Math.max(0, (words[k + 1]?.x ?? end) - w.x)}px;height:${tall}px`,
        word: `left:${left}px;top:${top}px;transform:translateX(${x}px) scaleX(${squeeze})` });
      x += plain.get(w.s) * squeeze;
    });
  }
  const fresh = [];
  for (const [k, c] of want) {
    let two = covers.get(k);
    if (!two) { two = [document.createElement("div"), document.createElement("span")]; was.append(...two); covers.set(k, two); fresh.push(two) }
    else for (const el of two) el.classList.add("on");
    if (two[1].textContent !== c.s) two[1].textContent = c.s;
    two[0].style.cssText = c.patch; two[1].style.cssText = c.word;
  }
  if (fresh.length) { was.offsetWidth; for (const el of fresh.flat()) el.classList.add("on") }
  for (const [k, two] of covers) if (!want.has(k) && two[0].classList.contains("on")) {
    for (const el of two) el.classList.remove("on");
    setTimeout(() => { if (!two[0].classList.contains("on") && covers.get(k) === two) { covers.delete(k); two[0].remove(); two[1].remove() } }, 250);
  }
};
const wipe = () => { was.replaceChildren(); covers = new Map() };
page.addEventListener("scroll", () => { if (covers.size) highlight() }, { passive: true });
const nearest = (l, x) => {
  const n = l.s.trimEnd().length;
  let best = 0, gap = Infinity;
  for (let i = 0; i <= n; i++) { const d = Math.abs(edge(l, i) - x); if (d <= gap) { gap = d; best = i } }
  return l.at + best;
};
const under = (x, y) => nearest(lines.find(l => y < l.el.getBoundingClientRect().bottom) ?? lines.at(-1), x);
const mine = () => ruler === byCanvas && !original;
const around = (o, n) => {                                // the word, or the paragraph, at an offset
  if (n > 2) { const a = text.lastIndexOf("\n", o - 1) + 1, b = text.indexOf("\n", o); return [a, b < 0 ? text.length : b] }
  const a = o - text.slice(0, o).match(/[\p{L}\p{N}'\u2019]*$/u)[0].length, b = o + text.slice(o).match(/^[\p{L}\p{N}'\u2019]*/u)[0].length;
  return [a, b];
};
let drag = null, goal = null;
src.addEventListener("mousedown", e => {
  goal = null;
  if (!mine() || e.button || e.ctrlKey) return;
  e.preventDefault(); src.focus({ preventScroll: true });
  const o = under(e.clientX, e.clientY), c = caret();
  if (e.shiftKey && c) { drag = { from: [c.a, c.a], n: 1 }; return select(c.a, o) }
  const from = e.detail > 1 ? around(o, e.detail) : [o, o];
  drag = { from, n: e.detail }; select(...from);
});
addEventListener("mousemove", e => {
  if (!drag) return;
  if (!(e.buttons & 1)) { drag = null; return }
  const o = under(e.clientX, e.clientY), [a, b] = drag.n > 1 ? around(o, drag.n) : [o, o];
  a < drag.from[0] ? select(drag.from[1], a) : select(drag.from[0], Math.max(b, drag.from[1]));
});
addEventListener("mouseup", () => { drag = null });
src.addEventListener("keydown", e => {
  const d = { ArrowUp: -1, ArrowDown: 1 }[e.key], c = caret();
  if (!d || !c || !mine() || composing || e.metaKey || e.ctrlKey || e.altKey) { if (e.key !== "Shift") goal = null; return }
  e.preventDefault();
  let i = lines.length - 1;
  while (i && lines[i].at > c.b) i--;
  goal ??= edge(lines[i], c.b - lines[i].at);
  const l = lines[i + d], o = l ? nearest(l, goal) : d < 0 ? 0 : text.length;
  select(e.shiftKey ? c.a : o, o);
});

// ---- editing
let past = [], next = [], last = "";
const save = () => { try { localStorage.setItem(KEY, text) } catch {} };
const edit = (lo, hi, put, kind) => {
  const c = caret() ?? { a: lo, b: hi };
  if (kind !== "type" || last !== "type" || /\s/.test(put)) past.push({ text, a: c.a, b: c.b });
  if (past.length > 500) past.shift();
  last = kind; next = [];
  text = text.slice(0, lo) + put + text.slice(hi);
  draw(); select(lo + put.length); save();
};
const travel = (from, to) => {
  const s = from.pop(), c = caret() ?? { a: 0, b: 0 };
  if (!s) return;
  to.push({ text, a: c.a, b: c.b }); text = s.text; last = "";
  draw(); select(s.a, s.b); save();
};
const clean = s => s.replace(/\r\n?/g, "\n").replace(/\u00a0/g, " ");
const step = (o, d) => {                                  // one visible character, so emoji stay whole
  const s = d < 0 ? text.slice(0, o) : text.slice(o);
  if (!s) return o;
  if (!Intl.Segmenter) return o + d;
  const part = d < 0 ? s.slice(-40) : s.slice(0, 40), g = [...new Intl.Segmenter().segment(part)];
  return o + d * (d < 0 ? g.at(-1) : g[0]).segment.length;
};
const remove = (type, c) => {
  if (c.lo !== c.hi) return [c.lo, c.hi];
  const o = c.lo, back = type.includes("Backward");
  if (type.includes("Word")) return back ? [o - text.slice(0, o).match(/(?:\n|\S*[^\S\n]*)$/)[0].length, o]
    : [o, o + text.slice(o).match(/^\s*[^\s]*/)[0].length];
  if (type.includes("Line")) {
    const l = lines.findLast(l => l.at <= o), hard = text.indexOf("\n", o);
    if (back) return [l.at < o ? l.at : step(o, -1), o];
    return [o, hard === o ? o + 1 : type.includes("Soft") ? Math.max(o, l.at + l.s.length) : hard < 0 ? text.length : hard];
  }
  return back ? [step(o, -1), o] : [o, step(o, 1)];
};
src.addEventListener("beforeinput", e => {
  if (e.isComposing || composing || e.inputType === "insertCompositionText") return;
  e.preventDefault();
  let c = caret();
  if (!c) return;
  const t = e.inputType, d = e.dataTransfer?.getData("text/plain") ?? e.data ?? "";
  if (t === "historyUndo") return travel(past, next);
  if (t === "historyRedo") return travel(next, past);
  if (t === "insertReplacementText") {                    // autocorrect names the range it replaces
    const r = e.getTargetRanges?.()[0];
    if (r) { const lo = toOffset(r.startContainer, r.startOffset), hi = toOffset(r.endContainer, r.endOffset); return edit(lo, hi, clean(d), "fix") }
  }
  if (t === "insertParagraph" || t === "insertLineBreak") return edit(c.lo, c.hi, "\n", "line");
  if (t.startsWith("delete")) { const [lo, hi] = remove(t, c); return lo !== hi && edit(lo, hi, "", "delete") }
  if (t.startsWith("insert") && d) edit(c.lo, c.hi, clean(d), t === "insertText" ? "type" : "paste");
});
// keyboards that compose (Japanese, Android) change the page directly, so read the result back
src.addEventListener("compositionstart", () => { composing = true });
src.addEventListener("compositionend", () => setTimeout(() => {
  composing = false;
  const s = getSelection(), old = lines, before = text;
  let out = "", at = null;
  [...src.childNodes].forEach((n, i) => {
    const l = old.find(l => l.el === n), t = clean(n.textContent);
    if (n.contains(s.focusNode)) at = out.length + (s.focusNode.nodeType === 3 ? s.focusOffset : t.length);
    out += t;
    if (!l || before[l.at + l.s.length] === "\n") out += i < src.childNodes.length - 1 ? "\n" : "";
  });
  past.push({ text: before, a: at ?? 0, b: at ?? 0 }); next = [];
  text = out; draw(); select(Math.min(at ?? out.length, out.length)); save();
}));
src.addEventListener("keydown", e => {
  if (!(e.metaKey || e.ctrlKey) || e.altKey) return;
  const k = e.key.toLowerCase();
  if (k === "z") { e.preventDefault(); e.shiftKey ? travel(next, past) : travel(past, next) }
  if (k === "y" && e.ctrlKey) { e.preventDefault(); travel(next, past) }
});
for (const type of ["copy", "cut"]) src.addEventListener(type, e => {
  const c = caret();
  if (!c || c.lo === c.hi) return;
  e.preventDefault(); e.clipboardData.setData("text/plain", text.slice(c.lo, c.hi));
  if (type === "cut") edit(c.lo, c.hi, "", "cut");
});
src.addEventListener("dragstart", e => e.preventDefault());

// ---- page
const redraw = () => {
  const c = document.activeElement === src ? caret() : null;
  draw(); if (c) { select(c.a, c.b); highlight() }
};
const show = o => {
  const c = caret();
  original = o; src.classList.toggle("original", o); flip.textContent = o ? "Show slop" : "Show original";
  draw(); if (c) { select(c.a, c.b); highlight() }
};
const desk = matchMedia("(pointer:fine)").matches;
flip.onclick = () => { show(!original); if (desk) src.focus() };
const by = document.getElementById("by");
const fit = () => {                                       // Safari sizes the credit for "Made by arya", not for what it shows
  const c = getComputedStyle(by);
  pen.font = `${c.fontWeight} ${c.fontSize} ${FAMILY}`; probe.style.fontSize = c.fontSize;
  by.style.width = ruler(by.textContent) + "px";
  font = "";                                              // the pen is set for the credit now, so measure() has to set it back
};
const ready = () => { font = ""; measure(); fit(); measure(); redraw() };
measure(); draw();
document.fonts.load(`20px ${FAMILY}`).then(ready, () => {});
new ResizeObserver(() => { if (!composing && measure()) redraw() }).observe(src);
if (desk) { src.focus(); select(text.length) }
const hot = window.claude?.hot;
hot?.snapshot?.(() => ({ t: text, o: original }));
hot?.ready?.(d => { if (d?.t != null) { text = d.t; show(!!d.o) } });
