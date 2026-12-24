"""Let's Delve Into This Sans: Inter, plus an OpenType GSUB program that slopifies what you type.
No model, no JavaScript. Run: python3 build.py"""
import os, re, sys
import words
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.otlLib.builder import buildLookup, buildSinglePos, buildValue
from fontTools import subset

FAMILY = "Let's Delve Into This Sans"
# ---- base font: Latin subset of Inter Regular, original GSUB dropped
f = instantiateVariableFont(TTFont("src/Inter.ttf"), {"opsz": 20, "wght": 400})
o = subset.Options(); o.layout_features = ["kern"]; o.name_IDs = ["*"]; o.notdef_outline = True; o.hinting = False
s = subset.Subsetter(o)
s.populate(unicodes=[*range(0x20, 0x7f), *range(0xa0, 0x180), 0x2013, 0x2014, 0x2018, 0x2019, 0x201c, 0x201d,
                     0x2022, 0x2026, 0x20ac, 0x2122, 0x2190, 0x2192])
s.subset(f)
for t in ("GSUB", "HVAR", "MVAR", "STAT", "DSIG"):
    if t in f: del f[t]
cmap = f.getBestCmap()
encoded = [cmap[u] for u in sorted(cmap)]
order, glyf, hmtx = f.getGlyphOrder()[:], f["glyf"], f["hmtx"]
def add(name, glyph=None, adv=0):
    order.append(name); glyf.glyphs[name] = glyph or Glyph(); hmtx[name] = (adv, getattr(glyph, "xMin", 0) if glyph else 0)

# sparkles
pen = TTGlyphPen(None); em = f["head"].unitsPerEm
def star(cx, cy, r):
    k = r * .13
    pts = [(cx, cy+r), (cx+r*.8, cy), (cx, cy-r), (cx-r*.8, cy)]
    pen.moveTo(pts[0])
    for i, (x, y) in enumerate(pts[1:] + pts[:1]):
        px, py = pts[i]
        pen.qCurveTo((cx + (k if px + x > 2*cx else -k), cy + (k if py + y > 2*cy else -k)), (x, y))
    pen.closePath()
star(em*.43, em*.33, em*.40); star(em*.83, em*.62, em*.17); star(em*.80, em*.06, em*.14)
g = pen.glyph(); g.recalcBounds(None); add("sparkles", g, int(em*1.02))
for t in f["cmap"].tables: t.cmap[0x2728] = "sparkles"
cmap[0x2728] = "sparkles"


# ---- glyph classes. X.s starts a word, X.e ends one, X.b does both.
low = [cmap[ord(c)] for c in "abcdefghijklmnopqrstuvwxyz"]
up = [cmap[ord(c)] for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]
AZ = low + up
word = [cmap[u] for u in cmap if chr(u).isalnum()]
for x in AZ:
    for e in "seb": add(f"{x}.{e}")
add("apos.in")
cls = lambda xs: "[" + " ".join(xs) + "]"
join = lambda *cs: cls(" ".join(c.strip("[]") for c in cs).split())
forms = lambda e: cls(f"{x}.{e}" for x in AZ)
LANY = cls(word + ["apos.in"] + [f"{x}.{e}" for x in AZ for e in "seb"])

def toks(text):
    """Text -> the marked glyphs it looks like after the boundary lookups ran."""
    out = []
    for i, c in enumerate(text):
        isw = lambda j: 0 <= j < len(text) and (text[j].isalnum() or text[j] == "'")
        if c.isalpha():
            a, b = not isw(i-1), not isw(i+1)
            out.append(cmap[ord(c)] + (".b" if a and b else ".s" if a else ".e" if b else ""))
        elif c == "'": out.append("apos.in")
        elif c == " ": out.append("@SPACE")
        else: out.append(cmap[ord(c)])
    return " ".join(out)
def seq(text): return " ".join(cmap[ord(c)] for c in text.replace("'", "\u2019"))
cap = lambda s: s[:1].upper() + s[1:]
def pick(xs, s, salt):
    """Which option shows in state s. The salt keeps different words from turning in step."""
    return xs[(s + sum(map(ord, salt))) % len(xs)]

# ---- the turn counter. Each space carries a number from 0 to 11. It moves on by one, two or three from the
# space before it, depending on the last letter in between, so two sentences rarely fall into step.
S = 12
for s in range(S):
    for g in ("space", "period", "exclam"): add(f"{g}.v{s}")
