import copy
import statistics
import sys
import unicodedata as ud
from pathlib import Path

import glyphsLib
import glyphsLib.glyphdata as gd
from fontTools.pens.boundsPen import BoundsPen
from glyphsLib.types import Point
from glyphsLib.classes import (
    GSAnchor,
    GSClass,
    GSComponent,
    GSFeature,
    GSGlyph,
    GSLayer,
)

SOURCE = Path(__file__).resolve().parent.parent / "sources" / "Rosart.glyphs"

FAMILY = "Rosart"
COPYRIGHT = (
    "Copyright 2018 The Jacques Francois Project Authors "
    "(https://github.com/cyrealtype/Jacques-Francois), "
    "Copyright 2026 The Rosart Project Authors"
)
VERSION = (2, 0)

ASCENDER_ANCHOR_DROP = 35
GRAVE_TOP_X = 300

TOP_MARKS = {
    0x0300: "gravecomb",
    0x0301: "acutecomb",
    0x0302: "circumflexcomb",
    0x0303: "tildecomb",
    0x0304: "macroncomb",
    0x0307: "dotaccentcomb",
    0x0308: "dieresiscomb",
    0x030A: "ringcomb",
    0x030B: "hungarumlautcomb",
    0x030C: "caroncomb",
    0x0312: "commaturnedabovecomb",
}
BOTTOM_MARKS = {
    0x0323: "dotbelowcomb",
    0x0326: "commaaccentcomb",
    0x0327: "cedillacomb",
    0x0331: "macronbelowcomb",
}
MARKS = {**TOP_MARKS, **BOTTOM_MARKS}

COMMA_FOR_CEDILLA = {0x0122, 0x0136, 0x0137, 0x013B, 0x013C, 0x0145, 0x0146, 0x0156, 0x0157}
TURNED_COMMA = {0x0123}
APOSTROPHE_CARON = {0x010F: "d", 0x013D: "L", 0x013E: "l", 0x0165: "t"}
RANGES = [(0x00C0, 0x024F), (0x1E00, 0x1EFF)]


def nice_name(cp):
    gd.get_glyph("a")
    info = gd.GLYPHDATA.unicodes.get(f"{cp:04X}") or {}
    return info.get("name") or f"uni{cp:04X}"


