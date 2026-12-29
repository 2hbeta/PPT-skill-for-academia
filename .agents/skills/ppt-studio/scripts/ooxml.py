"""Selected workbench functions from powerpoint.py for this offline skill."""
import io, re, zipfile
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
import typefaces


P = "http://schemas.openxmlformats.org/presentationml/2006/main"

A = "http://schemas.openxmlformats.org/drawingml/2006/main"

R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

PKG = "http://schemas.openxmlformats.org/package/2006"

CT = "application/vnd.openxmlformats-officedocument.presentationml."

NS = f'xmlns:p="{P}" xmlns:a="{A}" xmlns:r="{R}"'

GROUP = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'

MAP = '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'

OVERRIDE = '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'

def relationships(*items):
    body = "".join(f'<Relationship Id="rId{i}" Type="{R}/{kind}" Target="{path}"/>'
                   for i, (kind, path) in enumerate(items, 1))
    return f'<Relationships xmlns="{PKG}/relationships">{body}</Relationships>'

def set_arrow_bullet(paragraph, *, enabled=True, indent=285750):
    """Use an editable arrow or explicitly disable the master slide's list style."""
    props = paragraph.find(f"{{{A}}}pPr")
    if props is None:
        props = ET.Element(f"{{{A}}}pPr")
        paragraph.insert(0, props)
    for child in list(props):
        if child.tag.rsplit("}", 1)[-1].startswith("bu"):
            props.remove(child)
    faces = typefaces.current()
    # Leave a gap after a full-width Unicode arrow even on machines using CJK fallback.
    if enabled and indent is not None and not faces.bullet_font:
        props_run = paragraph.find(f"{{{A}}}r/{{{A}}}rPr")
        size = props_run.get('sz', '1800') if props_run is not None else '1800'
        if size.isdigit():
            indent = max(indent, round(min(int(size), 7200) * 127 * 1.32))
    if indent is None:
        props.attrib.pop("marL", None)
        props.attrib.pop("indent", None)
    else:
        props.attrib.update(marL=str(indent), indent=str(-indent))
    position = next((i for i, child in enumerate(props)
                     if child.tag.rsplit("}", 1)[-1] in {"tabLst", "defRPr", "extLst"}), len(props))
    if not enabled:
        props.attrib.update(marL="0", indent="0")
        props.insert(position, ET.Element(f"{{{A}}}buNone"))
        return
    font = (ET.Element(f"{{{A}}}buFont", typeface=faces.bullet_font, charset="2")
            if faces.bullet_font else ET.Element(f"{{{A}}}buFontTx"))
    props.insert(position, font)
    props.insert(position + 1, ET.Element(f"{{{A}}}buChar", char=faces.bullet))

def box(index, text, x, y, w, h, size, color, bold=False, align=None, *, arrow=False):
    faces = typefaces.current()
    text = escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text))
    paragraph = '<a:pPr algn="' + {"left": "l", "center": "ctr", "right": "r"}.get(align, "l") + '"/>' if align else ""
    shape = (f'<p:sp><p:nvSpPr><p:cNvPr id="{index}" name="Text {index}"/>'
            '<p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>'
            f'<a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
            '<p:txBody><a:bodyPr lIns="0" rIns="0" tIns="0" bIns="0"><a:normAutofit/></a:bodyPr><a:lstStyle/>'
            f'<a:p>{paragraph}<a:r><a:rPr lang="zh-CN" sz="{size}" b="{int(bold)}">'
            f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            f'<a:latin typeface="{faces.latin}"/><a:ea typeface="{faces.east_asian}"/>'
            f'</a:rPr><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>')
    if not arrow:
        return shape
    node = ET.fromstring(f'<p:spTree {NS}>{shape}</p:spTree>')[0]
    set_arrow_bullet(node.find(f"{{{P}}}txBody/{{{A}}}p"))
    return ET.tostring(node, encoding="unicode")

def academic_thanks():
    """Editable heading shared by the author-talk and combined classroom closing pages."""
    return box(77, '谢谢', 0, 617220, 12192000, 760000, 3200, 'FFFFFF', True, 'center')

def _academic_shapes(style):
    if not style:
        return ''
    shapes=''
    if style['line'] or style['cover']:
        x,y,w,h,color=(0,0,12192000,2110000,'142C4A') if style['cover'] else (609600,932688,10972800,22225,'B3D6F1')
        fill=f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
        if style.get('gradient') and not style['cover']:
            y,h=921576,44450
            fill=('<a:gradFill rotWithShape="1"><a:gsLst>'
                  '<a:gs pos="0"><a:srgbClr val="86BDEA"/></a:gs>'
                  '<a:gs pos="100000"><a:srgbClr val="E3F1FC"/></a:gs>'
                  '</a:gsLst><a:lin ang="0" scaled="0"/></a:gradFill>')
        shapes=(f'<p:sp><p:nvSpPr><p:cNvPr id="71" name="Academic header"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
                f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'
                f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>{fill}'
                '<a:ln><a:noFill/></a:ln></p:spPr></p:sp>')
    if style.get('frame')=='closing':
        shapes+=academic_thanks()
    return shapes