nonspace = [g for g in encoded if g not in ("space", "uni00A0")] + ["sparkles", "apos.in"] + [f"{x}.{e}" for x in AZ for e in "seb"]
spot = {g: i for i, g in enumerate(encoded)}                    # a number for each letter, whichever form it is in
letter = lambda g: spot.get(g.split(".")[0], 0)
fea = ["languagesystem DFLT dflt; languagesystem latn dflt;"]
A = fea.append
A(f"@W={cls(word)}; @AZ={cls(AZ)}; @S={forms('s')}; @E={forms('e')}; @B={forms('b')}; @ANY={LANY};")
A(f"@X={cls(nonspace)}; @INK={cls(g for g in nonspace if g not in ('period', 'exclam', 'question'))};")
A("@SPACE=" + cls(["space"] + [f"space.v{s}" for s in range(S)]) + ";")
A("lookup L_apos { sub @W [quotesingle quoteright]' @W by apos.in; } L_apos;")
A("lookup L_start { ignore sub @ANY @AZ'; sub @AZ' by @S; } L_start;")
A("lookup L_end { ignore sub [@AZ @S]' @ANY; sub @AZ' by @E; sub @S' by @B; } L_end;")
marks = ("period", "comma", "exclam", "question", "colon", "semicolon")
for k in range(3): A(f"@X{k}={cls(g for g in nonspace if letter(g) % 3 == k and g not in marks)};")
A(f"@MARK={cls(marks)};")
A("lookup L_count useExtension {")
for s in range(S):
    for n in range(0, 15):
        for k in range(3):
            A(f" sub space.v{s} {'@X ' * n}@X{k} space' by space.v{(s + 1 + k) % S};")
            A(f" sub space.v{s} {'@X ' * n}@X{k} @MARK space' by space.v{(s + 2 + 3 * k) % S};")
for s in range(S): A(f" sub {cls(g for g in nonspace if letter(g) % S == s)} space' by space.v{s};")
A("} L_count;")
for k in range(3): A(f"@I{k}={cls(g for g in nonspace if g not in ('period', 'exclam', 'question') and letter(g) % 3 == k)};")
A("lookup L_stop useExtension {")
A(" ignore sub [period exclam question] [period exclam]'; ignore sub [period exclam]' [period exclam question @W @S @E @B];")
for s in range(S):
    for n in range(1, 16):
        for k in range(3):
            for g in ("period", "exclam"): A(f" sub space.v{s} {'@INK ' * (n - 1)}@I{k} {g}' by {g}.v{(s + 4 * k) % S};")
A("} L_stop;")

# ---- vocabulary. A slot is a glyph that will turn into one of several outputs, depending on the counter.
V, N, W, P, needctx, X = words.load()
carriers, tokens, slots, solo, rules = {}, {}, {}, {}, {}
def carrier(text):
    if text not in carriers:
        carriers[text] = f"slop{len(carriers)}"; add(carriers[text])
    return carriers[text]
def token(w):
    if w == ",": return "comma"
    if w not in tokens:
        tokens[w] = f"tok{len(tokens)}"; add(tokens[w])
    return tokens[w]
def slot(outs, salt):
    """outs is a list to rotate through, or a list of exactly S with salt None."""
    turn = tuple(pick(outs, s, salt) for s in range(S)) if salt is not None else tuple(outs)
    key = (outs[0],) + turn
    if key not in slots:
        slots[key] = f"slot{len(slots)}"; add(slots[key])
    return slots[key]
def phrase(ks, sl, ctx=""): rules.setdefault((ctx, tuple(ks)), sl)

as_verb, as_noun = {}, {}
for w in sorted({*V, *N, *W}):
    if " " in w: continue
    kinds = [(d[w], n) for d, n in ((V, "v"), (N, "n"), (W, "w")) if w in d]
    amb = w in needctx or len(kinds) > 1
    for key, fn in ((w, str), (cap(w), cap)):
        t = token(key)
        for outs, n in kinds:
            sl = slot([fn(o) for o in outs], w)
            if not amb or n == "w": solo[t] = sl
            elif n == "v": as_verb[t] = sl
            else: as_noun[t] = sl
    if len(w) > 1 and "'" not in w and not amb: solo[token(w.upper())] = slot([kinds[0][0][0].upper()], w)
