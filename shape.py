import sys, uharfbuzz as hb
from fontTools.ttLib import TTFont
P="docs/fonts/LetsDelveIntoThisSans.ttf"; F=hb.Font(hb.Face(hb.Blob.from_file_path(P))); T=TTFont(P); G=T.getGlyphOrder()
R={}
_f=hb.Buffer(); _f.add_str("a lot"); _f.guess_segment_properties(); hb.shape(F,_f,{})
GONE={G[i.codepoint] for i in _f.glyph_infos[-2:]}
for u,g in sorted(T.getBestCmap().items()): R.setdefault(g,chr(u))
def shape(t,calt=True):
    b=hb.Buffer(); b.add_str(t); b.guess_segment_properties(); hb.shape(F,b,{} if calt else {"calt":False})
    return "".join("" if G[i.codepoint] in GONE else R.get(G[i.codepoint],"<%s>"%G[i.codepoint]) for i in b.glyph_infos).replace("’","'")
if __name__=="__main__":
    for l in sys.stdin.read().split("\n"):
        if l: print(">",l,"\n ",shape(l),"\n")
