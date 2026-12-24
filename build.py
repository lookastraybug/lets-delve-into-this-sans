"""Let's Delve Into This Sans: Inter, plus an OpenType GSUB program that slopifies what you type.
No model, no JavaScript. Run: python3 build.py"""
import io, sys
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools import subset

FAMILY = "Let's Delve Into This Sans"
def rows(path):
    for l in open(path, encoding="utf8"):
        l = l.rstrip("\n")
        if l and l[0] != "#":
            k, v = (" - ", "\u2014") if l.startswith(" - ") else l.split(" = ", 1)
            yield k, v

# ---- base font: Latin subset of Inter, weight axis kept, original GSUB dropped
f = instantiateVariableFont(TTFont("src/Inter.ttf"), {"opsz": 20})
for g in f.getGlyphOrder(): f["gvar"].variations.setdefault(g, [])
o = subset.Options(); o.layout_features = ["kern"]; o.name_IDs = ["*"]; o.notdef_outline = True; o.hinting = False
s = subset.Subsetter(o)
s.populate(unicodes=[*range(0x20, 0x7f), *range(0xa0, 0x180), 0x2013, 0x2014, 0x2018, 0x2019, 0x201c, 0x201d,
                     0x2022, 0x2026, 0x20ac, 0x2122, 0x2190, 0x2192])
s.subset(f)
for t in ("GSUB", "HVAR", "MVAR", "STAT", "DSIG"):
    if t in f: del f[t]
cmap = f.getBestCmap()
encoded = [cmap[u] for u in sorted(cmap)]
order, glyf, hmtx, gvar = f.getGlyphOrder()[:], f["glyf"], f["hmtx"], f["gvar"]
def add(name, glyph=None, adv=0):
    order.append(name); glyf.glyphs[name] = glyph or Glyph(); hmtx[name] = (adv, getattr(glyph, "xMin", 0) if glyph else 0)
    gvar.variations[name] = []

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
forms = lambda e: cls(f"{x}.{e}" for x in AZ)
LANY = cls(word + ["apos.in"] + [f"{x}.{e}" for x in AZ for e in "seb"])
TL = cls(low); 

def toks(text):
    """Text -> the marked glyphs it looks like after the boundary lookups ran."""
    out = []
    for i, c in enumerate(text):
        isw = lambda j: 0 <= j < len(text) and (text[j].isalnum() or text[j] == "'")
        if c.isalpha():
            a, b = not isw(i-1), not isw(i+1)
            out.append(cmap[ord(c)] + (".b" if a and b else ".s" if a else ".e" if b else ""))
        elif c == "'": out.append("apos.in")
        else: out.append(cmap[ord(c)])
    return " ".join(out)
def seq(text): return " ".join(cmap[ord(c)] for c in text.replace("'", "\u2019"))

# ---- dictionary. Each known word collapses to a token glyph; phrases are then matched on tokens.
carriers, tokens, solo, rules, lower_i, lig_extra = {}, {}, {}, {}, {}, {}
def carrier(text):
    if text not in carriers:
        carriers[text] = f"slop{len(carriers)}"; add(carriers[text])
    return carriers[text]
def token(w):
    if not any(c.isalpha() for c in w): return cmap[ord(w)]
    if w not in tokens:
        tokens[w] = f"tok{len(tokens)}"; add(tokens[w])
    return tokens[w]
cap = lambda s: s[:1].upper() + s[1:]
def rule(k, v, ctx=""):
    # The first word carries the whole output and the rest go zero-width. Browsers keep the glyphs at a
    # line's end and reshape the next line's start, so this is the layout that never wraps mid-phrase.
    ks = k.split(" ")
    return rules.setdefault((ctx, tuple(ks)), [carrier(v)] + ["gone"] * (len(ks) - 1))
add("gone"); add("gone.sp")
def put(k, v, ctx=""):
    if " " in k or ctx: return rule(k, v, ctx)[0]
    token(k); solo[k] = carrier(v); return solo[k]