lower_i = {}
for k, outs in {**{k: v for d in (V, N) for k, v in d.items() if " " in k}, **P}.items():
    if k[-1] == ",":
        for fn in (str, cap): phrase([fn(k[:-1]), ","], slot([cap(o) for o in outs], k))
    elif k.startswith(("i ", "i'")):
        c, l = slot([cap(o) for o in outs], k), slot(outs, k)
        for i in "iI": phrase((i + k[1:]).split(" "), c)
        if c != l: lower_i[c] = l
    else:
        phrase(k.split(" "), slot(outs, k)); phrase(cap(k).split(" "), slot([cap(o) for o in outs], k))
stop = cls(["period", "exclam", "question"] + [f"{g}.v{s}" for g in ("period", "exclam") for s in range(S)])
op = dict((l.split(" = ")[0], l.split(" = ")[1]) for l in X["openers"])
opened = {}                            # word -> its sentence-opener slots, which still count as that word below
prefixes = [p.strip() for p in op.pop("prefixes").split(";")]
for i, w in enumerate(op.pop("words").split(", ")):
    own = [cap(o) for o in W.get(w, [w])]
    turn = []
    for s in range(S):
        p = prefixes[(s * 7 + i * 11) % len(prefixes)]
        turn.append(f"{p} {w}" if p else pick(own, s, w))
    for k in {w, cap(w)}: phrase([k], slot(turn, None), "."); opened.setdefault(w, []).append(slot(turn, None))
for k, v in op.items():
    outs = [o.strip() for o in v.split(";")]
    for kk in {k, cap(k)}: phrase([kk], slot(outs, k), "."); opened.setdefault(k, []).append(slot(outs, k))

# "... is a ..." -> "... isn't just a ...", unless it's there/here/what/who is
art = ["a.b", "a.s n.e", "t.s h e.e", "m.s y.e"]
ALLART = {"is": art, "was": art, "am": art, "are": art[2:]}
MEM = {"is": "n", "was": "p", "are": "q", "am": "r"}
isv = {l.split(" = ")[0]: [o.strip() for o in l.split(" = ")[1].split(";")] for l in X["is"]}
be = {}                                                        # glyph -> (text, memory or None)
for w, outs in isv.items():
    assert len(outs) == S, w
    for s, o in enumerate(outs):
        for tag, t in ([("", o)] + ([("s", o)] if w == "is" else []) + ([("m", o)] if w == "am" else [])):
            keep = MEM[w] if t[0] == "+" else None
            t = t.lstrip("+")
            if tag == "s": t = " " + t
            if tag == "m": t = "\u2019m" + t[2:]
            add(f"be.{w}{tag}{s}"); be[f"be.{w}{tag}{s}"] = (t, keep)
for s in range(S):
    A(f"lookup M_be{s} {{ " + " ".join(f"sub {toks(w)} by be.{w}{s};" for w in isv) + f" sub apos.in s.e by be.iss{s}; sub apos.in m.e by be.amm{s}; }} M_be{s};")
A("lookup L_be useExtension {")
for w in ("bit", "little", "lot", "few", "while"):
    for b in isv:
        t = toks(b).split(); A(f" ignore sub {t[0]}' {' '.join(x + chr(39) for x in t[1:])} @SPACE a.b @SPACE {toks(w)};")
    A(f" ignore sub apos.in' [s.e m.e]' @SPACE a.b @SPACE {toks(w)};")
for w in ("there", "here", "what", "who", "where", "how", "which", "as"):
    for k in (w, cap(w)):
        for b in isv:
            t = toks(b).split(); A(f" ignore sub {toks(k)} @SPACE {t[0]}' {' '.join(x + chr(39) for x in t[1:])} @SPACE;")
        t = toks(k).split(); t[-1] = cmap[ord(k[-1])]
        A(f" ignore sub {' '.join(t)} apos.in' s.e' @SPACE;")
