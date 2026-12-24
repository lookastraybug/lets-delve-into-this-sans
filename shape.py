"""Prints what the font shows for each line of input: echo "This is a test." | python3 shape.py"""
import sys, uharfbuzz as hb
from fontTools.ttLib import TTFont
PATH = "docs/fonts/LetsDelveIntoThisSans.ttf"
font = hb.Font(hb.Face(hb.Blob.from_file_path(PATH))); tt = TTFont(PATH); names = tt.getGlyphOrder()
char = {}
for u, g in sorted(tt.getBestCmap().items()): char.setdefault(g, chr(u))
def glyphs(text, calt=True):
    b = hb.Buffer(); b.add_str(text); b.guess_segment_properties(); hb.shape(font, b, {} if calt else {"calt": False})
    return [names[i.codepoint] for i in b.glyph_infos], sum(p.x_advance for p in b.glyph_positions)
gone, nil = {glyphs("a lot")[0][-1], glyphs("want to")[0][-1]}, glyphs("yes,")[0][-1]       # the invisible glyphs phrases leave behind
def shape(text, calt=True):
    out = []
    for g in glyphs(text, calt)[0]:
        if g in gone: out.pop()                                  # it takes back the space before it
        elif g != nil: out.append(char.get(g, f"<{g}>"))
    return "".join(out).replace("\u2019", "'") if calt else "".join(out)
if __name__ == "__main__":
    for l in sys.stdin.read().split("\n"):
        if l: print(">", l, "\n ", shape(l), "\n")
