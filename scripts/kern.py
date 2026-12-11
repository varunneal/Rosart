import math
import sys
import unicodedata as ud
from pathlib import Path

import glyphsLib
from fontTools.pens.basePen import BasePen

SOURCE = Path(__file__).resolve().parent.parent / "sources" / "Rosart.glyphs"

STRENGTH = 45
PUNCT_STRENGTH = 40
DEPTH = 120
THRESHOLD = 15
MAX_KERN = 90
MIN_GAP = 35
PAD = 120
Y0, Y1, STEP = -300, 800, 10

CHARS = (
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    ".,:;!?'\"‘’“”()[]-–—/&*«»‹›…ß"
)
LEFT_ONLY = {"dcaron", "lcaron", "Lcaron", "tcaron", "Ldot", "ldot"}


# Shared by all weights. Leave room for the expanded f terminal in Bold.
# Values are absolute kerning in 1000 UPM. Accents need glyph exceptions
# so a wide mark does not force extra space before the whole base class.
F_CLASSES = {
    "i": 20, "j": 30, "hkl": 105, "b": 135, "y": 25,
    "BDEFHIKLNR": 95, "J": 60, "M": 80, "PT": 85,
    "S": 30, "UX": 110, "VWY": 130, "Z": 30,
}
F_EXCEPTIONS = {
    "î": 60, "ï": 130, "ì": 155, "ĩ": 115, "īĵǐ": 145, "ḯ": 135, "ǰ": 220,
    "àȳ": 45, "äǟ": 30, "āǎ": 40, "č": 40, "èěēḕḗ": 25, "ë": 30,
    "òōṑṓǒ": 20, "öȫūǔṻ": 10, "üǖǘǚǜ": 0, "řšṝṧ": 70, "ẗ": 80, "ù": 25, "ṽ": 30, "ẍÿ": 35,
    "ỳ": 50, "ž": 60, "þ": 130, "ÐĐÞ": 90,
    "!": 25, "?": 100, "’”": 45, "‘“": 35, "\"'": 65, "*": 75,
    ")": 25, "]": 55, "[>": 20, "$": 65, "%°¹˙": 55, "8¼½": 50,
    "¾¶": 70, "²": 90, "³": 80, "ª": 85, "º": 95, "|¦": 60,
    "¥": 160, "⁄": 115, "¡£¯ˇ": 25, "¤": 45, "€": 30,
}


class Flat(BasePen):
    def __init__(self, glyphset):
        super().__init__(glyphset)
        self.polys = []

    def _moveTo(self, p):
        self.polys.append([p])

    def _lineTo(self, p):
        self.polys[-1].append(p)

    def _curveToOne(self, a, b, c):
        p0 = self.polys[-1][-1]
        for i in range(1, 13):
            t = i / 12
            u = 1 - t
            self.polys[-1].append((
                u**3 * p0[0] + 3 * u * u * t * a[0] + 3 * u * t * t * b[0] + t**3 * c[0],
                u**3 * p0[1] + 3 * u * u * t * a[1] + 3 * u * t * t * b[1] + t**3 * c[1],
            ))

    def _qCurveToOne(self, a, b):
        p0 = self.polys[-1][-1]
        for i in range(1, 9):
            t = i / 8
            u = 1 - t
            self.polys[-1].append((
                u * u * p0[0] + 2 * u * t * a[0] + t * t * b[0],
                u * u * p0[1] + 2 * u * t * a[1] + t * t * b[1],
            ))

    def _closePath(self):
        pass

    _endPath = _closePath


def cat(c):
    if c.islower() or c.isdigit() or c == "ß":
        return "l"
    if c.isupper():
        return "u"
    return "p"


