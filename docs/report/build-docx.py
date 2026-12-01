"""REPORT.md -> styled HTML that LibreOffice can turn into a decent .docx.

Two LibreOffice quirks are worked around here:
  * <img width="15cm"> is invalid HTML (that attribute is pixels only) and
    LibreOffice collapses such images to nothing -- sizes go in CSS instead.
  * every newline inside <pre> becomes its own paragraph, inheriting the
    body's paragraph spacing, so code blocks come out double-spaced --
    they are rebuilt as one paragraph with <br/> line breaks.
"""
import io, os, re, sys, base64
import markdown
from PIL import Image

SCRATCH = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = "docs/report/REPORT.md", "docs/report/REPORT.html"
BASE = os.path.dirname(os.path.abspath(SRC))
TMP = os.path.join(SCRATCH, "img")
os.makedirs(TMP, exist_ok=True)

html = markdown.markdown(io.open(SRC, encoding="utf-8").read(),
    extensions=["tables", "fenced_code", "sane_lists", "attr_list"],
    output_format="html5")

# ---- images: resize, embed as data URIs, size via CSS ----
MAX_W_CM, MAX_H_CM, MAX_PX = 14.0, 15.0, 1700
before = after = 0
sizes = []

def fix_img(m):
    global before, after
    src, alt = m.group("src"), m.group("alt")
    path = os.path.normpath(os.path.join(BASE, src))
    if not os.path.exists(path):
        print("!! missing image:", path); sys.exit(1)
    before += os.path.getsize(path)
    im = Image.open(path).convert("RGB")
    w, h = im.size
    if w > MAX_PX:
        h = int(round(h * MAX_PX / float(w))); w = MAX_PX
        im = im.resize((w, h), Image.LANCZOS)
    small = os.path.join(TMP, os.path.basename(path))
    im.save(small, "PNG", optimize=True)
    after += os.path.getsize(small)
    w_cm = MAX_W_CM; h_cm = w_cm * h / float(w)
    if h_cm > MAX_H_CM:
        h_cm = MAX_H_CM; w_cm = h_cm * w / float(h)
    sizes.append((os.path.basename(path), round(w_cm, 1), round(h_cm, 1)))
    b64 = base64.b64encode(io.open(small, "rb").read()).decode("ascii")
    return ('<img src="data:image/png;base64,%s" alt="%s" '
            'style="width:%.2fcm;height:%.2fcm" />' % (b64, alt, w_cm, h_cm))

html, n_img = re.subn(r'<img alt="(?P<alt>[^"]*)" src="(?P<src>[^"]+)"\s*/?>',
                      fix_img, html)

# an image sits alone in a <p>; centre that paragraph
html = re.sub(r'<p>(<img [^>]+/>)</p>', r'<p class="figure">\1</p>', html)

# ---- code blocks: one paragraph, <br/> between lines ----
def fix_pre(m):
    body = m.group(1)
    lines = body.split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    out = []
    for ln in lines:
        stripped = ln.lstrip(" ")
        indent = "&nbsp;" * (len(ln) - len(stripped))
        out.append(indent + stripped)
    return '<p class="code">' + "<br/>\n".join(out) + "</p>"

html, n_pre = re.subn(r'<pre><code[^>]*>(.*?)</code></pre>', fix_pre, html,
                      flags=re.S)

css = io.open(os.path.join(SCRATCH, "report.css"), encoding="utf-8").read()
doc = ('<!DOCTYPE html>\n<html><head>\n<meta charset="utf-8" />\n'
       '<title>Multi-Branch Bank Network: Design and Implementation Report'
       '</title>\n<style>%s</style>\n</head>\n<body>\n%s\n</body></html>\n'
       % (css, html))
io.open(OUT, "w", encoding="utf-8").write(doc)

print("images embedded:  %d   (%.1f MB -> %.1f MB)" % (n_img, before/1e6, after/1e6))
print("code blocks fixed: %d" % n_pre)
print("largest figures:  " + ", ".join(
    "%s %sx%scm" % s for s in sorted(sizes, key=lambda x: -x[2])[:3]))
print("wrote %s (%.1f MB)" % (OUT, os.path.getsize(OUT)/1e6))
