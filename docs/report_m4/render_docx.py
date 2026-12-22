#!/usr/bin/env python3
"""DOCX renderer invoked by docs/report_m4/build.ts.

Reads the compiled TypeScript JSON bundle from stdin and injects all sections
directly into the official Milestone 4 Final Report Template (template.docx),
preserving official styles, table borders, landscape diagram pages, and
Section 6.4 verbatim.
"""

import json
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

NAVY = RGBColor(0x0F, 0x29, 0x42)
SLATE = RGBColor(0x33, 0x41, 0x55)
BODY = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x47, 0x55, 0x69)
TODO_COLOR = RGBColor(0x9A, 0x34, 0x12)

BODY_FONT = "Arial"
CODE_FONT = "Courier New"
PROPRIETARY_SANS_FONTS = ("Aptos", "Calibri Light", "Calibri", "Cambria")
PROPRIETARY_MONO_FONTS = ("Consolas",)


def clear_paragraph(p):
    p.text = ""
    for r in list(p.runs):
        p._p.remove(r._r)


def remove_element(el):
    parent = el.getparent()
    if parent is not None:
        parent.remove(el)


def add_run_xml(p_el, text, bold=False, italic=False, size=10, color=BODY, font_name=BODY_FONT):
    r = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), font_name)
    rFonts.set(qn("w:hAnsi"), font_name)
    rFonts.set(qn("w:cs"), font_name)
    rPr.append(rFonts)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(size * 2)))
    szCs = OxmlElement("w:szCs")
    szCs.set(qn("w:val"), str(int(size * 2)))
    rPr.append(sz)
    rPr.append(szCs)
    if bold:
        rPr.append(OxmlElement("w:b"))
    if italic:
        rPr.append(OxmlElement("w:i"))
    if color is not None:
        c = OxmlElement("w:color")
        c.set(qn("w:val"), str(color))
        rPr.append(c)
    r.append(rPr)
    lines = text.split("\n")
    for idx, line in enumerate(lines):
        if idx > 0:
            r.append(OxmlElement("w:br"))
        t = OxmlElement("w:t")
        t.set(qn("xml:space"), "preserve")
        t.text = line
        r.append(t)
    p_el.append(r)
    return r


def insert_p_before(ref_el, text="", bold=False, italic=False, size=9.5, color=BODY,
                    space_before=3, space_after=4, align=None, font_name=BODY_FONT):
    new_p = OxmlElement("w:p")
    ref_el.addprevious(new_p)
    pPr = OxmlElement("w:pPr")
    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), str(int(space_before * 20)))
    sp.set(qn("w:after"), str(int(space_after * 20)))
    pPr.append(sp)
    if align == "center":
        jc = OxmlElement("w:jc")
        jc.set(qn("w:val"), "center")
        pPr.append(jc)
    new_p.append(pPr)
    if text:
        add_run_xml(new_p, text, bold=bold, italic=italic, size=size, color=color, font_name=font_name)
    return new_p


def insert_code_before(ref_el, code_text, font_size=7.4):
    new_p = OxmlElement("w:p")
    ref_el.addprevious(new_p)
    pPr = OxmlElement("w:pPr")
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F1F5F9"/>')
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="4" w:space="4" w:color="CBD5E1"/>'
        '<w:left w:val="single" w:sz="12" w:space="6" w:color="1E3A8A"/>'
        '<w:bottom w:val="single" w:sz="4" w:space="4" w:color="CBD5E1"/>'
        '<w:right w:val="single" w:sz="4" w:space="4" w:color="CBD5E1"/>'
        "</w:pBdr>"
    )
    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), "80")
    sp.set(qn("w:after"), "120")
    sp.set(qn("w:line"), "210")
    sp.set(qn("w:lineRule"), "auto")
    pPr.append(shd)
    pPr.append(pBdr)
    pPr.append(sp)
    new_p.append(pPr)
    # Courier New is ~10-12% wider per character than Consolas; scale slightly
    # so SQL / MySQL output lines do not wrap awkwardly across code blocks.
    mono_size = max(5.8, round(font_size * 0.88, 2))
    add_run_xml(new_p, code_text.rstrip("\n"), size=mono_size, color=BODY, font_name=CODE_FONT)
    return new_p


