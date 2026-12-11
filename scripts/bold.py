"""Build static SemiBold and Bold outlines from the Regular fonts."""
from pathlib import Path

import pathops
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1] / "fonts"


def embolden(glyph, strength, offset):
    path = pathops.Path()
    glyph.draw(path.getPen())
    if not path.points:
        return path
    # Stretch vertically before stroking to retain Rosart's stroke contrast.
    stretched = path.transform(1, 0, 0, 2, 0, 0)
    stroke = pathops.Path(stretched)
    stroke.stroke(strength, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 2)
    result = pathops.op(stretched, stroke, pathops.PathOp.UNION)
    return result.transform(1, 0, 0, .5, offset if glyph.width else 0, 0)


def set_style(font, style, weight, offset):
    names = font["name"]
    for record in list(names.names):
        if record.nameID == 1 and weight == 600:
            # Legacy four-style families need a separate family for SemiBold.
            platform = record.platformID, record.platEncID, record.langID
            names.setName("Rosart", 16, *platform)
            names.setName(style, 17, *platform)
            record.string = f"Rosart {style}"
        if record.nameID == 2 and weight == 600:
            continue
        if record.nameID in (2, 3, 4, 6):
            record.string = record.toUnicode().replace("Regular", style)
    os2 = font["OS/2"]
    os2.usWeightClass = weight
    if weight == 700:
        os2.fsSelection = (os2.fsSelection & ~64) | 32
        font["head"].macStyle |= 1
    os2.recalcAvgCharWidth(font)
    for lookup in font["GPOS"].table.LookupList.Lookup:
        if lookup.LookupType == 4:
            for sub in lookup.SubTable:
                for base in sub.BaseArray.BaseRecord:
                    for anchor in base.BaseAnchor:
                        if anchor:
                            anchor.XCoordinate += offset


def build(style, weight, strength, offset):
    otf, ttf = [TTFont(ROOT / ext / f"Rosart-Regular.{ext}", recalcTimestamp=False)
                for ext in ("otf", "ttf")]
    assert otf.getGlyphOrder() == ttf.getGlyphOrder()
    glyphs = otf.getGlyphSet()
    cff = otf["CFF "].cff
    top = cff.topDictIndex[0]
    cff.fontNames = [f"Rosart-{style}"]
    top.FullName = f"Rosart {style}"
    top.Weight = style
    for name in otf.getGlyphOrder():
        glyph = glyphs[name]
        # The small R inside the registered sign needs a lighter stroke.
        path = embolden(glyph, strength / 2 if name == "registered" else strength, offset)
        width = glyph.width + (2 * offset if glyph.width and path.points else 0)
        for font in (otf, ttf):
            font["hmtx"][name] = width, round(path.bounds[0]) if path.points else 0
        pen = T2CharStringPen(width - top.Private.nominalWidthX, None)
        path.draw(pen)
        top.CharStrings[name] = pen.getCharString(top.Private, cff.GlobalSubrs)
        quad = TTGlyphPen(None)
        path.draw(Cu2QuPen(quad, 0.6, reverse_direction=True))
        ttf["glyf"][name] = quad.glyph()
    cff.remove_unused_subroutines()
    for font, ext in ((otf, "otf"), (ttf, "ttf")):
        set_style(font, style, weight, offset)
        font.save(ROOT / ext / f"Rosart-{style}.{ext}")
    ttf.flavor = "woff2"
    ttf.save(ROOT / f"webfonts/Rosart-{style}.woff2")


if __name__ == "__main__":
    build("SemiBold", 600, 28, 11)
    build("Bold", 700, 44, 17)