subj = [("[i.s I.s]", "t"), ("[t.s T.s]", "h a t"), ("[h.s H.s]", "e"), ("[s.s S.s]", "h e")]
for s in [*range(S), None]:
    sp, i = (f"space.v{s}", s) if s is not None else ("", 0)
    for b, arts in ALLART.items():
        t = toks(b).split()
        for a in arts:
            A(f" sub {sp or LANY + ' space'} {t[0]}' lookup M_be{i} {' '.join(x + chr(39) for x in t[1:])} @SPACE {a};")
    for a in art:
        for x, y in subj: A(f" sub {sp} {x} {y} apos.in' lookup M_be{i} s.e' @SPACE {a};")
        A(f" sub {sp} [i.s I.s] apos.in' lookup M_be{i} m.e' @SPACE {a};")
A("} L_be;")

# ---- words to tokens, tokens to slots
ctxw = lambda s: [t for w in s.split() for t in (w, cap(w))]
DET = ctxw("a an the my your our his her their its this that these those some any no every each another one two three first last next other same")
adjs = list(W)[:list(W).index("written") + 1]
DET += [t for w in adjs for t in (w, cap(w))]
VCT = ctxw("to i we you they he she it who will would can could should must might may don't didn't doesn't can't won't wouldn't couldn't not i'll we'll you'll they'll i'd let's please never always really just also usually often sometimes")
for w in DET + VCT: token(w)
for _, ks in list(rules):
    for w in ks: token(w)
A("lookup L_tok useExtension {"); fea += [f" sub {toks(w)} by {t};" for w, t in tokens.items() if " " in toks(w)]
A(" sub period period period by " + carrier(". Let that sink in.") + "; sub exclam exclam by " + carrier("! \u2728") + "; sub exclam exclam exclam by " + carrier("! \u2728\u2728") + ";")
A("} L_tok;")
A("lookup L_tok1 { " + " ".join(f"sub {toks(w)} by {t};" for w, t in tokens.items() if " " not in toks(w)) + " sub exclam by exclam.v0; } L_tok1;")
A("lookup L_dash {  sub @SPACE hyphen' @SPACE by emdash;")
dash = carrier(" \u2014")
for w, m in (("but", 2), ("and", 3)): A(f" sub comma' {cls(f'space.v{s}' for s in range(0, S, m))} {tokens[w]} by {dash};")
A("} L_dash;")
# The first word of a phrase says the whole output. The words after it become "gone", an empty glyph that also
# takes back the width of the space before it. (Safari insists that a space keeps its width, so it can't be removed.)
add("gone"); add("gone.to"); add("nil")
banks = []                              # single-substitution tables, packed greedily so no two rules conflict
def bank(g, c):
    for i, b in enumerate(banks):
        if b.get(g, c) == c: b[g] = c; return i
    banks.append({g: c}); return len(banks) - 1
prog = []
for (ctx, ks), sl in sorted(rules.items(), key=lambda r: (-len(r[0][1]), r[0][0] == "")):
    parts = [f"{token(ks[0])}' lookup B{bank(token(ks[0]), sl)}"]
    for w in ks[1:]:
        to = w == "to" and len(parts) == len(ks) - 1            # "want to" still tells the next word it's a verb
        parts.append(f"{token(w)}' lookup NIL" if w == "," else f"@SPACE' {token(w)}' lookup {'GONETO' if to else 'GONE'}")
    prog.append(f" sub {stop + ' @SPACE ' if ctx else ''}{' '.join(parts)};")
ings = sorted({token(w) for _, ks in rules for w in ks[1:]})
A(f"lookup GONE {{ sub {cls(ings)} by gone; }} GONE; lookup GONETO {{ sub {token('to')} by gone.to; }} GONETO; lookup NIL {{ sub comma by nil; }} NIL;")
for i, b in enumerate(banks): A(f"lookup B{i} {{ " + " ".join(f"sub {g} by {c};" for g, c in b.items()) + f" }} B{i};")
A("lookup L_phrase useExtension {"); fea += prog; A("} L_phrase;")
A("lookup T_noun { " + " ".join(f"sub {t} by {c};" for t, c in as_noun.items()) + " } T_noun;")
A("lookup T_verb { " + " ".join(f"sub {t} by {c};" for t, c in as_verb.items()) + " } T_verb;")
# a word that can be a noun or a verb is only swapped when the word before it says which
A("lookup L_role useExtension {")
A(f" sub {cls([token(w) for w in DET] + [o for w in dict.fromkeys(DET) for o in dict.fromkeys(opened.get(w, []))])} @SPACE {cls(as_noun)}' lookup T_noun;")
A(f" sub {cls(['gone.to'] + [token(w) for w in VCT] + [o for w in dict.fromkeys(VCT) for o in dict.fromkeys(opened.get(w, []))])} @SPACE {cls(as_verb)}' lookup T_verb;")
A("} L_role;")
flat = [t for w, t in tokens.items()] + list(slots.values())
prev = join(LANY, "[comma colon semicolon hyphen parenleft gone gone.to nil emdash]", cls([*flat, dash]))
A(f"lookup L_lower {{ sub {prev} @SPACE {cls(lower_i)}' by {cls(lower_i.values())}; }} L_lower;")
A("lookup L_solo { " + " ".join(f"sub {t} by {c};" for t, c in solo.items()) + " } L_solo;")
for s in range(S):
    A(f"lookup V{s} useExtension {{ " + " ".join(f"sub {g} by {carrier(k[1 + s])};" for k, g in slots.items()) + f" }} V{s};")