def insert_todo_before(ref_el, owner, issue, text):
    new_p = OxmlElement("w:p")
    ref_el.addprevious(new_p)
    pPr = OxmlElement("w:pPr")
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="FFF7ED"/>')
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="4" w:space="4" w:color="FDBA74"/>'
        '<w:left w:val="single" w:sz="16" w:space="8" w:color="EA580C"/>'
        '<w:bottom w:val="single" w:sz="4" w:space="4" w:color="FDBA74"/>'
        '<w:right w:val="single" w:sz="4" w:space="4" w:color="FDBA74"/>'
        "</w:pBdr>"
    )
    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), "80")
    sp.set(qn("w:after"), "120")
    pPr.append(shd)
    pPr.append(pBdr)
    pPr.append(sp)
    new_p.append(pPr)
    add_run_xml(new_p, f"[TODO — {owner} (#{issue})]: ", bold=True, size=9.5, color=TODO_COLOR)
    add_run_xml(new_p, text, size=9.5, color=SLATE)
    return new_p


def insert_image_before(doc, ref_el, img_path, width_inches, caption):
    tmp_p = doc.add_paragraph()
    tmp_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tmp_p.paragraph_format.space_before = Pt(4)
    tmp_p.paragraph_format.space_after = Pt(2)
    tmp_p.add_run().add_picture(str(img_path), width=Inches(width_inches))
    ref_el.addprevious(tmp_p._p)
    insert_p_before(
        ref_el, caption, italic=True, size=8.5, color=MUTED,
        space_before=2, space_after=8, align="center"
    )


def render_blocks_before(doc, ref_el, blocks):
    for b in blocks:
        kind = b["kind"]
        if kind == "subheading":
            insert_p_before(ref_el, b["text"], bold=True, size=10.0, color=NAVY, space_before=6, space_after=3)
        elif kind == "paragraph":
            insert_p_before(ref_el, b["text"], bold=bool(b.get("bold", False)), size=9.2)
        elif kind == "code":
            insert_code_before(ref_el, b["text"], font_size=float(b.get("fontSize", 7.4)))
        elif kind == "image":
            insert_image_before(doc, ref_el, b["path"], float(b.get("widthInches", 6.1)), b["caption"])
        elif kind == "todo":
            insert_todo_before(ref_el, b["owner"], b["issue"], b["text"])


def insert_page_break_before(ref_el):
    pb = OxmlElement("w:p")
    r = OxmlElement("w:r")
    br = OxmlElement("w:br")
    br.set(qn("w:type"), "page")
    r.append(br)
    pb.append(r)
    ref_el.addprevious(pb)


def insert_section_break_before(ref_el, orient="portrait", page_w=8.5, page_h=11.0,
                                margin_lr=0.75, margin_tb=0.75):
    p = OxmlElement("w:p")
    pPr = OxmlElement("w:pPr")
    sectPr = OxmlElement("w:sectPr")
    pgSz = OxmlElement("w:pgSz")
    pgSz.set(qn("w:w"), str(int(page_w * 1440)))
    pgSz.set(qn("w:h"), str(int(page_h * 1440)))
    if orient == "landscape":
        pgSz.set(qn("w:orient"), "landscape")
    sectPr.append(pgSz)
    pgMar = OxmlElement("w:pgMar")
    pgMar.set(qn("w:top"), str(int(margin_tb * 1440)))
    pgMar.set(qn("w:bottom"), str(int(margin_tb * 1440)))
    pgMar.set(qn("w:left"), str(int(margin_lr * 1440)))
    pgMar.set(qn("w:right"), str(int(margin_lr * 1440)))
    pgMar.set(qn("w:header"), "450")
    pgMar.set(qn("w:footer"), "450")
    sectPr.append(pgMar)
    pPr.append(sectPr)
    p.append(pPr)
    ref_el.addprevious(p)


