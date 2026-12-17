"""Convert a Strict-OOXML .docx (purl.oclc.org namespaces, unit-suffixed measures) to Transitional so python-docx can open it.
Never modifies the source file."""
import re, zipfile
NS = {
 "http://purl.oclc.org/ooxml/wordprocessingml/main": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
 "http://purl.oclc.org/ooxml/officeDocument/relationships": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
 "http://purl.oclc.org/ooxml/officeDocument/math": "http://schemas.openxmlformats.org/officeDocument/2006/math",
 "http://purl.oclc.org/ooxml/drawingml/main": "http://schemas.openxmlformats.org/drawingml/2006/main",
 "http://purl.oclc.org/ooxml/drawingml/wordprocessingDrawing": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
 "http://purl.oclc.org/ooxml/officeDocument/extendedProperties": "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties",
 "http://purl.oclc.org/ooxml/officeDocument/customXml": "http://schemas.openxmlformats.org/officeDocument/2006/customXml",
 "http://purl.oclc.org/ooxml/officeDocument/docPropsVTypes": "http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes",
}
def _fix_text(s, name):
    for a, b in NS.items():
        s = s.replace(a, b)
    # rel types: .../officeDocument/relationships/X (already replaced above for the base)
    s = s.replace("http://schemas.openxmlformats.org/officeDocument/2006/extended-properties\"", "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties\"")
    s = s.replace("relationships/extendedProperties", "relationships/extended-properties")
    s = s.replace(' w:conformance="strict"', '')
    if name.startswith("word/") and name.endswith(".xml"):
        def meas(m):
            attr, val, unit = m.group(1), float(m.group(2)), m.group(3)
            if attr in ("w:space",) and False:
                pass
            f = {"pt": 20, "mm": 56.6929, "cm": 566.929, "in": 1440, "pc": 240, "pi": 240}[unit]
            return '%s="%d"' % (attr, round(val * f))
        # border w:space is in points in Transitional; leave those (they are plain integers already)
        s = re.sub(r'(w:(?!sz\b|space\b)[A-Za-z]+)="(-?[0-9]*\.?[0-9]+)(pt|mm|cm|in|pc|pi)"', meas, s)
        s = re.sub(r'(w:space)="(-?[0-9]*\.?[0-9]+)(pt)"', lambda m: '%s="%d"' % (m.group(1), round(float(m.group(2)) * 20)), s)
        s = re.sub(r'(w:(?:percent|val))="([0-9]+)%"', r'\1="\2"', s)
        # logical start/end -> left/right (Transitional); keep <w:start w:val="1"/> in numbering levels
        s = re.sub(r'(<w:(?:start|end)) w:val="(single|double|nil|none|dotted|dashed|thick)"', lambda m: m.group(1).replace('start','left').replace('end','right') + ' w:val="' + m.group(2) + '"', s)
        s = re.sub(r' w:start="', ' w:left="', s)
        s = re.sub(r' w:end="', ' w:right="', s)
        s = s.replace('w:val="start"', 'w:val="left"').replace('w:val="end"', 'w:val="right"')
    return s
def convert(src, dst):
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zi.infolist():
            data = zi.read(it.filename)
            if it.filename.endswith((".xml", ".rels")):
                data = _fix_text(data.decode("utf8"), it.filename).encode("utf8")
            zo.writestr(it.filename, data)
if __name__ == "__main__":
    import sys; convert(sys.argv[1], sys.argv[2])