A("lookup L_vary useExtension {"); sl = cls(slots.values()); A(f"@SLOT={sl};")
for s in range(S): A(f" sub space.v{s} @SLOT' lookup V{s};")
A("} L_vary;")
A("lookup L_first useExtension { " + " ".join(f"sub {g} by {carrier(k[0])};" for k, g in slots.items()) + " } L_first;")
rest = {t: toks(w) for w, t in tokens.items() if t not in solo}
A("lookup L_untok { " + " ".join(f"sub {t} by {v};" for t, v in rest.items() if " " in v) + " } L_untok;")
A("lookup L_untok1 { " + " ".join(f"sub {t} by {v};" for t, v in rest.items() if " " not in v) + " } L_untok1;")

# ---- a/an agreement for the words we swapped in
def vowel(t):
    t = t.lower()
    return bool(re.match("[aeiou]|hour|honest|heir", t)) and not re.match("uni(?![nm])|uti|us[eau]|one|once|eu|ubiq", t)
plain = {c: t for t, c in carriers.items() if t[0].isalpha()}
Vw = cls(c for c, t in plain.items() if vowel(t)); Cw = cls(c for c, t in plain.items() if not vowel(t))
for n in ("an.low", "an.cap", "a.low", "a.cap"): add(n)
A("lookup M_an { sub a.b by an.low; sub A.b by an.cap; } M_an;")
A("lookup M_a { sub a.s n.e by a.low; sub A.s n.e by a.cap; } M_a;")
A(f"lookup L_art {{ sub [a.b A.b]' lookup M_an @SPACE {Vw}; sub [a.s A.s]' lookup M_a n.e' @SPACE {Cw}; }} L_art;")

# ---- say it: carriers become real letters
ends = {"period", "exclam", "question"}
body = [g for g in dict.fromkeys(encoded + ["sparkles", "gone", "gone.to", "nil"]) if g not in ends]
for g in body:
    for m in "npqr": add(f"{g}.{m}")
out = {**{c: seq(t) for t, c in carriers.items()}, "an.low": "a n", "an.cap": "A n", "a.low": "a", "a.cap": "A"}
for g, (t, keep) in be.items():                                # the last letter carries the memory
    out[g] = seq(t) + (f".{keep}" if keep else "")
A("lookup L_say useExtension {"); fea += [f" sub {k} by {v};" for k, v in out.items() if " " in v]; A("} L_say;")
A("lookup L_say1 { " + " ".join(f"sub {k} by {v};" for k, v in out.items() if " " not in v) + " } L_say1;")
A("lookup L_plain { sub @S by @AZ; sub @E by @AZ; sub @B by @AZ; sub apos.in by quoteright; sub @SPACE by space; } L_plain;")

