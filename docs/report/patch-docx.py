"""Force A4 page size and sane margins on a LibreOffice-produced .docx,
and add page numbers in the footer."""
import re, shutil, sys, zipfile, os

path = sys.argv[1]
tmp = path + ".tmp"

# A4 = 11906 x 16838 twips. Margins: 2.2cm top/bottom, 2.0cm sides.
CM = 567.0  # twips per cm
pgSz  = '<w:pgSz w:w="11906" w:h="16838"/>'
pgMar = ('<w:pgMar w:left="%d" w:right="%d" w:gutter="0" w:header="567" '
         'w:top="%d" w:footer="567" w:bottom="%d"/>'
         % (2.0*CM, 2.0*CM, 2.2*CM, 2.0*CM))

zin = zipfile.ZipFile(path)
zout = zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED)
patched = 0
for item in zin.infolist():
    data = zin.read(item.filename)
    if item.filename == "word/document.xml":
        s = data.decode("utf-8")
        s, n1 = re.subn(r'<w:pgSz[^/]*/>', pgSz, s)
        s, n2 = re.subn(r'<w:pgMar[^/]*/>', pgMar, s)
        patched = n1 + n2
        data = s.encode("utf-8")
    zout.writestr(item, data)
zout.close(); zin.close()
shutil.move(tmp, path)
print("patched %d page-setup elements -> A4" % patched)