class Kerner:
    def __init__(self, font):
        self.font = font
        self.mid = font.masters[0].id
        self.layers = {g.name: g.layers[self.mid] for g in font.glyphs}
        self.by_char = {chr(int(g.unicode, 16)): g.name for g in font.glyphs if g.unicode}
        self.prof = {c: self.profile(self.by_char[c]) for c in CHARS if c in self.by_char}

    def profile(self, name):
        pen = Flat(self.layers)
        self.layers[name].draw(pen)
        adv = self.layers[name].width
        left, right, lo_y, hi_y = [], [], None, None
        for band in range(Y0, Y1, STEP):
            lo = hi = None
            for sub in (0.5, 3.5, 6.5, 9.5):
                y = band + sub * STEP / 10
                xs = []
                for poly in pen.polys:
                    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
                        if (y1 <= y < y2) or (y2 <= y < y1):
                            xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
                if xs:
                    lo = min(xs) if lo is None else min(lo, min(xs))
                    hi = max(xs) if hi is None else max(hi, max(xs))
            left.append(None if lo is None else math.floor(lo + 0.5))
            right.append(None if hi is None else math.floor(adv - hi + 0.5))
            if lo is not None:
                lo_y = band if lo_y is None else lo_y
                hi_y = band + STEP
        return {"l": left, "r": right, "b": lo_y, "t": hi_y}

    def gap(self, a, b, lim, zone=None):
        A, B = self.prof[a], self.prof[b]
        lo, hi = max(A["b"], B["b"]), min(A["t"], B["t"])
        if zone:
            lo = max(zone[0], min(A["b"], B["b"]))
            hi = min(zone[1], max(A["t"], B["t"]))
        if hi - lo < 40:
            return None
        total, n, min_raw = 0, 0, float("inf")
        for i, (r, l) in enumerate(zip(A["r"], B["l"])):
            y = Y0 + i * STEP
            if r is not None and l is not None:
                min_raw = min(min_raw, r + l)
            if y < lo or y >= hi or (r is None and l is None):
                continue
            total += lim if (r is None or l is None) else min(r + l, lim)
            n += 1
        return (total / n, min_raw) if n else None

    def prepare(self):
        self.cap = self.gap("n", "n", 1e9)[0] + DEPTH
        g = lambda a, b: (self.gap(a, b, self.cap) or (0,))[0]
        self.proxy_r, self.proxy_l = {}, {}
        for c in self.prof:
            k = cat(c)
            if k == "p":
                continue
            st, rd = ("H", "O") if k == "u" else ("n", "o")
            self.proxy_r[c] = st if abs(g(c, st) - g(st, st)) <= abs(g(c, st) - g(rd, st)) else rd
            self.proxy_l[c] = st if abs(g(st, c) - g(st, st)) <= abs(g(st, c) - g(st, rd)) else rd

    def kern(self, a, b):
        ca, cb = cat(a), cat(b)
        if ca == "p" and cb == "p":
            return 0
        if ca == "p" or cb == "p":
            p = self.prof[a if ca == "p" else b]
            zone = (p["b"] - PAD, p["t"] + PAD)
            straight = "H" if (cb if ca == "p" else ca) == "u" else "l"
            g = self.gap(a, b, self.cap, zone)
            r = self.gap(a, straight, self.cap, zone) if ca == "p" else self.gap(straight, b, self.cap, zone)
            target, strength = (r[0] if r else None), PUNCT_STRENGTH
        else:
            if a.isdigit() and b.isdigit():
                return 0
            g = self.gap(a, b, self.cap)
            t = self.gap(self.proxy_r[a], self.proxy_l[b], self.cap)
            target, strength = (t[0] if t else None), STRENGTH
        if not g or target is None:
            return 0
        k = strength / 100 * (target - g[0])
        k = max(-MAX_KERN, min(MAX_KERN, k))
        if k < 0:
            k = max(k, min(0, MIN_GAP - g[1]))
        k = math.floor(k / 5 + 0.5) * 5
        return 0 if abs(k) < THRESHOLD else k

    def base_letter(self, name):
        layer = self.layers[name]
        if layer.paths or not layer.components:
            return name
        for comp in layer.components:
            target = {"idotless": "i", "jdotless": "j"}.get(comp.name, comp.name)
            g = self.font.glyphs[target]
            if g.unicode and ud.category(chr(int(g.unicode, 16))).startswith("L"):
                return self.base_letter(target)
        return name

    def assign_groups(self):
        letters = {self.by_char[c] for c in self.prof if c.isalpha()}
        for g in self.font.glyphs:
            base = self.base_letter(g.name)
            if g.name in ("ij", "IJ"):
                g.leftKerningGroup, g.rightKerningGroup = ("i", "j") if g.name == "ij" else ("I", "J")
            elif base in letters and g.export:
                g.leftKerningGroup = base
                g.rightKerningGroup = None if g.name in LEFT_ONLY else base
        return letters

    def build(self):
        self.prepare()
        letters = self.assign_groups()
        key_l = lambda c: "@MMK_L_" + self.by_char[c] if self.by_char[c] in letters else self.by_char[c]
        key_r = lambda c: "@MMK_R_" + self.by_char[c] if self.by_char[c] in letters else self.by_char[c]
        table = {}
        for a in self.prof:
            for b in self.prof:
                k = self.kern(a, b)
                if k:
                    table.setdefault(key_l(a), {})[key_r(b)] = k
        f_pairs = table.setdefault(key_l("f"), {})
        for chars, value in F_CLASSES.items():
            for char in chars:
                f_pairs[key_r(char)] = value
        for chars, value in F_EXCEPTIONS.items():
            for char in chars:
                f_pairs[self.by_char[char]] = value
        self.font.kerning = {self.mid: table}
        return sum(len(v) for v in table.values())


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else SOURCE
    font = glyphsLib.GSFont(str(path))
    n = Kerner(font).build()
    font.save(str(path))
    print(n, "pairs")


if __name__ == "__main__":
    main()
