"""Сборка PowerPoint из кадров и сценария средствами стандартной библиотеки."""

import posixpath
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape, quoteattr
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
STILLS = ROOT / ".build" / "stills"
OUTPUT = ROOT / "presentation.pptx"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE = "http://schemas.openxmlformats.org/package/2006"
REL = PACKAGE + "/relationships"
CT = PACKAGE + "/content-types"
NAMESPACES = f'xmlns:p="{P}" xmlns:a="{A}" xmlns:r="{R}"'
XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
WIDTH, HEIGHT = 12_192_000, 6_858_000
GROUP = '''<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>
<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'''
COLOR_MAP = '''<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1"
accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6"
hlink="hlink" folHlink="folHlink"/>'''
MASTER_COLORS = '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'


def read_script():
    script = (ROOT / "script.md").read_text(encoding="utf-8-sig")
    sections = re.split(r"(?m)^## (\d{2})\. ([^\n]+)\n", script)[1:]
    scenes = []
    for i in range(0, len(sections), 3):
        number, title, narration = sections[i:i + 3]
        if int(number) != len(scenes) + 1:
            raise ValueError(f"Нарушен порядок сцен в сценарии, номер {number}")
        paragraphs = [" ".join(block.split()) for block in re.split(r"\n\s*\n", narration.strip())]
        if not title.strip() or not all(paragraphs):
            raise ValueError(f"Пропущен заголовок или текст сцены {number}")
        scenes.append((title.strip(), paragraphs))
    if len(scenes) != 15:
        raise ValueError(f"В сценарии должно быть 15 сцен, найдено {len(scenes)}")
    return scenes


def transform(x, y, width, height):
    return f'<a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{width}" cy="{height}"/></a:xfrm>'


def paragraph(text, size):
    return (f'<a:p><a:r><a:rPr lang="ru-RU" sz="{size}"/><a:t>{escape(text)}</a:t></a:r>'
            f'<a:endParaRPr lang="ru-RU" sz="{size}"/></a:p>')


def placeholder(shape_id, name, kind, index, position="", paragraphs=None, hidden=False, size=1_200):
    hidden_attr = ' hidden="1"' if hidden else ""
    lines = "" if paragraphs is None else (
        '<p:txBody><a:bodyPr/><a:lstStyle/>'
        + "".join(paragraph(line, size) for line in paragraphs)
        + '</p:txBody>'
    )
    return f'''<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name={quoteattr(name)}{hidden_attr}/>
<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="{kind}" idx="{index}"/>
</p:nvPr></p:nvSpPr><p:spPr>{position}</p:spPr>{lines}</p:sp>'''


def canvas(name, shapes=""):
    return f'<p:cSld name={quoteattr(name)}><p:spTree>{GROUP}{shapes}</p:spTree></p:cSld>'


def relationships(*entries):
    items = []
    for relationship_id, kind, target in entries:
        uri = kind if ":" in kind else f"{R}/{kind}"
        items.append(f'<Relationship Id="{relationship_id}" Type="{uri}" Target={quoteattr(target)}/>')
    return f'<Relationships xmlns="{REL}">{"".join(items)}</Relationships>'


def content_types(count):
    overrides = {
        "/docProps/core.xml": "application/vnd.openxmlformats-package.core-properties+xml",
        "/ppt/presentation.xml": "presentation.main",
        "/ppt/slideMasters/slideMaster1.xml": "slideMaster",
        "/ppt/slideLayouts/slideLayout1.xml": "slideLayout",
        "/ppt/notesMasters/notesMaster1.xml": "notesMaster",
        "/ppt/theme/theme1.xml": "application/vnd.openxmlformats-officedocument.theme+xml",
    }
    for number in range(1, count + 1):
        overrides[f"/ppt/slides/slide{number}.xml"] = "slide"
        overrides[f"/ppt/notesSlides/notesSlide{number}.xml"] = "notesSlide"
    parts = []
    for path, kind in overrides.items():
        if not kind.startswith("application/"):
            kind = f"application/vnd.openxmlformats-officedocument.presentationml.{kind}+xml"
        parts.append(f'<Override PartName="{path}" ContentType="{kind}"/>')
    return f'''<Types xmlns="{CT}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/><Default Extension="jpg" ContentType="image/jpeg"/>
{"".join(parts)}</Types>'''