def theme_xml(theme):
    colors = {"dk1": theme["ink"], "lt1": theme["background"], "dk2": "25304B", "lt2": "EDF1FA",
              "accent1": theme["accent"], "accent2": "13795B", "accent3": "AB5928", "accent4": "8061AA",
              "accent5": "3A83AB", "accent6": "BC4C66", "hlink": "254DB1", "folHlink": "754691"}
    palette = "".join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k, v in colors.items())
    faces = typefaces.current()
    fonts = "".join(f'<a:{kind}Font><a:latin typeface="{faces.latin}"/><a:ea typeface="{faces.east_asian}"/>'
                    f'<a:cs typeface="{faces.latin}"/></a:{kind}Font>' for kind in ("major", "minor"))
    fill = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    lines = "".join(f'<a:ln w="{width}">{fill}</a:ln>' for width in (9525, 25400, 38100))
    effects = '<a:effectStyle><a:effectLst/></a:effectStyle>' * 3
    return (f'<a:theme xmlns:a="{A}" name="Slide Atelier"><a:themeElements><a:clrScheme name="Atelier">{palette}</a:clrScheme>'
            f'<a:fontScheme name="Atelier">{fonts}</a:fontScheme><a:fmtScheme name="Atelier">'
            f'<a:fillStyleLst>{fill*3}</a:fillStyleLst><a:lnStyleLst>{lines}</a:lnStyleLst>'
            f'<a:effectStyleLst>{effects}</a:effectStyleLst><a:bgFillStyleLst>{fill*3}</a:bgFillStyleLst>'
            '</a:fmtScheme></a:themeElements></a:theme>')

def export(slides):
    parts = {}
    types = {}

    def part(path, kind, body):
        parts[path] = body
        types[path] = CT + kind + "+xml"

    slide_links = []
    for i, slide in enumerate(slides, 1):
        part(f"ppt/slides/slide{i}.xml", "slide", slide["xml"])
        parts[f"ppt/slides/_rels/slide{i}.xml.rels"] = relationships(("slideLayout", "../slideLayouts/slideLayout1.xml"))
        slide_links.append(("slide", f"slides/slide{i}.xml"))
    ids = "".join(f'<p:sldId id="{255+i}" r:id="rId{i+1}"/>' for i in range(1, len(slides)+1))
    part("ppt/presentation.xml", "presentation.main",
         f'<p:presentation {NS}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/>'
         f'</p:sldMasterIdLst><p:sldIdLst>{ids}</p:sldIdLst><p:sldSz cx="12192000" cy="6858000" type="screen16x9"/>'
         '<p:notesSz cx="6858000" cy="9144000"/></p:presentation>')
    part("ppt/slideMasters/slideMaster1.xml", "slideMaster",
         f'<p:sldMaster {NS}><p:cSld><p:spTree>{GROUP}</p:spTree></p:cSld>{MAP}'
         '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>')
    part("ppt/slideLayouts/slideLayout1.xml", "slideLayout",
         f'<p:sldLayout {NS} type="blank" preserve="1"><p:cSld name="Blank"><p:spTree>{GROUP}</p:spTree>'
         f'</p:cSld>{OVERRIDE}</p:sldLayout>')
    parts["ppt/theme/theme1.xml"] = theme_xml(slides[0]["theme"])
    types["ppt/theme/theme1.xml"] = "application/vnd.openxmlformats-officedocument.theme+xml"
    parts["_rels/.rels"] = relationships(("officeDocument", "ppt/presentation.xml"))
    parts["ppt/_rels/presentation.xml.rels"] = relationships(("slideMaster", "slideMasters/slideMaster1.xml"), *slide_links)
    parts["ppt/slideMasters/_rels/slideMaster1.xml.rels"] = relationships(
        ("slideLayout", "../slideLayouts/slideLayout1.xml"), ("theme", "../theme/theme1.xml"))
    parts["ppt/slideLayouts/_rels/slideLayout1.xml.rels"] = relationships(("slideMaster", "../slideMasters/slideMaster1.xml"))
    overrides = "".join(f'<Override PartName="/{path}" ContentType="{kind}"/>' for path, kind in types.items())
    parts["[Content_Types].xml"] = (f'<Types xmlns="{PKG}/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        f'<Default Extension="xml" ContentType="application/xml"/>{overrides}</Types>')
    result = io.BytesIO()
    with zipfile.ZipFile(result, "w", zipfile.ZIP_DEFLATED) as package:
        for path, body in parts.items():
            package.writestr(path, '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + body)
    return result.getvalue()
