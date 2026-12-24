"""Reads src/slop.txt and expands verbs and nouns into all their forms."""
import re
IRR = {  # base: past, past participle
 "make":"made","get":"got gotten","find":"found","know":"knew known","teach":"taught","say":"said","tell":"told","give":"gave given",
 "keep":"kept","buy":"bought","sell":"sold","pay":"paid","eat":"ate eaten","drink":"drank drunk","run":"ran run","go":"went gone",
 "write":"wrote written","read":"read read","see":"saw seen","meet":"met","break":"broke broken","forget":"forgot forgotten","lose":"lost",
 "win":"won","sleep":"slept","send":"sent","bring":"brought","choose":"chose chosen","lead":"led","grow":"grew grown","hold":"held",
 "throw":"threw thrown","wake":"woke woken","hang":"hung","think":"thought","feel":"felt","fight":"fought","fly":"flew flown",
 "drive":"drove driven","leave":"left","shut":"shut","become":"became become","let":"let","quit":"quit","steal":"stole stolen","lie":"lied",
 "draw":"drew drawn","sing":"sang sung","hear":"heard","speak":"spoke spoken","wear":"wore worn","hide":"hid hidden","fall":"fell fallen",
 "sit":"sat","stand":"stood","swim":"swam swum","spend":"spent","begin":"began begun","hurt":"hurt","build":"built","learn":"learned",
 "take":"took taken","come":"came come","put":"put","set":"set","shed":"shed","dig":"dug","fall":"fell fallen","understand":"understood",
 "seek":"sought","hunt":"hunted","strive":"strove striven","shake":"shook shaken","bear":"bore borne","rise":"rose risen","spring":"sprang sprung",
 "oversee":"oversaw overseen","foresee":"foresaw foreseen","withdraw":"withdrew withdrawn","mean":"meant","cast":"cast","have":"had","belt":"belted",
 "lend":"lent","weave":"wove woven","be":"was been","split":"split","burn":"burned","trim":"trimmed","self-upskill":"self-upskilled","beam":"beamed",
 "catch":"caught","don":"donned","light":"lit","swap":"swapped","slip":"slipped"}
DOUBLE = set("ship stop plan drop trim get run win begin forget sit dig cut put set let rob nod chat swap slip step wrap tap jog don swim beg".split())
def verb(w):
    """base -> [base, -s, past, -ing, participle]"""
    if w == "be": return ["be", "is", "was", "being", "been"]
    s = "has" if w == "have" else w + "es" if re.search("(s|x|z|ch|sh|o)$", w) else w[:-1] + "ies" if re.search("[^aeiou]y$", w) else w + "s"
    d = w + w[-1] if w in DOUBLE else w
    ing = w[:-2] + "ying" if w.endswith("ie") else d[:-1] + "ing" if d.endswith("e") and not d.endswith(("ee", "oe", "ye")) else d + "ing"
    if w in IRR:
        p = IRR[w].split(); past, pp = p[0], p[-1]
    else: past = pp = w + "d" if w.endswith("e") else w[:-1] + "ied" if re.search("[^aeiou]y$", w) else d + "ed"
    return [w, s, past, ing, pp]
PL = {"person":"people","man":"men","woman":"women","child":"children","life":"lives","wife":"wives","human being":"human beings","half":"halves","content":"content","correspondence":"correspondence","communication":"communications","affection":"affection","footage":"footage"}
def plural(w):
    if w in PL: return PL[w]
    if re.search("(s|x|z|ch|sh)$", w): return w + "es"
    if re.search("[^aeiou]y$", w): return w[:-1] + "ies"
    return w + "s"
def mark(t, k, last):
    """Inflect form k at the *marked word, else the first (verbs) or the head word (nouns)."""
    w = t.split(" ")
    i = next((i for i, x in enumerate(w) if x[0] == "*"), None)
    w = [x.lstrip("*") for x in w]
    if i is None:
        i = 0
        if last:                                    # "piece of the puzzle" -> "pieces of the puzzle"
            i = next((j - 1 for j, x in enumerate(w) if j and x in ("of", "to", "in", "on", "around", "outside", "full")), len(w) - 1)
    w[i] = plural(w[i]) if last else verb(w[i])[k]
    return " ".join(w)
def load(path="src/slop.txt"):
    sec, S = None, {}
    for l in open(path, encoding="utf8"):
        l = l.strip()
        if not l or l[0] == "#": continue
        if l[0] == "[": sec = S.setdefault(l[1:-1], []); continue
        sec.append(l)
    split = lambda l: (l.split(" = ")[0], [x.strip() for x in l.split(" = ")[1].split(";")])
    V, N, ctx = {}, {}, set()
    for l in S["verbs"]:
        k, vs = split(l); flag = k[0] == "~"; k = k.lstrip("~")
        kw = k.split(" ")
        f = verb(kw[0])
        for i, form in enumerate(f):
            key = " ".join([form] + kw[1:])
            if i == 4 and form == f[2]: continue
            out = [mark(v, i, False) for v in vs]
            if key in V and i == 4: continue
            V[key] = out
            if flag and (i == 0 or key == "read"): ctx.add(key)
    ctx.add("left")
    for l in S["nouns"]:
        k, vs = split(l); flag = k[0] == "~"; k = k.lstrip("~"); mass = k[-1] == "-"; k = k.rstrip("-")
        if k in N:
            N[k] += [v.replace("*", "") for v in vs if v not in N[k]]
        else: N[k] = [v.replace("*", "") for v in vs]
        if flag: ctx.add(k)
        if not mass:
            p = plural(k); N[p] = [mark(v, 0, True) for v in vs]
            if flag: ctx.add(p)
    W = dict(split(l) for l in S["words"]); P = dict(split(l) for l in S["phrases"])
    for k in set(N) & set(W): N.pop(k)
    for k in set(V):
        if " " in k and k in P: V.pop(k)
    return V, N, W, P, ctx, {k: S[k] for k in ("openers", "is", "punchlines", "closers")}
if __name__ == "__main__":
    V, N, W, P, c, _ = load()
    import random
    print(len(V), len(N), len(W), len(P)); random.seed(4)
    for D in (V, N):
        for k in random.sample(sorted(D), 45): print(k, "=", "; ".join(D[k]))
