"""Turns a cover letter (plain text) into a PDF, Word, Rich Text or plain text file.

Standard library only, so the pod needs nothing installed. A blank line starts a new paragraph.
"""
import io, re, unicodedata, zipfile
from xml.sax.saxutils import escape

TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "rtf": "application/rtf",
    "txt": "text/plain; charset=utf-8",
}

# Helvetica letter widths (1/1000 of the font size) for characters 32-126; others in EXTRA.
WIDTHS = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278,
          556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 278, 584, 584, 584, 556,
          1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778,
          667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556,
          333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556,
          556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584]
EXTRA = {"\u00b7": 278, "\u2018": 222, "\u2019": 222, "\u201c": 333, "\u201d": 333,
         "\u2022": 350, "\u2026": 1000, "\u2014": 1000, "\u00a0": 278}


def clean(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "".join(c for c in text if c in "\n\t" or unicodedata.category(c) not in ("Cc", "Cs"))
    return re.sub(r"\n{3,}", "\n\n", text.replace("\t", "    ")).strip()


def paragraphs(text):
    return [p.split("\n") for p in clean(text).split("\n\n")]


def filename(company, kind):
    company = unicodedata.normalize("NFKD", company or "").encode("ascii", "ignore").decode()
    company = re.sub(r"[^A-Za-z0-9 &.,'()+-]", " ", company)
    company = re.sub(r"\s+", " ", company)[:60].strip(" .")
    return "Grayson Cox Cover Letter" + (f" - {company}" if company else "") + "." + kind


# ---------------- PDF ----------------
def latin(text):
    """Keep what the built-in PDF font can draw; swap or drop the rest."""
    out = ""
    for c in text:
        try:
            c.encode("cp1252")
            out += c
        except UnicodeEncodeError:
            out += {"\u2010": "-", "\u2011": "-", "\u2212": "-", "\u2192": "->"}.get(
                c, unicodedata.normalize("NFKD", c).encode("ascii", "ignore").decode())
    return out


def width(text, size):
    return sum(WIDTHS[ord(c) - 32] if 32 <= ord(c) < 127 else EXTRA.get(c, 611) for c in text) * size / 1000


def wrap(line, size, room):
    out, cur = [], ""
    for word in line.split(" "):
        if cur and width(cur + " " + word, size) > room:
            out.append(cur)
            cur = word
        else:
            cur = cur + " " + word if cur else word
        while width(cur, size) > room:      # one very long word or web address
            n = len(cur) - 1
            while width(cur[:n], size) > room:
                n -= 1
            out.append(cur[:n])
            cur = cur[n:]
    return out + [cur]


def pdf(text):
    size, lead, gap, margin, w, h = 11, 15.5, 9, 72, 612, 792
    pages, y = [[]], h - margin - size
    for para in paragraphs(latin(text)):
        for line in para:
            for piece in wrap(line, size, w - 2 * margin):
                if y < margin:
                    pages.append([])
                    y = h - margin - size
                raw = piece.encode("cp1252").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
                pages[-1].append(b"BT /F1 %d Tf %d %.2f Td (%s) Tj ET" % (size, margin, y, raw))
                y -= lead
        y -= gap
    kids = " ".join(f"{5 + 2 * i} 0 R" for i in range(len(pages)))
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode(),
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
            b"<< /Title (Cover Letter) /Author (Grayson Cox) >>"]
    for i, lines in enumerate(pages):
        body = b"\n".join(lines)
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w} {h}] /Contents {6 + 2 * i} 0 R "
                    "/Resources << /Font << /F1 3 0 R >> >> >>".encode())
        objs.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(body), body))
    out, at = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n", []
    for i, o in enumerate(objs, 1):
        at.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (i, o)
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % a for a in at)
    return out + b"trailer\n<< /Size %d /Root 1 0 R /Info 4 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)


# ---------------- Word ----------------
XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
OOXML = "http://schemas.openxmlformats.org/"


def docx(text):
    def para(lines):
        runs = "<w:br/>".join(f'<w:t xml:space="preserve">{escape(l)}</w:t>' for l in lines)
        return f"<w:p><w:r>{runs}</w:r></w:p>"
    files = {
        "[Content_Types].xml": f'{XML}<Types xmlns="{OOXML}package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            f'<Override PartName="/word/document.xml" ContentType="{TYPES["docx"]}.main+xml"/>'
            '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>',
        "_rels/.rels": f'{XML}<Relationships xmlns="{OOXML}package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{OOXML}officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
        "word/_rels/document.xml.rels": f'{XML}<Relationships xmlns="{OOXML}package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{OOXML}officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>',
        "word/styles.xml": f'{XML}<w:styles xmlns:w="{OOXML}wordprocessingml/2006/main"><w:docDefaults>'
            '<w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="22"/><w:lang w:val="en-US"/></w:rPr></w:rPrDefault>'
            '<w:pPrDefault><w:pPr><w:spacing w:after="180" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style></w:styles>',
        "word/document.xml": f'{XML}<w:document xmlns:w="{OOXML}wordprocessingml/2006/main"><w:body>'
            + "".join(para(p) for p in paragraphs(text))
            + '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
              'w:header="720" w:footer="720" w:gutter="0"/></w:sectPr></w:body></w:document>',
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


# ---------------- Rich Text / plain ----------------
def rtf(text):
    def enc(s):
        s = re.sub(r"([\\{}])", r"\\\1", s)
        units = lambda c: memoryview(c.encode("utf-16-le")).cast("h")
        return "".join(c if ord(c) < 128 else "".join(f"\\u{u}?" for u in units(c)) for c in s)
    body = "\\par\n".join("\\line\n".join(enc(l) for l in p) for p in paragraphs(text))
    return ("{\\rtf1\\ansi\\deff0{\\fonttbl{\\f0 Calibri;}}\\paperw12240\\paperh15840"
            "\\margl1440\\margr1440\\margt1440\\margb1440\\f0\\fs22\\sa180\n" + body + "\\par}").encode("ascii")


def txt(text):
    return clean(text).replace("\n", "\r\n").encode("utf-8")


def make(kind, text):
    return {"pdf": pdf, "docx": docx, "rtf": rtf, "txt": txt}[kind](text)
