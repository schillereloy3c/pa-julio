"""Inserta contenido en el Dictamen con los mismos estilos, numeración, tablas y pies de tabla del documento."""
import copy, re
from docx.oxml.ns import qn
from docx.oxml import parse_xml

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'

def esc(t):
    return (t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))

def runs_xml(text, sz=None, bold_all=False, color=None, italic=False):
    """Texto con **negrita** opcional y subíndices _{x} / superíndices ^{x}."""
    out = []
    parts = re.split(r"(\*\*.+?\*\*|_\{.+?\}|\^\{.+?\})", text)
    for p in parts:
        if not p:
            continue
        b = bold_all; va = None
        if p.startswith("**"):
            p = p[2:-2]; b = True
        elif p.startswith("_{"):
            p = p[2:-1]; va = "subscript"
        elif p.startswith("^{"):
            p = p[2:-1]; va = "superscript"
        rpr = ""
        if b: rpr += "<w:b/><w:bCs/>"
        if italic: rpr += "<w:i/><w:iCs/>"
        if color: rpr += f'<w:color w:val="{color}"/>'
        if sz: rpr += f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'
        if va: rpr += f'<w:vertAlign w:val="{va}"/>'
        out.append(f'<w:r>{"<w:rPr>"+rpr+"</w:rPr>" if rpr else ""}<w:t xml:space="preserve">{esc(p)}</w:t></w:r>')
    return "".join(out)


class Builder:
    def __init__(self, doc, anchor_el, numId_titles, numId_bullets=1):
        self.doc = doc
        self.anchor = anchor_el          # se inserta antes de este elemento
        self.nt = numId_titles
        self.nb = numId_bullets

    def _ins(self, xml):
        el = parse_xml(xml)
        self.anchor.addprevious(el)
        return el

    def page_break(self):
        self._ins(f'<w:p {W}><w:r><w:br w:type="page"/></w:r></w:p>')

    def anejo(self, title):
        self._ins(f'<w:p {W}><w:pPr><w:pStyle w:val="Ttuloanejo"/></w:pPr>{runs_xml(title)}</w:p>')

    def h1(self, t):
        self._ins(f'<w:p {W}><w:pPr><w:pStyle w:val="Ttulo1Anejos"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="{self.nt}"/></w:numPr></w:pPr>{runs_xml(t)}</w:p>')

    def h2(self, t):
        self._ins(f'<w:p {W}><w:pPr><w:pStyle w:val="Ttulo2Anejos"/><w:numPr><w:ilvl w:val="1"/><w:numId w:val="{self.nt}"/></w:numPr></w:pPr>{runs_xml(t)}</w:p>')

    def p(self, t, center=False, italic=False, highlight=None, keep=False):
        ppr = ""
        if center: ppr += '<w:jc w:val="center"/>'
        if keep: ppr += '<w:keepNext/>'
        r = runs_xml(t, italic=italic)
        if highlight:
            r = r.replace("<w:r><w:t", f'<w:r><w:rPr><w:highlight w:val="{highlight}"/></w:rPr><w:t').replace("<w:rPr><w:b/>", f'<w:rPr><w:highlight w:val="{highlight}"/><w:b/>')
        self._ins(f'<w:p {W}>{"<w:pPr>"+ppr+"</w:pPr>" if ppr else ""}{r}</w:p>')

    def eq(self, t):
        """Fórmula: párrafo centrado en cursiva, como las del Anejo IX."""
        self._ins(f'<w:p {W}><w:pPr><w:keepNext/><w:jc w:val="center"/></w:pPr>{runs_xml(t, italic=True)}</w:p>')

    def src(self, t):
        """Línea 'Fuente:' bajo cada fórmula (criterio del Anejo IX, apartado 15.14)."""
        self._ins(f'<w:p {W}><w:pPr><w:spacing w:before="0" w:after="120"/></w:pPr>{runs_xml("Fuente: ", bold_all=True, sz=18)}{runs_xml(t, sz=18)}</w:p>')

    def bullet(self, t):
        self._ins(f'<w:p {W}><w:pPr><w:pStyle w:val="Prrafodelista"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="{self.nb}"/></w:numPr></w:pPr>{runs_xml(t)}</w:p>')

    def caption(self, t, kind="Tabla"):
        self._ins(f'<w:p {W}><w:pPr><w:pStyle w:val="Descripcin"/></w:pPr><w:r><w:t xml:space="preserve">{kind} </w:t></w:r>'
                  f'<w:fldSimple w:instr=" SEQ {kind} \\* ARABIC "><w:r><w:rPr><w:noProof/></w:rPr><w:t>1</w:t></w:r></w:fldSimple>'
                  f'<w:r><w:t xml:space="preserve">. {esc(t)}</w:t></w:r></w:p>')

    def table(self, header, rows, widths=None, caption=None, align=None, bold_last=False, sz=15):
        n = len(header)
        total = 8504
        if widths is None:
            widths = [total // n] * n
        else:
            s = sum(widths); widths = [int(w * total / s) for w in widths]
        align = align or (["left"] + ["center"] * (n - 1))
        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)

        def cell(txt, w, head=False, al="center", bold=False):
            shd = '<w:shd w:val="clear" w:color="auto" w:fill="156082" w:themeFill="accent1"/>' if head else ""
            rp = runs_xml(str(txt), sz=sz, bold_all=head or bold, color="FFFFFF" if head else None)
            return (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shd}<w:vAlign w:val="center"/></w:tcPr>'
                    f'<w:p><w:pPr><w:spacing w:before="20" w:after="20"/><w:jc w:val="{"center" if head else al}"/></w:pPr>{rp}</w:p></w:tc>')
        trs = ['<w:tr><w:trPr><w:tblHeader/><w:jc w:val="center"/></w:trPr>' + "".join(cell(h, w, True) for h, w in zip(header, widths)) + "</w:tr>"]
        for i, r in enumerate(rows):
            b = bold_last and i == len(rows) - 1
            trs.append('<w:tr><w:trPr><w:cantSplit/><w:jc w:val="center"/></w:trPr>' + "".join(cell(v, w, False, a, b) for v, w, a in zip(r, widths, align)) + "</w:tr>")
        xml = (f'<w:tbl {W}><w:tblPr><w:tblStyle w:val="Tablaconcuadrcula"/><w:tblW w:w="{total}" w:type="dxa"/><w:jc w:val="center"/>'
               f'<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="70" w:type="dxa"/><w:right w:w="70" w:type="dxa"/></w:tblCellMar>'
               f'<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr>'
               f'<w:tblGrid>{grid}</w:tblGrid>{"".join(trs)}</w:tbl>')
        self._ins(xml)
        if caption:
            self.caption(caption)

    def image(self, path, width_cm=16.0, caption=None):
        from docx.shared import Cm
        # se crea en un párrafo temporal al final y se mueve
        par = self.doc.add_paragraph()
        par.alignment = 1
        par.add_run().add_picture(path, width=Cm(width_cm))
        self.anchor.addprevious(par._p)
        if caption:
            self.caption(caption, "Figura")


def new_num(doc, abstract_id=10):
    num = doc.part.numbering_part.element
    ids = [int(n.get(qn("w:numId"))) for n in num.findall(qn("w:num"))]
    nid = max(ids) + 1
    xml = (f'<w:num {W} w:numId="{nid}"><w:abstractNumId w:val="{abstract_id}"/>' +
           "".join(f'<w:lvlOverride w:ilvl="{i}"><w:startOverride w:val="1"/></w:lvlOverride>' for i in range(4)) + "</w:num>")
    num.append(parse_xml(xml))
    return nid