entries = list(rows("src/slop.txt"))
for k, v in entries:
    if k == " - ": continue
    if not any(c.isalpha() for c in k): lig_extra[toks(k)] = carrier(v); continue
    if k[0] == ",":                     # ", but"
        w = k[2:]; dash, rest = v.split(" ", 1)
        rules[("", (",", w))] = [carrier(" " + dash), carrier(rest)]; token(w); continue
    if k[-1] == ",":                    # "yes,"
        for kk, vv in ((k, v), (cap(k), cap(v))):
            rules[("", (kk[:-1], ",,"))] = [carrier(vv[:-1]), carrier(vv[-1])]
        continue
    if k.startswith(("i ", "i'")):
        c = put("I" + k[1:], cap(v)); d = put(k, v)
        if v[0].islower(): lower_i[c] = put(k, v)
        continue
    put(k, v); put(cap(k), cap(v))
    if " " in k: put(" ".join(map(cap, k.split())), cap(v))
    if len(k) > 1 and "'" not in k: put(k.upper(), v.upper())
openers = list(rows("src/openers.txt"))
for k, v in openers:
    for kk in {k, cap(k)}: put(kk, v, ".")

# a/an agreement for the words we swapped in
def vowel(t):
    t = t.lower()
    return t[0] in "aeiou" and not t.startswith(("uni", "uti", "use", "one", "eu"))
plain = {c: t for t, c in carriers.items() if t[0].isalpha()}
V = cls(c for c, t in plain.items() if vowel(t)); C = cls(c for c, t in plain.items() if not vowel(t))
for n in ("an.low", "an.cap", "a.low", "a.cap", "not.now", "not.past", "not.s"): add(n)

# sentence memory: every glyph gets an invisible .n / .p twin meaning "we are inside an isn't-just"
ends = {"period", "exclam", "question"}
body = [g for g in dict.fromkeys(encoded + ["sparkles", "gone", "gone.sp"]) if g not in ends]
for g in body: add(g + ".n"); add(g + ".p")
kick = [k.strip() for k in open("src/kickers.txt") if k.strip()]
kl = [x for x in low]
groups = [cls(f"{g}.%s" for g in kl[i::len(kick)]) for i in range(len(kick))]
for st, vb in (("n", "it\u2019s"), ("p", "it was")):
    for i, k in enumerate(kick): 
        for e in ("period", "exclam"): add(f"kick.{st}{i}.{e}")

fea = ["languagesystem DFLT dflt; languagesystem latn dflt;"]
A = fea.append
A(f"@W={cls(word)}; @AZ={cls(AZ)}; @S={forms('s')}; @E={forms('e')}; @B={forms('b')}; @ANY={LANY};")
A(f"@BODY={cls(body)}; @N={cls(g+'.n' for g in body)}; @P={cls(g+'.p' for g in body)};")
A("lookup L_apos { sub @W [quotesingle quoteright]' @W by apos.in; } L_apos;")
A("lookup L_start { ignore sub @ANY @AZ'; sub @AZ' by @S; } L_start;")
A("lookup L_end { ignore sub [@AZ @S]' @ANY; sub @AZ' by @E; sub @S' by @B; } L_end;")
# "... is a ..." -> "... isn't just a ...", unless it's there/here/what/who is
art = ["a.b", "a.s n.e", "t.s h e.e", "m.s y.e"]
be = [("is", "not.now"), ("was", "not.past")]
A("lookup M_is { " + " ".join(f"sub {toks(w)} by {n};" for w, n in be) + " sub apos.in s.e by not.s; } M_is;")
A("lookup L_not {")
for w in ("there", "here", "what", "who", "where", "how", "which", "that", "as"):
    for k in (w, cap(w)):
        if w == "that": continue
        for b, _ in be:
            t = toks(b).split(); A(f" ignore sub {toks(k)} space {t[0]}' {' '.join(x + chr(39) for x in t[1:])} space;")
        t = toks(k).split(); t[-1] = cmap[ord(k[-1])]
        A(f" ignore sub {' '.join(t)} apos.in' s.e' space;")