def theme():
    colors = {
        "dk1": "0B1725", "lt1": "F2F7FC", "dk2": "1C3047", "lt2": "E2EBF4",
        "accent1": "54C7FF", "accent2": "41D6A0", "accent3": "FFA857", "accent4": "93A8C2",
        "accent5": "8C9CFF", "accent6": "58C4BC", "hlink": "167CB5", "folHlink": "7653AC",
    }
    scheme = "".join(f'<a:{name}><a:srgbClr val="{color}"/></a:{name}>' for name, color in colors.items())
    fonts = '<a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/>'
    fill = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    lines = "".join(f'<a:ln w="{width}">{fill}<a:prstDash val="solid"/></a:ln>' for width in (6_350, 12_700, 19_050))
    effects = '<a:effectStyle><a:effectLst/></a:effectStyle>' * 3
    return f'''<a:theme xmlns:a="{A}" name="Максимальный поток"><a:themeElements>
<a:clrScheme name="Сеть">{scheme}</a:clrScheme><a:fontScheme name="Segoe UI">
<a:majorFont>{fonts}</a:majorFont><a:minorFont>{fonts}</a:minorFont></a:fontScheme>
<a:fmtScheme name="Стандартный"><a:fillStyleLst>{fill * 3}</a:fillStyleLst><a:lnStyleLst>{lines}</a:lnStyleLst>
<a:effectStyleLst>{effects}</a:effectStyleLst><a:bgFillStyleLst>{fill * 3}</a:bgFillStyleLst></a:fmtScheme>
</a:themeElements></a:theme>'''


def note_shapes(paragraphs):
    return (placeholder(2, "Эскиз слайда", "sldImg", 2, transform(685_800, 914_400, 5_486_400, 3_086_100))
            + placeholder(3, "Заметки докладчика", "body", 1, transform(685_800, 4_343_400, 5_486_400, 3_850_000), paragraphs))