def set_cell_text(cell, text, bold=False, size=8.5, color=BODY, font_name=BODY_FONT, cell_pad=2):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(cell_pad)
    p.paragraph_format.space_after = Pt(cell_pad)
    run = p.add_run(text)
    run.bold = bold
    run.font.name = font_name
    run.font.size = Pt(size)
    run.font.color.rgb = color


def populate_table(table, rows_data, font_size=8.3, col_widths=None, cell_pad=2):
    while len(table.rows) > 1:
        table._tbl.remove(table.rows[-1]._tr)
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    for r_idx, row_vals in enumerate(rows_data):
        row = table.add_row()
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        shade = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            tcPr = cell._tc.get_or_add_tcPr()
            for old_shd in tcPr.findall(qn("w:shd")):
                tcPr.remove(old_shd)
            tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{shade}"/>'))
            set_cell_text(
                cell,
                str(val),
                bold=(c_idx == 0 and len(row_vals) <= 4),
                size=font_size,
                cell_pad=cell_pad,
            )
    if col_widths:
        for row in table.rows:
            for idx, w in enumerate(col_widths):
                row.cells[idx].width = Inches(w)


def normalize_docx_fonts(docx_path: Path):
    """Replace proprietary Microsoft fonts in the packaged DOCX XML with Arial / Courier New."""
    tmp_path = docx_path.with_suffix(".tmp.docx")
    w_ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

    def remap_font_attrs(xml_text: str) -> str:
        for src in PROPRIETARY_SANS_FONTS:
            xml_text = re.sub(rf'(="){re.escape(src)}(")', rf'\1{BODY_FONT}\2', xml_text)
        for src in PROPRIETARY_MONO_FONTS:
            xml_text = re.sub(rf'(="){re.escape(src)}(")', rf'\1{CODE_FONT}\2', xml_text)
        return xml_text

    def normalize_font_table(xml_bytes: bytes) -> bytes:
        ET.register_namespace("w", w_ns)
        ET.register_namespace("r", "http://schemas.openxmlformats.org/officeDocument/2006/relationships")
        ET.register_namespace("w14", "http://schemas.microsoft.com/office/word/2010/wordml")
        ET.register_namespace("mc", "http://schemas.openxmlformats.org/markup-compatibility/2006")
        root = ET.fromstring(remap_font_attrs(xml_bytes.decode("utf-8")))
        seen = set()
        for font_el in list(root.findall(f"{{{w_ns}}}font")):
            name = font_el.attrib.get(f"{{{w_ns}}}name", "")
            if name in seen:
                root.remove(font_el)
            else:
                seen.add(name)
        for needed in (BODY_FONT, CODE_FONT):
            if needed not in seen:
                el = ET.SubElement(root, f"{{{w_ns}}}font", {f"{{{w_ns}}}name": needed})
                ET.SubElement(
                    el,
                    f"{{{w_ns}}}family",
                    {f"{{{w_ns}}}val": "swiss" if needed == BODY_FONT else "modern"},
                )
        return ET.tostring(root, encoding="utf-8", xml_declaration=True)

    with zipfile.ZipFile(docx_path, "r") as zin, zipfile.ZipFile(
        tmp_path, "w", compression=zipfile.ZIP_DEFLATED
    ) as zout:
        for item in zin.infolist():
            raw = zin.read(item.filename)
            if item.filename == "word/fontTable.xml":
                raw = normalize_font_table(raw)
            elif item.filename.startswith("word/") and item.filename.endswith(".xml"):
                raw = remap_font_attrs(raw.decode("utf-8")).encode("utf-8")
            zout.writestr(item, raw)

    tmp_path.replace(docx_path)