# ---- sentence memory: every glyph has invisible twins meaning "we are inside an isn't-just"
A(f"@BODY={cls(body)};")
for m in "npqr": A(f"@M{m}={cls(f'{g}.{m}' for g in body)};")
A("lookup L_memory { " + " ".join(f"sub @M{m} @BODY' by @M{m};" for m in "npqr") + " } L_memory;")
punch = X["punchlines"]; who = dict(n="it's", p="it was", q="they're", r="I'm")
kicks = {}
A("lookup L_kick useExtension {")
A(" ignore sub [@Mn @Mp @Mq @Mr] [period exclam]' @W;")
for i, m in enumerate("npqr"):
    for e in ("period", "exclam"):
        for s in [*range(S), None]:
            j = s or 0; g = f"kick.{m}{j}.{e}"
            if s is not None:
                add(g); mark = "." if e == "period" else "!"
                line = f"{who[m]} {punch[(j + i * 7) % len(punch)] if j % 2 else punch[(j + 12 + i * 5) % len(punch)]}"
                kicks[g] = seq((f" \u2014 {line}" if j % 2 == 0 else f". {cap(line)}") + mark)
            A(f" sub @M{m} {e if s is None else f'{e}.v{s}'}' by {g};")
A("} L_kick;")
A("lookup L_forget { " + " ".join(f"sub @M{m} by @BODY;" for m in "npqr") + " } L_forget;")
# now and then a plain sentence gets a closing remark
A("lookup L_close {")
closers = X["closers"]; close = {}
for i, c in enumerate(closers):
    add(f"close{i}"); close[f"close{i}"] = seq(". " + c)
    A(f" sub @AZ @AZ @AZ {cls(AZ[i::12])} period.v{5 if i < 6 else 11}' by close{i};")
A("} L_close;")
A("lookup L_end2 { " + " ".join(f"sub {k} by {v};" for k, v in {**kicks, **close}.items()))
A(" ".join(f"sub exclam.v{s} by exclam space sparkles;" for s in range(S) if s % 3 != 1) + " } L_end2;")
A("lookup L_end1 { " + " ".join(f"sub period.v{s} by period;" for s in range(S)) + " ".join(f" sub exclam.v{s} by exclam;" for s in range(1, S, 3)) + " } L_end1;")
A("feature calt { " + " ".join(f"lookup {l};" for l in
  "L_apos L_start L_end L_count L_stop L_be L_tok L_tok1 L_dash L_phrase L_role L_lower L_solo L_vary L_first L_untok L_untok1 L_art L_say L_say1 L_plain L_memory L_kick L_forget L_close L_end2 L_end1".split()) + " } calt;")
f.cfg["fontTools.ttLib.tables.otBase:USE_HARFBUZZ_REPACKER"] = False   # it gives up on a table this size
f.setGlyphOrder(order); glyf.glyphOrder = order; f["maxp"].numGlyphs = len(order)
if hasattr(glyf, "_reverseGlyphOrder"): glyf._reverseGlyphOrder = {}
os.makedirs("build", exist_ok=True)
fea = "\n".join(fea); open("build/font.fea", "w").write(fea)
addOpenTypeFeaturesFromString(f, fea, tables={"GSUB"})

pos = f["GPOS"].table
pos.LookupList.Lookup.append(buildLookup(buildSinglePos({g: buildValue({"XAdvance": -hmtx["space"][0]}) for g in ("gone", "gone.to")}, f.getReverseGlyphMap())))
pos.LookupList.LookupCount = len(pos.LookupList.Lookup)
for r in pos.FeatureList.FeatureRecord:
    if r.FeatureTag == "kern":
        r.Feature.LookupListIndex.append(pos.LookupList.LookupCount - 1); r.Feature.LookupCount += 1

n = f["name"]
for r in list(n.names):
    if r.nameID in (0, 13, 14): continue
    n.removeNames(nameID=r.nameID)
for i, v in {1: FAMILY, 2: "Regular", 3: "LetsDelveIntoThisSans-2.0", 4: FAMILY, 5: "Version 2.000", 6: "LetsDelveIntoThisSans-Regular",
             10: "Inter (OFL) with an OpenType program that turns human writing into AI slop. calt off shows the original."}.items():
    n.setName(v, i, 3, 1, 0x409)
f["post"].formatType = 3.0 if "--names" not in sys.argv else 2.0
f.save("docs/fonts/LetsDelveIntoThisSans.ttf"); f.flavor = "woff2"; f.save("docs/fonts/LetsDelveIntoThisSans.woff2")
from stamp import stamp; stamp()
print(f"{len(V) + len(N) + len(W) + len(P)} entries, {len(carriers)} outputs, {len(rules)} phrase rules, {len(order)} glyphs")
long = sorted({t for t in carriers if len(t) > 40}, key=len)
if long: print("long, may overflow narrow columns:", long)