class Extender:
    def __init__(self, font):
        self.font = font
        self.master = font.masters[0]
        self.mid = self.master.id
        self.xh = self.master.xHeight
        self.cap = self.master.capHeight
        self.glyphs = {g.name: g for g in font.glyphs}
        self.by_cp = {int(g.unicode, 16): g.name for g in font.glyphs if g.unicode}

    def layer(self, name):
        return self.glyphs[name].layers[self.mid]

    def bounds(self, name):
        glyphset = {n: self.layer(n) for n in self.glyphs}
        pen = BoundsPen(glyphset)
        self.layer(name).draw(pen)
        return pen.bounds

    def anchors(self, name):
        return {a.name: (a.position.x, a.position.y) for a in self.layer(name).anchors}

    def set_anchor(self, name, anchor, x, y):
        layer = self.layer(name)
        for a in layer.anchors:
            if a.name == anchor:
                a.position = Point(round(x), round(y))
                return
        layer.anchors.append(GSAnchor(anchor, Point(round(x), round(y))))

    def add(self, name, cp, components, width, anchors=()):
        if name in self.glyphs:
            return False
        glyph = GSGlyph(name)
        if cp is not None:
            glyph.unicode = f"{cp:04X}"
        layer = GSLayer()
        layer.layerId = self.mid
        layer.associatedMasterId = self.mid
        layer.width = round(width)
        for comp, x, y, sx, sy in components:
            c = GSComponent(comp, offset=Point(round(x), round(y)))
            if (sx, sy) != (1, 1):
                c.transform = (sx, 0, 0, sy, round(x), round(y))
            layer.components.append(c)
        for a, x, y in anchors:
            layer.anchors.append(GSAnchor(a, Point(round(x), round(y))))
        glyph.layers.append(layer)
        self.font.glyphs.append(glyph)
        self.glyphs[name] = glyph
        if cp is not None:
            self.by_cp[cp] = name
        return True

    def placed(self, src, scale, x_center, y_edge, edge):
        x0, y0, x1, y1 = self.bounds(src)
        xs = sorted((x0 * scale, x1 * scale))
        ys = sorted((y0 * scale, y1 * scale))
        dx = x_center - (xs[0] + xs[1]) / 2
        dy = y_edge - (ys[0] if edge == "bottom" else ys[1])
        return (src, dx, dy, scale, scale)

    def add_marks(self):
        self.set_anchor("gravecomb", "_top", GRAVE_TOP_X, self.xh)
        _, dy0, _, dy1 = self.bounds("dieresis")
        _, py0, _, py1 = self.bounds("period")
        acute = self.bounds("acute")
        acute_top_x = self.anchors("acutecomb")["_top"][0]
        acute_cx = (acute[0] + acute[2]) / 2
        cx = 270
        dot_cx = self.layer("period").width / 2
        dot_center = (dy0 + dy1) / 2
        dot = self.placed("period", 1, dot_cx, dot_center + (py1 - py0) / 2, "top")
        self.add("dotaccent", 0x02D9, [dot], self.layer("period").width)
        self.add(
            "dotaccentcomb", 0x0307, [("dotaccent", 0, 0, 1, 1)], self.layer("period").width,
            [("_top", dot_cx, self.xh), ("top", dot_cx, dot_center + (py1 - py0) / 2)],
        )
        small = 0.8
        half = (acute[2] - acute[0]) * small * 0.5
        left = self.placed("acute", small, acute_cx - half - 2, acute[1], "bottom")
        right = self.placed("acute", small, acute_cx + half + 2, acute[1], "bottom")
        self.add("hungarumlaut", 0x02DD, [left, right], self.layer("acute").width)
        self.add(
            "hungarumlautcomb", 0x030B, [("hungarumlaut", 0, 0, 1, 1)], self.layer("acute").width,
            [("_top", acute_top_x, self.xh), ("top", acute_top_x, acute[3])],
        )
        gap = self.bounds("acute")[1] - self.xh
        self.add(
            "commaturnedabovecomb", 0x0312,
            [self.placed("comma", -small, cx, self.xh + gap, "bottom")], 540,
            [("_top", cx, self.xh), ("top", cx, acute[3])],
        )
        below = -round(gap * 0.7)
        self.add(
            "dotbelowcomb", 0x0323, [self.placed("period", 1, cx, below, "top")], 540,
            [("_bottom", cx, 0), ("bottom", cx, below - (py1 - py0))],
        )
        self.add(
            "commaaccentcomb", 0x0326, [self.placed("comma", small, cx, below + 20, "top")],
            540, [("_bottom", cx, 0), ("bottom", cx, below - 200)],
        )
        _, my0, _, my1 = self.bounds("macron")
        self.add(
            "macronbelowcomb", 0x0331, [self.placed("macron", 1, cx, below, "top")], 540,
            [("_bottom", cx, 0), ("bottom", cx, below - (my1 - my0))],
        )
        self.add("caroncomb.alt", None, [("quoteright", 0, 0, 0.85, 0.85)],
                 self.layer("quoteright").width)

    def learn_top_x(self):
        mark_of = {
            "acute": "acutecomb", "grave": "gravecomb", "circumflex": "circumflexcomb",
            "tilde": "tildecomb", "dieresis": "dieresiscomb", "ring": "ringcomb",
            "macron": "macroncomb", "caron": "caroncomb",
        }
        est = {}
        for g in list(self.font.glyphs):
            comps = self.layer(g.name).components
            if len(comps) != 2:
                continue
            marks = [c for c in comps if c.name in mark_of]
            bases = [c for c in comps if c.name not in mark_of and c.name != "cedilla"]
            if marks and bases:
                m = marks[0]
                top = self.anchors(mark_of[m.name])["_top"][0]
                est.setdefault(bases[0].name, []).append(m.position.x + top)
        return {b: statistics.median(v) for b, v in est.items()}

    def is_upper(self, name):
        cp = next((c for c, n in self.by_cp.items() if n == name), None)
        return cp is not None and ud.category(chr(cp)) == "Lu"

    def add_base_anchors(self):
        learned = self.learn_top_x()
        letters = sorted(
            n for c, n in self.by_cp.items()
            if ud.category(chr(c)) in ("Lu", "Ll") and c < 0x0250
            and not self.layer(n).components
        )
        letters += [n for n in ("idotless", "jdotless") if n in self.glyphs]
        cedilla_x = self.anchors("cedillacomb")["_bottom"][0]
        for name in letters:
            x0, y0, x1, y1 = self.bounds(name)
            top_x = learned.get(name, (x0 + x1) / 2)
            if self.is_upper(name):
                top_y = self.cap
            elif y1 > self.xh + 50:
                top_y = y1 - ASCENDER_ANCHOR_DROP
            else:
                top_y = self.xh
            bottom_x = (x0 + x1) / 2
            for g in self.font.glyphs:
                comps = self.layer(g.name).components
                if len(comps) == 2 and comps[0].name == name and comps[1].name == "cedilla":
                    bottom_x = comps[1].position.x + cedilla_x
            if not any(a.name == "top" for a in self.layer(name).anchors):
                self.set_anchor(name, "top", top_x, top_y)
            if not any(a.name == "bottom" for a in self.layer(name).anchors):
                self.set_anchor(name, "bottom", bottom_x, 0 if y0 > -100 else y0)

    def add_dotless_j(self):
        if "jdotless" in self.glyphs:
            return
        j = self.layer("j")
        glyph = GSGlyph("jdotless")
        glyph.unicode = "0237"
        layer = GSLayer()
        layer.layerId = self.mid
        layer.associatedMasterId = self.mid
        layer.width = j.width
        lowest_top = min(max(n.position.y for n in p.nodes) for p in j.paths)
        for p in j.paths:
            if max(n.position.y for n in p.nodes) == lowest_top:
                layer.paths.append(copy.deepcopy(p))
        glyph.layers.append(layer)
        self.font.glyphs.append(glyph)
        self.glyphs["jdotless"] = glyph
        self.by_cp[0x0237] = "jdotless"

    def attach(self, base, marks):
        comps = [(base, 0, 0, 1, 1)]
        base_anchors = self.anchors(base)
        top = base_anchors.get("top")
        bottom = base_anchors.get("bottom")
        for m in marks:
            ma = self.anchors(m)
            if "_top" in ma:
                if top is None:
                    return None
                dx, dy = top[0] - ma["_top"][0], top[1] - ma["_top"][1]
                comps.append((m, dx, dy, 1, 1))
                nxt = ma.get("top", ma["_top"])
                top = (nxt[0] + dx, nxt[1] + dy)
            else:
                if bottom is None or bottom[1] < -100:
                    return None
                dx, dy = bottom[0] - ma["_bottom"][0], bottom[1] - ma["_bottom"][1]
                comps.append((m, dx, dy, 1, 1))
                nxt = ma.get("bottom", ma["_bottom"])
                bottom = (nxt[0] + dx, nxt[1] + dy)
        return comps

    def add_precomposed(self):
        skipped = []
        for lo, hi in RANGES:
            for cp in range(lo, hi + 1):
                ch = chr(cp)
                if cp in self.by_cp or ud.category(ch) not in ("Lu", "Ll"):
                    continue
                if cp in APOSTROPHE_CARON:
                    self.apostrophe_caron(cp, APOSTROPHE_CARON[cp])
                    continue
                nfd = ud.normalize("NFD", ch)
                if len(nfd) < 2 or ord(nfd[0]) not in self.by_cp:
                    continue
                mark_cps = [ord(c) for c in nfd[1:]]
                if not all(m in MARKS for m in mark_cps):
                    skipped.append(ch)
                    continue
                marks = [MARKS[m] for m in mark_cps]
                if cp in COMMA_FOR_CEDILLA:
                    marks = ["commaaccentcomb" if m == "cedillacomb" else m for m in marks]
                if cp in TURNED_COMMA:
                    marks = ["commaturnedabovecomb"]
                tops = [m for m in marks if m in TOP_MARKS.values()]
                if len(tops) > 1 and tops[0] == "circumflexcomb":
                    skipped.append(ch)
                    continue
                base = self.by_cp[ord(nfd[0])]
                if tops and nfd[0] == "i":
                    base = "idotless"
                if tops and nfd[0] == "j":
                    base = "jdotless"
                comps = self.attach(base, marks)
                if comps is None:
                    skipped.append(ch)
                    continue
                self.add(nice_name(cp), cp, comps, self.layer(base).width)
        return skipped

    def apostrophe_caron(self, cp, base_ch):
        base = self.by_cp[ord(base_ch)]
        bx0, _, bx1, by1 = self.bounds(base)
        qx0, qy0, qx1, qy1 = self.bounds("caroncomb.alt")
        adv = self.layer(base).width
        if base_ch == "t":
            dx = bx1 - 112 - qx0
            dy = by1 - 49 - qy0
        else:
            dx = bx1 + 10 - qx0
            dy = by1 - qy1
        width = max(adv, dx + qx1 + (adv - bx1))
        self.add(nice_name(cp), cp, [(base, 0, 0, 1, 1), ("caroncomb.alt", dx, dy, 1, 1)], width)

    def add_extras(self):
        for cp, base_ch in ((0x013F, "L"), (0x0140, "l")):
            base = self.by_cp[ord(base_ch)]
            bx0, _, bx1, _ = self.bounds(base)
            px0, _, px1, _ = self.bounds("periodcentered")
            adv = self.layer(base).width
            dx = bx1 + 20 - px0 if base_ch == "l" else bx0 + (bx1 - bx0) * 0.55 - px0
            self.add(nice_name(cp), cp, [(base, 0, 0, 1, 1), ("periodcentered", dx, 0, 1, 1)],
                     max(adv, dx + px1 + 30))
        for cp, (a, b) in ((0x0132, ("I", "J")), (0x0133, ("i", "j"))):
            ga, gb = self.by_cp[ord(a)], self.by_cp[ord(b)]
            wa = self.layer(ga).width
            self.add(nice_name(cp), cp, [(ga, 0, 0, 1, 1), (gb, wa, 0, 1, 1)],
                     wa + self.layer(gb).width)
        self.add(nice_name(0x0110), 0x0110, [("Eth", 0, 0, 1, 1)], self.layer("Eth").width)
        w = self.layer("period").width
        step = round(w * 0.73)
        self.add("ellipsis", 0x2026, [("period", i * step, 0, 1, 1) for i in range(3)],
                 2 * step + w)

    def add_features(self):
        tops = [n for n in TOP_MARKS.values() if n in self.glyphs]
        code = " ".join(tops)
        existing = {c.name: c for c in self.font.classes}
        if "CombiningTopAccents" in existing:
            existing["CombiningTopAccents"].code = code
        else:
            cls = GSClass("CombiningTopAccents", code)
            cls.automatic = False
            self.font.classes.append(cls)
        ccmp = "sub [i j]' @CombiningTopAccents by [idotless jdotless];"
        for feat in self.font.features:
            if feat.name == "ccmp":
                feat.code = ccmp
                return
        feat = GSFeature("ccmp", ccmp)
        feat.automatic = False
        self.font.features.append(feat)

    def set_info(self):
        f = self.font
        f.familyName = FAMILY
        f.copyright = COPYRIGHT
        f.versionMajor, f.versionMinor = VERSION
        f.manufacturer = None
        f.manufacturerURL = None
        if "foundryicon" in self.glyphs:
            self.glyphs["foundryicon"].export = False


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else SOURCE
    font = glyphsLib.GSFont(str(path))
    ext = Extender(font)
    ext.set_info()
    ext.add_marks()
    ext.add_dotless_j()
    ext.add_base_anchors()
    skipped = ext.add_precomposed()
    ext.add_extras()
    ext.add_features()
    font.save(str(path))
    added = sorted(c for c, n in ext.by_cp.items() if c > 0xFF)
    print(len(font.glyphs), "glyphs")
    print("".join(chr(c) for c in added if ud.category(chr(c))[0] != "M"))
    print("skipped:", "".join(sorted(set(skipped))))


if __name__ == "__main__":
    main()