for a in art:
    for b, _ in be:
        t = toks(b).split(); A(f" sub {LANY} space {t[0]}' lookup M_is {' '.join(x + chr(39) for x in t[1:])} space {a};")
    A(f" sub [i.s I.s] t apos.in' lookup M_is s.e' space {a};")
    A(f" sub [t.s T.s] h a t apos.in' lookup M_is s.e' space {a};")
A("} L_not;")
for _, ks in list(rules):
    for w in ks:
        if w not in (",", ",,"): token(w)
A("lookup L_tok useExtension {"); fea += [f" sub {toks(w)} by {t};" for w, t in tokens.items() if len(toks(w).split()) > 1]
fea += [f" sub {k} by {c};" for k, c in lig_extra.items() if " " in k]; A("} L_tok;")
one = [(toks(w), t) for w, t in tokens.items() if " " not in toks(w)] + [(k, c) for k, c in lig_extra.items() if " " not in k]
A("lookup L_tok1 { " + " ".join(f"sub {k} by {t};" for k, t in one) + " } L_tok1;")
A("lookup L_dash { sub space hyphen' space by emdash; } L_dash;")
banks = []                              # single-substitution tables, packed greedily so no table conflicts
def bank(g, c):
    for i, b in enumerate(banks):
        if b.get(g, c) == c: b[g] = c; return i
    banks.append({g: c}); return len(banks) - 1
prog = []
for (ctx, ks), cs in sorted(rules.items(), key=lambda r: (-len(r[0][1]), r[0][0] == "")):
    parts = []
    for w, c in zip(ks, cs):
        g = "comma" if w in (",", ",,") else tokens[w]
        i = bank(g, c)
        if w == ",,": parts.append(f"{g}' lookup B{i}")
        else: parts.append(("space' " + (f"lookup B{bank('space', 'gone.sp')} " if c == "gone" else "") if parts else "") + f"{g}' lookup B{i}")
    stop = cls(["period", "exclam", "question", *lig_extra.values()])
    prog.append(f" sub {stop + ' space ' if ctx else ''}{' '.join(parts)};")
for i, b in enumerate(banks): A(f"lookup B{i} {{ " + " ".join(f"sub {g} by {c};" for g, c in b.items()) + f" }} B{i};")
A("lookup L_phrase useExtension {"); fea += prog; A("} L_phrase;")
A("lookup L_solo { " + " ".join(f"sub {tokens[w]} by {c};" for w, c in solo.items()) + " } L_solo;")
rest = {t: toks(w) for w, t in tokens.items() if w not in solo}
A("lookup L_untok { " + " ".join(f"sub {t} by {v};" for t, v in rest.items() if " " in v) + " } L_untok;")
A("lookup L_untok1 { " + " ".join(f"sub {t} by {v};" for t, v in rest.items() if " " not in v) + " } L_untok1;")
if lower_i:
    ks = list(lower_i)
    allc = cls(plain)
    A(f"lookup L_lower {{ sub [{LANY[1:-1]} comma {allc[1:-1]}] space {cls(ks)}' by {cls(lower_i[k] for k in ks)}; }} L_lower;")
A("lookup M_an { sub a.b by an.low; sub A.b by an.cap; } M_an;")
A("lookup M_a { sub a.s n.e by a.low; sub A.s n.e by a.cap; } M_a;")
A(f"lookup L_art {{ sub [a.b A.b]' lookup M_an space {V}; sub [a.s A.s]' lookup M_a n.e' space {C}; }} L_art;")
x = {**{c: seq(t) for t, c in carriers.items()}, "an.low": "a n", "an.cap": "A n", "a.low": "a space", "a.cap": "A space",
     "not.now": seq("isn't just") , "not.past": seq("wasn't just")}
