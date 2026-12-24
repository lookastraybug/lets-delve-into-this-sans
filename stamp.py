"""Puts a content hash on the font and script addresses in the pages, so that browsers never show an old copy.
build.py runs it. Run it by hand after editing docs/editor.js."""
import hashlib, re
def stamp():
    for page in ("docs/index.html", "docs/404.html"):
        s = open(page, encoding="utf-8").read()
        def tag(m):
            v = hashlib.sha256(open("docs/" + m[2].lstrip("/"), "rb").read()).hexdigest()[:8]
            return f"{m[1]}{m[2]}?v={v}{m[3]}"
        new = re.sub(r'(url\(|href="|src=")(/?(?:fonts/[\w.]+|editor\.js))(?:\?v=\w+)?([)"])', tag, s)
        if new != s: open(page, "w", encoding="utf-8").write(new)
if __name__ == "__main__": stamp()