def write_deck(output, scenes):
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as deck:
        def part(path, body):
            deck.writestr(path, XML + "\n" + body)

        part("[Content_Types].xml", content_types(len(scenes)))
        part("_rels/.rels", relationships(
            ("rId1", "officeDocument", "ppt/presentation.xml"),
            ("rId2", PACKAGE + "/metadata/core-properties", "docProps/core.xml"),
        ))
        part("docProps/core.xml", f'''<cp:coreProperties xmlns:cp="{PACKAGE}/metadata/core-properties"
xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Максимальный поток в сети</dc:title>
<dc:subject>Алгоритм Эдмондса — Карпа</dc:subject><dc:creator>Пшеницын Владислав Андреевич</dc:creator>
<dc:language>ru-RU</dc:language></cp:coreProperties>''')

        slide_ids = "".join(f'<p:sldId id="{255 + i}" r:id="rId{i + 2}"/>' for i in range(1, len(scenes) + 1))
        part("ppt/presentation.xml", f'''<p:presentation {NAMESPACES}>
<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>
<p:notesMasterIdLst><p:notesMasterId r:id="rId2"/></p:notesMasterIdLst><p:sldIdLst>{slide_ids}</p:sldIdLst>
<p:sldSz cx="{WIDTH}" cy="{HEIGHT}" type="screen16x9"/><p:notesSz cx="6858000" cy="9144000"/>
</p:presentation>''')
        part("ppt/_rels/presentation.xml.rels", relationships(
            ("rId1", "slideMaster", "slideMasters/slideMaster1.xml"),
            ("rId2", "notesMaster", "notesMasters/notesMaster1.xml"),
            *((f"rId{i + 2}", "slide", f"slides/slide{i}.xml") for i in range(1, len(scenes) + 1)),
        ))
        part("ppt/slideMasters/slideMaster1.xml", f'''<p:sldMaster {NAMESPACES}>{canvas("Сеть")}{COLOR_MAP}
<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>
<p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles></p:sldMaster>''')
        part("ppt/slideMasters/_rels/slideMaster1.xml.rels", relationships(
            ("rId1", "slideLayout", "../slideLayouts/slideLayout1.xml"), ("rId2", "theme", "../theme/theme1.xml"),
        ))
        part("ppt/theme/theme1.xml", theme())
        title_position = transform(635_000, 825_500, 10_922_000, 700_000)
        layout_title = placeholder(2, "Заголовок", "title", 0, title_position, [""])
        part("ppt/slideLayouts/slideLayout1.xml", f'''<p:sldLayout {NAMESPACES} type="titleOnly" preserve="1">
{canvas("Заголовок", layout_title)}{MASTER_COLORS}</p:sldLayout>''')
        part("ppt/slideLayouts/_rels/slideLayout1.xml.rels", relationships(("rId1", "slideMaster", "../slideMasters/slideMaster1.xml")))
        part("ppt/notesMasters/notesMaster1.xml", f'''<p:notesMaster {NAMESPACES}>
{canvas("Заметки", note_shapes([""]))}{COLOR_MAP}<p:notesStyle/></p:notesMaster>''')
        part("ppt/notesMasters/_rels/notesMaster1.xml.rels", relationships(("rId1", "theme", "../theme/theme1.xml")))

        for i, (title, narration) in enumerate(scenes, 1):
            image = f"{i:02d}.jpg"
            deck.write(STILLS / image, f"ppt/media/{image}", compress_type=ZIP_STORED)
            image_title = "Максимальный поток в сети" if i == 1 else title
            picture = f'''<p:pic><p:nvPicPr><p:cNvPr id="2" name={quoteattr(image_title)} descr={quoteattr(image_title)}/>
<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>
<p:blipFill><a:blip r:embed="rId2"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>
<p:spPr>{transform(0, 0, WIDTH, HEIGHT)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'''
            slide_title = placeholder(3, "Заголовок слайда", "title", 0, title_position, [image_title], hidden=True, size=2_400)
            slide_canvas = canvas(f"{i:02d}. {title}", picture + slide_title)
            part(f"ppt/slides/slide{i}.xml", f'<p:sld {NAMESPACES}>{slide_canvas}{MASTER_COLORS}</p:sld>')
            part(f"ppt/slides/_rels/slide{i}.xml.rels", relationships(
                ("rId1", "slideLayout", "../slideLayouts/slideLayout1.xml"), ("rId2", "image", f"../media/{image}"),
                ("rId3", "notesSlide", f"../notesSlides/notesSlide{i}.xml"),
            ))
            notes = canvas(title, note_shapes(narration))
            part(f"ppt/notesSlides/notesSlide{i}.xml", f'<p:notes {NAMESPACES}>{notes}{MASTER_COLORS}</p:notes>')
            part(f"ppt/notesSlides/_rels/notesSlide{i}.xml.rels", relationships(
                ("rId1", "notesMaster", "../notesMasters/notesMaster1.xml"), ("rId2", "slide", f"../slides/slide{i}.xml"),
            ))


def verify(output, scenes):
    with ZipFile(output) as deck:
        if deck.testzip() is not None or len(deck.namelist()) != len(set(deck.namelist())):
            raise ValueError("Повреждён архив или найдены дубли путей")
        paths = set(deck.namelist())
        xml = {name: ET.fromstring(deck.read(name)) for name in paths if name.endswith((".rels", ".xml"))}
        for name, data in xml.items():
            if not name.endswith(".rels"):
                continue
            base = posixpath.dirname(posixpath.dirname(name))
            for relation in data:
                target = posixpath.normpath(posixpath.join(base, relation.attrib["Target"]))
                if target not in paths:
                    raise ValueError(f"Нарушена связь {name} → {target}")
        slide_ids = xml["ppt/presentation.xml"].findall(f"{{{P}}}sldIdLst/{{{P}}}sldId")
        if len(slide_ids) != len(scenes):
            raise ValueError("Количество слайдов не совпадает со сценарием")
        for number, (title, narration) in enumerate(scenes, 1):
            note = xml[f"ppt/notesSlides/notesSlide{number}.xml"]
            spoken = [element.text for element in note.iter(f"{{{A}}}t")]
            if spoken != narration:
                raise ValueError(f"Заметки на слайде «{title}» не совпадают со сценарием")


def main():
    scenes = read_script()
    staging = OUTPUT.with_suffix(".tmp")
    try:
        write_deck(staging, scenes)
        verify(staging, scenes)
        staging.replace(OUTPUT)
    finally:
        staging.unlink(missing_ok=True)
    print(f"Собран PowerPoint: {len(scenes)} слайдов с заметками докладчика.")


if __name__ == "__main__":
    main()