x["a.low"], x["a.cap"] = "a", "A"
multi = {k: v for k, v in x.items() if " " in v}; single = {k: v for k, v in x.items() if " " not in v}
# the last glyph of "isn't just" carries the state
multi["not.now"] = seq(" isn't just").split(" ", 1)[1].rsplit(" ", 1)[0] + " t.n"
multi["not.s"] = "space " + multi["not.now"]
multi["not.past"] = seq("wasn't just").rsplit(" ", 1)[0] + " t.p"
A("lookup L_say useExtension {"); fea += [f" sub {k} by {v};" for k, v in multi.items()]; A("} L_say;")
A("lookup L_say1 { " + " ".join(f"sub {k} by {v};" for k, v in single.items()) + " } L_say1;")
A("lookup L_plain { sub @S by @AZ; sub @E by @AZ; sub @B by @AZ; sub apos.in by quoteright; } L_plain;")
A("lookup L_memory { sub @N @BODY' by @N; sub @P @BODY' by @P; } L_memory;")
A("lookup L_kick {")
A(f" ignore sub [@N @P] [period exclam]' {cls(word)};")
for st in "np":
    for i in range(len(kick)):
        for e in ("period", "exclam"): A(f" sub {groups[i] % ((st,)*groups[i].count('%s'))} {e}' by kick.{st}{i}.{e};")
A("} L_kick;")
A("lookup L_kicksay {")
for st, vb in (("n", "it's a"), ("p", "it was a")):
    for i, k in enumerate(kick):
        for e in ("period", "exclam"): A(f" sub kick.{st}{i}.{e} by {seq(' \u2014 ' + vb + ' ' + k)} {e};")
A("} L_kicksay;")
A("lookup L_forget { sub @N by @BODY; sub @P by @BODY; } L_forget;")
A("feature calt { " + " ".join(f"lookup {l};" for l in
  "L_apos L_start L_end L_not L_tok L_tok1 L_dash L_phrase L_solo L_untok L_untok1 L_lower L_art L_say L_say1 L_plain L_memory L_kick L_kicksay L_forget".split()) + " } calt;")
f.setGlyphOrder(order); glyf.glyphOrder = order; f["maxp"].numGlyphs = len(order)
if hasattr(glyf, "_reverseGlyphOrder"): glyf._reverseGlyphOrder = {}
import os; os.makedirs("build", exist_ok=True)
fea = "\n".join(fea); open("build/font.fea", "w").write(fea)
addOpenTypeFeaturesFromString(f, fea, tables={"GSUB"})

n = f["name"]
for r in list(n.names):
    if r.nameID in (0, 13, 14): continue
    n.removeNames(nameID=r.nameID)
for i, v in {1: FAMILY, 2: "Regular", 3: "LetsDelveIntoThisSans-1.0", 4: FAMILY, 5: "Version 1.000", 6: "LetsDelveIntoThisSans-Regular",
             10: "Inter (OFL) with an OpenType program that turns human writing into AI slop. calt off shows the original."}.items():
    n.setName(v, i, 3, 1, 0x409)
for a in f["fvar"].axes: a.axisNameID = n.addMultilingualName({"en": "Weight"}, minNameID=256)
for inst in f["fvar"].instances:
    w = int(inst.coordinates["wght"])
    inst.subfamilyNameID = n.addMultilingualName({"en": {100:"Thin",200:"ExtraLight",300:"Light",400:"Regular",500:"Medium",600:"SemiBold",700:"Bold",800:"ExtraBold",900:"Black"}[w]}, minNameID=256); inst.postscriptNameID = 0xFFFF
f["post"].formatType = 3.0 if "--names" not in sys.argv else 2.0
f.save("docs/fonts/LetsDelveIntoThisSans.ttf"); f.flavor = "woff2"; f.save("docs/fonts/LetsDelveIntoThisSans.woff2")
print(len(entries), "entries", len(openers), "openers", len(tokens), "tokens", len(rules), "phrase rules", len(banks), "banks", len(order), "glyphs")
print("long unbreakable:", sorted({t for t in carriers if len(t) > 32 and not t.isupper() and not t[0].isupper() or len(t) > 36 and not t.isupper()}, key=len))