def main():
    data = json.loads(sys.stdin.read())
    doc = Document(data["templatePath"])

    for sec in doc.sections:
        for p in sec.header.paragraphs:
            if "Team:" in p.text:
                p.text = f"BBF 302E · Milestone 4 · Team: {data['headerTeamName']}"
                for r in p.runs:
                    r.font.name = BODY_FONT
                    r.font.size = Pt(8.5)
                    r.font.color.rgb = MUTED

    P = {i: p._p for i, p in enumerate(doc.paragraphs)}
    T = list(doc.tables)

    # Title page cleanups (tightened vertical spacing so Section 1 + 2.1 fit cleanly on Page 1
    # without spilling 4 trailing lines onto a nearly blank page before the Landscape ER diagram)
    p00 = doc.paragraphs[0]
    p00.paragraph_format.space_before = Pt(0)
    p00.paragraph_format.space_after = Pt(6)
    for r in p00.runs:
        r.font.name = BODY_FONT
        r.font.size = Pt(22)

    p01 = doc.paragraphs[1]
    clear_paragraph(p01)
    p01.paragraph_format.space_before = Pt(3)
    p01.paragraph_format.space_after = Pt(2)
    r = p01.add_run(data["subtitle"])
    r.bold = True
    r.font.name = BODY_FONT
    r.font.size = Pt(11.0)
    r.font.color.rgb = NAVY

    p02 = doc.paragraphs[2]
    clear_paragraph(p02)
    p02.paragraph_format.space_before = Pt(0)
    p02.paragraph_format.space_after = Pt(5)
    r = p02.add_run(data["submissionLine"])
    r.font.name = BODY_FONT
    r.font.size = Pt(9.0)
    r.font.color.rgb = SLATE

    remove_element(P[3])  # Remove template instructions line

    # Section 1
    doc.paragraphs[4].paragraph_format.space_before = Pt(6)
    doc.paragraphs[4].paragraph_format.space_after = Pt(3)
    populate_table(T[0], data["teamInfoRows"], font_size=8.5, col_widths=[2.2, 4.9], cell_pad=1.5)

    # Section 2.1
    doc.paragraphs[5].paragraph_format.space_before = Pt(8)
    doc.paragraphs[5].paragraph_format.space_after = Pt(2)
    doc.paragraphs[6].paragraph_format.space_before = Pt(3)
    doc.paragraphs[6].paragraph_format.space_after = Pt(2)
    for b in data["projectOverview"]:
        if b["kind"] == "paragraph":
            insert_p_before(P[7], b["text"], bold=bool(b.get("bold", False)), size=8.8, space_before=2, space_after=3)
        else:
            render_blocks_before(doc, P[7], [b])
    for idx in (7, 8, 9):
        remove_element(P[idx])

    # Section 2.2 (Landscape) — Section 0 (Page 1) uses slightly tighter top/bottom margins
    # so Title + Section 1 + Section 2.1 fit cleanly on Page 1 with zero spillover.
    insert_section_break_before(P[10], orient="portrait", page_w=8.5, page_h=11.0, margin_lr=0.70, margin_tb=0.52)
    chen = data["chenDiagram"]
    insert_p_before(P[11], chen["intro"], size=9.0, space_after=4)
    insert_image_before(doc, P[11], chen["imagePath"], float(chen["widthInches"]), chen["caption"])
    remove_element(P[11])
    remove_element(P[12])

    # Section 2.3 (Landscape)
    insert_page_break_before(P[13])
    cf = data["crowsFootDiagram"]
    insert_p_before(P[14], cf["intro"], size=9.0, space_after=4)
    insert_image_before(doc, P[14], cf["imagePath"], float(cf["widthInches"]), cf["caption"])
    for idx in (14, 15, 16, 17):
        remove_element(P[idx])

    # End landscape -> portrait before Section 2.4
    insert_section_break_before(P[18], orient="landscape", page_w=11.0, page_h=8.5, margin_lr=0.55, margin_tb=0.50)

    # Section 2.4
    insert_p_before(P[19], data["erMappingIntro"], size=9.5)
    remove_element(P[19])
    populate_table(T[1], data["erMappingRows"], font_size=8.2, col_widths=[2.1, 1.5, 3.4])
    render_blocks_before(doc, P[20], data["schemaEvidenceBlocks"])
    remove_element(P[20])

    # Section 2.5
    insert_p_before(P[22], data["changesIntro"], size=9.5)
    remove_element(P[22])
    populate_table(T[2], data["changesRows"], font_size=8.2, col_widths=[1.45, 1.6, 2.25, 1.7])
    remove_element(P[23])

    # Section 3.1–3.3
    insert_p_before(P[26], data["normalizationFdIntro"], size=9.5)
    remove_element(P[26])
    populate_table(T[3], data["normalizationFdRows"], font_size=8.2, col_widths=[1.45, 1.85, 3.7])

    insert_p_before(P[28], data["normalFormIntro"], size=9.5)
    remove_element(P[28])
    populate_table(T[4], data["normalFormRows"], font_size=8.1, col_widths=[1.45, 1.05, 4.5])

    render_blocks_before(doc, P[30], data["normalizationProcessBlocks"])
    for idx in (30, 31, 32):
        remove_element(P[idx])

    # Section 4.1–4.4
    insert_p_before(P[35], data["crudTableIntro"], size=9.5)
    remove_element(P[35])
    populate_table(T[5], data["crudTableRows"], font_size=7.9, col_widths=[1.7, 0.55, 2.05, 1.5, 1.2])

    insert_p_before(P[37], data["crudEvidenceIntro"], size=9.5)
    render_blocks_before(doc, P[37], data["crudEvidenceBlocks"])
    remove_element(P[37])
    remove_element(P[38])

    insert_p_before(P[40], data["complexQueriesIntro"], size=9.5)
    remove_element(P[40])
    populate_table(T[6], data["complexQueriesRows"], font_size=8.1, col_widths=[1.95, 0.9, 2.85, 1.3])

    render_blocks_before(doc, P[42], data["complexQueryEvidenceBlocks"])
    for idx in (42, 43, 44):
        remove_element(P[idx])

    # Section 5.1–5.5
    render_blocks_before(doc, P[47], data["stackAndStructureBlocks"])
    remove_element(P[47])
    remove_element(P[48])

    render_blocks_before(doc, P[50], data["dbConnectivityBlocks"])
    remove_element(P[50])
    remove_element(P[51])

    insert_p_before(P[53], data["routesIntro"], size=9.5)
    remove_element(P[53])
    populate_table(T[7], data["routesRows"], font_size=7.6, col_widths=[1.85, 1.85, 1.15, 2.15])

    render_blocks_before(doc, P[55], data["webUiFlowBlocks"])
    remove_element(P[55])
    remove_element(P[56])

    render_blocks_before(doc, P[58], data["authAndRbacBlocks"])
    for idx in (58, 59, 60):
        remove_element(P[idx])

    # Section 6.1–6.4
    render_blocks_before(doc, P[63], data["setupBlocks"])
    remove_element(P[63])
    remove_element(P[64])

    render_blocks_before(doc, P[66], data["dataPopulationIntroBlocks"])
    remove_element(P[66])
    populate_table(T[8], data["dataPopulationRows"], font_size=8.0, col_widths=[1.45, 1.95, 0.75, 2.85])

    insert_p_before(P[68], data["challengesIntro"], size=9.5)
    remove_element(P[68])
    populate_table(T[9], data["challengesRows"], font_size=8.2, col_widths=[1.85, 2.75, 2.4])

    # Section 6.4 retained verbatim without modification!
    assert "No additional content is required here." in "".join(P[70].itertext())

    # Section 7
    insert_p_before(P[73], data["contributionsIntro"], size=9.5)
    remove_element(P[73])
    populate_table(T[10], data["contributionsRows"], font_size=8.0, col_widths=[1.35, 1.05, 1.5, 3.1])

    # Section 8: clean page break + optional tick when final
    insert_page_break_before(P[74])
    if data.get("checklistTicked"):
        for idx in range(75, 87):
            for t in P[idx].iter(qn("w:t")):
                if t.text and "☐" in t.text:
                    t.text = t.text.replace("☐", "☑")

    out_path = Path(data["outputPath"])
    doc.save(str(out_path))
    normalize_docx_fonts(out_path)
    print(f"BUILT DOCX: {out_path} ({out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
