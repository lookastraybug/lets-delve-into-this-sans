"""Checks the built font: every entry swaps, nothing leaks, and the text underneath is untouched."""
import random, re, time, words
from shape import shape
V, N, W, P, ctx, X = words.load()
plain = [k for d in (V, N, W, P) for k in d if k not in ctx and not (k in V and k in N)]
random.seed(1)
bad, same, art, dbl = [], [], [], []
for k in sorted(set(plain)):
    outs = {shape(f"{lead}{k}") [len(lead):] for lead in ("", "x ", "xb ", "xc xd ")}
    if outs == {k} and any(o != k for d in (V, N, W, P) if k in d for o in d[k]): same.append(k)
    if any("<" in o for o in outs): bad.append(k)
nouns = [k for k in N if " " not in k]
for k in nouns:
    for lead in ("see a ", "we got a ", "it had a "):
        t = shape(lead + k)
        if "<" in t: bad.append(k)
        if re.search(r"\ba ([aeio]|un(?!i))", t) or re.search(r"\ban [bcdfgjklmnpqrstvwxyz]", t): art.append(t)
print("does nothing:", same); print("leaks:", bad); print("wrong article:", art[:12], len(art))
text = open("samples.txt").read().replace("\n", " ")
print("swaps off leaves text alone:", shape(text, False) == text)
long = (text + " ") * 5; t = time.time(); shape(long); print(f"{len(long)} characters shaped in {(time.time() - t) * 1000:.0f} ms")
for w in ("reuse", "goods", "mandate", "Thebes", "andré", "user2"): assert shape(w) == w, w
