#!/usr/bin/env python3
"""Lager de stiliserte modelltegningene. Egne former, tegnet etter å ha sett på kildene. Ingen logoer."""
import re, sys
from pathlib import Path
UT = Path(next((a for a in sys.argv[1:] if not a.startswith("--")), Path(__file__).resolve().parent.parent / "data/tegninger")); BG = "#e2eef8"
TYD = "--uten-overdrivelse" not in sys.argv      # brukeren valgte overdrevne kjennetegn 2026-12-28; valget gir formene fra før
ST, SM, SL = "#aab1af", "#646b6a", "#d3d8d6"      # stål, mørkt stål, lyst stål
SVART = dict(k="#1f2223", l="#4e5557", d="#0e1011", t="#e3c274", b="#1b1d1e", s="")
GRONN = dict(k="#4d7a62", l="#7ba38c", d="#36594a", t="#f2f6ef", b="#41695a", s="")
GRAA = dict(k="#8b9396", l="#a9b0b2", d="#666e71", t="#1c2224", b="#7d8588", s="")
NOYT = dict(k="#8fb4d3", l="#b9d3e8", d="#6991b5", t="#17324a", b="#7ba3c6", s="")   # farge ikke dokumentert
HVIT = dict(k="#f7f6f1", l="#ffffff", d="#cfd3d2", t="#26323a", b="#3a4246", s="#8797a3")
def f(x): return ("%.1f" % x).rstrip("0").rstrip(".")
class T:
    def __init__(s, farge): s.o, s.c = [], farge; s.R(60, 40, 520, 330, BG, 16)
    def R(s, x, y, w, h, c, r=0, kant=""): s.o.append(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}"' + (f' rx="{f(r)}"' if r else "") + f' fill="{c}"' + (f' stroke="{kant}" stroke-width="2.5"' if kant else "") + "/>")
    def C(s, x, y, r, c, kant="", b=2.5): s.o.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{c}"' + (f' stroke="{kant}" stroke-width="{f(b)}"' if kant else "") + "/>")
    def E(s, x, y, rx, ry, c, kant="", b=2.5): s.o.append(f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(rx)}" ry="{f(ry)}" fill="{c}"' + (f' stroke="{kant}" stroke-width="{f(b)}"' if kant else "") + "/>")
    def P(s, d, c, kant=""): s.o.append(f'<path d="{d}" fill="{c}"' + (f' stroke="{kant}" stroke-width="2.5" stroke-linejoin="round"' if kant else "") + "/>")
    def L(s, d, c, b=4): s.o.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{f(b)}" stroke-linecap="round" stroke-linejoin="round"/>')
    def navn(s, x, y, tekst, plass, maks=44, farge=""):
        st = min(maks, plass / (0.6 * len(tekst)))
        s.o.append(f'<text x="{f(x)}" y="{f(y + st * .36)}" text-anchor="middle" font-family="system-ui,-apple-system,\'Segoe UI\',Roboto,Arial,sans-serif" font-weight="700" font-size="{f(st)}" fill="{farge or s.c["t"]}">{tekst}</text>')
    # --- deler ---
    def naal(s, x, y, yb):
        if TYD: y += min(9, max(0, (yb - y) - 26))
        s.R(x - 5, y, 10, (yb - y) * .45, ST, 2); s.R(x - 1.5, y + (yb - y) * .4, 3, (yb - y) * .6 - 2, SM)
        s.R(x + 8, y, 5, (yb - y) - 14, ST); s.P(f"M{f(x)} {f(yb-14)}H{f(x+24)}V{f(yb-7)}H{f(x-8)}Z", SM)
    def eiker(s, x, y, r, c="#1b1d1e", n=9, fl=.42):
        import math
        if TYD: r = min(r * 1.2, 100); x = min(x + 4, 572 - r * fl); y = max(y, 50 + r)
        s.E(x, y, r * fl, r, "none", c, 9)
        s.E(x, y, r * fl - 4, r - 4, "none", ST, 2)
        for i in range(n):
            a = 2 * math.pi * i / n; s.L(f"M{f(x)} {f(y)}L{f(x + math.cos(a)*(r*fl-3))} {f(y + math.sin(a)*(r-3))}", c, 4)
        s.E(x, y, 7, 13, ST)
    def hjul(s, x, y, h, c, b=22, kant=""):
        if TYD: h *= 1.3; b *= 1.35; y = max(y, 46 + h / 2)
        s.R(x - 14, y - 12, 18, 24, SM); s.R(x, y - h/2, b, h, c, b * .42, kant); s.R(x + b - 7, y - h*.4, 7, h*.8, SL, 3.5, kant and "#9aa7b0")
    def skive(s, x, y, r, ytre=SL, indre="#f0ebdc", spak=None, spakf="#f0ebdc"):
        if TYD: r *= 1.28; spak = spak and (spak[0] * 1.2, spak[1] * 1.2)
        s.C(x, y, r, ytre)
        if spak: s.L(f"M{f(x)} {f(y)}L{f(x+spak[0])} {f(y+spak[1])}", spakf, r * .42)
        s.C(x, y, r * .64, indre)
    def spenning(s, x, y, r=15):
        if TYD: r *= 1.35
        s.C(x, y, r, SL); s.C(x, y, r * .7, ST); s.C(x, y, r * .36, SM)
    def spiss(s, x, y, h=26): s.R(x - 2, y - h, 4, h, SM)
    def snelle(s, x, y): s.R(x - 2, y - 42, 4, 10, SM); s.R(x - 15, y - 34, 30, 32, "#f1eee2", 2); s.R(x - 18, y - 36, 36, 5, "#b98b52", 2); s.R(x - 18, y - 5, 36, 5, "#b98b52", 2)
    def plate(s, x0, x1, y, h=20, gull="", kant=""):
        s.R(x0, y, x1 - x0, h, s.c["b"], 6, kant); s.R(x0 + 4, y, x1 - x0 - 8, 4.5, s.c["l"], 2)
        if gull: s.R(x0 + 12, y + h - 7, x1 - x0 - 24, 2.5, gull)
        s.P(f"M{f(x0+6)} {f(y-4)}H{f(x0+112)}V{f(y)}H{f(x0)}Z", SL)
    # --- kropper ---
    def klassisk(s, hx, hw, top, sag, x0, x1, bunn, ot, hb, skulder=0, ut=10):
        """Støpt arm med smal midje: hode til venstre, søyle x0-x1 til høyre."""
        if TYD: hx -= 10; hw += 12; sag += 13; ut += 14; hb += 6; top -= 4; x1 += 2
        c, r = s.c, hx + hw
        ytre = f"M{f(hx)} {f(top)}H{f(r)}C{f(r+16)} {f(top+4)} {f(r+18)} {f(top+sag)} {f(r+52)} {f(top+sag)}C{f(r+110)} {f(top+sag)} {f(x0-20)} {f(top+skulder)} {f(x1-46)} {f(top+skulder)}Q{f(x1)} {f(top+skulder)} {f(x1)} {f(top+skulder+50)}L{f(x1+ut)} {f(bunn)}"
        s.P(ytre + f"H{f(x0-ut)}C{f(x0-2)} {f(bunn-30)} {f(x0)} {f(ot+60)} {f(x0-4)} {f(ot+34)}Q{f(x0-10)} {f(ot)} {f(x0-46)} {f(ot)}H{f(r+48)}C{f(r+24)} {f(ot)} {f(r+16)} {f(hb-26)} {f(r-4)} {f(hb)}H{f(hx)}Z", c["k"], c["s"])
        s.L(f"M{f(r+52)} {f(top+sag+6)}C{f(r+110)} {f(top+sag+6)} {f(x0-20)} {f(top+skulder+6)} {f(x1-46)} {f(top+skulder+6)}Q{f(x1-7)} {f(top+skulder+6)} {f(x1-6)} {f(top+skulder+48)}", c["l"], 7)
        s.L(f"M{f(r+50)} {f(ot-3)}H{f(x0-46)}Q{f(x0-8)} {f(ot-2)} {f(x0-1)} {f(ot+34)}", c["d"], 6)
        s.R(x0 - ut - 6, bunn - 6, x1 - x0 + 2 * ut + 12, 7, c["l"], 3)
        s.R(hx - 8, top + 4, 16, hb - top - 10, SL, 4)                     # frontplate
        s.R(hx + 14, top - 16, 11, 18, ST, 3); s.R(hx + 11, top - 20, 17, 8, SM, 3)
    def kasse(s, x0, x1, top, hw, hb, sx, ot, bunn, r=26, skraa=8, topp="", toph=26, rund=22):
        """Glatt kasseformet kropp. sx = der søylen begynner."""
        if TYD: x0 -= 10; hw += 14; hb += 9; r = r * 1.35 if r >= 24 else r * .55; skraa *= 1.5; toph *= 1.3; rund = rund * 1.2 if rund > 25 else rund * .6
        c = s.c; h = x0 + hw
        d = f"M{f(x0)} {f(top+r)}Q{f(x0)} {f(top)} {f(x0+r)} {f(top)}H{f(x1-r)}Q{f(x1)} {f(top)} {f(x1)} {f(top+r)}V{f(bunn)}H{f(sx)}V{f(ot+rund)}Q{f(sx)} {f(ot)} {f(sx-rund)} {f(ot)}H{f(h+30)}Q{f(h+14)} {f(ot)} {f(h+6)} {f(ot+14)}L{f(h-12)} {f(hb-8)}Q{f(h-17)} {f(hb)} {f(h-27)} {f(hb)}H{f(x0+skraa+12)}Q{f(x0+skraa)} {f(hb)} {f(x0+skraa-1)} {f(hb-12)}Z"
        s.P(d, c["k"], c["s"])
        s.P(f"M{f(x0+1)} {f(top+toph)}V{f(top+r)}Q{f(x0+1)} {f(top+1)} {f(x0+r)} {f(top+1)}H{f(x1-r)}Q{f(x1-1)} {f(top+1)} {f(x1-1)} {f(top+r)}V{f(top+toph)}Z", topp or c["l"])
        s.L(f"M{f(h+32)} {f(ot-3)}H{f(sx-rund)}Q{f(sx+3)} {f(ot-3)} {f(sx+3)} {f(ot+rund)}V{f(bunn-4)}", c["d"], 6)
    def friarm(s, x0, x1, y, h, bx0, bx1, by, bh, base="", nese=16, kant=None):
        c = s.c; k = c["s"] if kant is None else kant
        s.R(bx0, by, bx1 - bx0, bh, base or c["b"], 8, k); s.R(bx0 + 6, by + 1, bx1 - bx0 - 12, 4, c["l"] if not base else "#ffffff", 2) if not base else None
        s.P(f"M{f(x0)} {f(y)}H{f(x1)}V{f(y+h)}H{f(x0+nese+8)}Q{f(x0+6)} {f(y+h)} {f(x0+3)} {f(y+h-16)}Z", c["k"], k)
        s.P(f"M{f(x0+4)} {f(y+h-12)}H{f(x1)}V{f(y+h-1)}H{f(x0+nese+8)}Q{f(x0+8)} {f(y+h-1)} {f(x0+4)} {f(y+h-12)}Z", c["d"])
        s.P(f"M{f(x0+2)} {f(y-4)}H{f(x0+86)}V{f(y)}H{f(x0-2)}Z", SL)
    def zoom(s, cx, cy, rad, k):
        """Forstørrer alt som ligger helt innenfor en sirkel, uten navnet på armen."""
        def tall(e): return {a: float(b) for a, b in re.findall(r' (x|y|cx|cy|r|rx|ry|width|height)="([-\d.]+)"', e)}
        for i, e in enumerate(s.o):
            if i == 0 or e.startswith("<text"): continue
            if e.startswith("<path"):
                d = re.search(r' d="([^"]+)"', e).group(1); ut, pkt, X, Y = [], [], 0, 0
                for b, t in re.findall(r"([MLHVQCZ])([^MLHVQCZ]*)", d):
                    n = [float(q) for q in re.findall(r"-?[\d.]+", t)]
                    if b == "H": n = [v for q in n for v in (q, Y)]; b = "L"
                    elif b == "V": n = [v for q in n for v in (X, q)]; b = "L"
                    if n: X, Y = n[-2], n[-1]
                    pkt += zip(n[::2], n[1::2]); ut.append((b, n))
                if any((x - cx) ** 2 + (y - cy) ** 2 > rad ** 2 for x, y in pkt): continue
                ny = "".join(b + " ".join(f((cx if j % 2 == 0 else cy) + (v - (cx if j % 2 == 0 else cy)) * k) for j, v in enumerate(n)) for b, n in ut)
                e = e.replace(d, ny)
            else:
                a = tall(e)
                if "cx" in a: x, y, w, h = a["cx"], a["cy"], a.get("r", a.get("rx", 0)), a.get("r", a.get("ry", 0)); hj = [(x - w, y), (x + w, y), (x, y - h), (x, y + h)]
                else: x, y, w, h = a["x"], a["y"], a["width"], a["height"]; hj = [(x, y), (x + w, y), (x, y + h), (x + w, y + h)]
                if any((u - cx) ** 2 + (v - cy) ** 2 > rad ** 2 for u, v in hj): continue
                for n, v in a.items():
                    g = cx + (v - cx) * k if n in ("x", "cx") else cy + (v - cy) * k if n in ("y", "cy") else v * k
                    e = re.sub(rf' {n}="[-\d.]+"', f' {n}="{f(g)}"', e, count=1)
            s.o[i] = re.sub(r'stroke-width="([\d.]+)"', lambda q: f'stroke-width="{f(float(q.group(1)) * k)}"', e)
    def ut(s, id_): (UT / f"{id_}.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="60 40 520 330">\n' + "\n".join(s.o) + "\n</svg>\n", encoding="utf-8")
A = {}
def m(id_, farge):
    def w(fn): A[id_] = (farge, fn); return fn
    return w
GULL = "#c8a14a"

# ---------- prøvene ----------
@m("elna-1-grasshopper", dict(k="#65855c", l="#8aa67f", d="#4d6946", t="#f1f5ea", b="#4a6644", s=""))
def _(s):
    s.R(236, 222, 190, 60, "#46603f", 4); s.R(96, 324, 440, 20, s.c["b"], 8); s.R(100, 324, 432, 5, "#7f9c74", 2)
    s.R(486, 226, 30, 92, "#3a4f36", 10); s.R(508, 238, 10, 68, "#8d958c", 5)
    s.P("M132 252H492V326H300V310Q300 302 290 302H172Q148 302 142 284Z", s.c["k"]); s.P("M142 284Q148 302 172 302H290Q300 302 300 310V326H312V304Q312 292 298 292H176Q158 292 152 284Z", s.c["d"])
    s.P("M132 252H492V259H133Z", s.c["l"]); s.P("M130 250Q132 244 142 244H216V253H131Z", SL)
    s.P("M150 98Q152 92 162 92H446Q494 92 494 142V252H432V170Q432 148 410 148H250Q236 148 231 160L216 192Q211 206 196 206H168Q153 206 151 190Z", s.c["k"])
    s.P("M494 142V252H484V146Q484 102 446 102H160V93H446Q494 92 494 142Z", s.c["l"]); s.L("M252 151H410Q429 151 429 170V250", s.c["d"], 6)
    s.P("M150 98Q152 92 162 92H176V206H168Q153 206 151 190Z", SL); s.L("M163 112Q158 136 163 160", SM)
    s.R(132, 164, 20, 26, ST, 4); s.R(126, 169, 7, 16, SM, 3); s.R(164, 74, 16, 12, ST, 2); s.R(168, 84, 8, 9, SM)
    s.R(296, 85, 86, 8, SL, 4); s.R(332, 76, 14, 10, "#22261f", 3); s.spiss(426, 92, 30); s.C(448, 87, 7, ST)
    s.naal(184, 206, 248); s.C(454, 276, 6, SL); s.C(196, 280, 3.5, "#354a31"); s.C(222, 280, 3.5, "#354a31"); s.L("M480 300L524 314L506 356", "#7b837a", 6)
    s.navn(318, 126, "Elna 1", 200, 40)
@m("singer-201k", SVART)
def _(s):
    s.P("M480 226H528Q538 226 538 236V258Q538 268 528 268H480Z", "#26292a"); s.hjul(512, 138, 112, "#1b1d1e", 26); s.plate(88, 552, 308, 24, GULL)
    s.P("M142 104Q142 88 160 88H444Q498 88 498 140V308H388V204Q388 172 356 172H262Q244 172 234 190L204 240Q199 248 190 248H168Q157 248 155 238Z", s.c["k"])
    s.P("M160 88H444Q498 88 498 140V160Q490 102 440 100H146Q148 88 160 88Z", s.c["l"]); s.R(382, 301, 122, 8, "#33383a", 2)
    s.P("M190 104L198 104L188 246L172 246Z", SL); s.L("M192 118L190 200", SM, 3); s.spenning(222, 196, 17); s.R(160, 70, 18, 11, ST, 3); s.R(165, 80, 8, 9, SM); s.snelle(400, 90)
    s.R(428, 134, 34, 80, "#8f9694", 3); s.C(445, 174, 31, "#8f9694"); s.C(445, 174, 28, "#111314"); s.R(442, 152, 6, 42, SL, 3); s.L("M445 188L458 202", "#ffffff", 6)
    s.E(445, 244, 12, 17, GULL); s.E(445, 244, 7, 11, "#9d7a30"); s.R(443, 272, 4, 30, ST, 2); s.naal(178, 248, 305); s.navn(308, 138, "201K", 150)
def pf26(s, fri, navn, tynn=False):
    c = s.c; EL = "#f0ebdc"
    s.hjul(510, 128, 98, c["k"], 20); s.R(530, 104, 14, 50, SL, 5)
    if fri:
        s.friarm(140, 392, 262, 46, 96, 520, 336, 14); s.P(f"M300 312H392V326H112V320Z", c["l"]); s.R(384, 248, 126, 88, c["b"], 4); s.R(384, 248, 126, 4, c["d"]); s.R(140, 266, 52, 30, c["l"], 4); s.R(372, 258, 12, 60, c["d"], 3)
        s.C(446, 292, 9, EL); s.L("M446 292L444 306", EL, 7); s.C(486, 292, 7, EL); b = 248
    else:
        s.P("M124 292H508L494 314H150Z", c["d"]); s.P("M226 312H246L242 350H230ZM438 312H458L454 350H442Z", c["b"]); s.plate(100, 512, 276, 18); b = 277
    s.kasse(134, 504, 78, 72, 216, 386, 168, b, 32, 2, toph=28); s.R(135, 105, 368, 4, "#e6e8e6")
    s.R(206, 67, 112, 7, c["l"], 3); s.R(216, 73, 8, 6, c["d"]); s.R(296, 73, 8, 6, c["d"])
    s.R(324, 62, 12, 12, SL, 3); s.C(330, 92, 19, SL)
    for x, y in ((330, 80), (330, 104), (318, 92), (342, 92)): s.C(x, y, 2.5, "#4c5355")
    s.C(330, 92, 5, ST); s.spiss(394, 79); s.spiss(458, 79); s.C(478, 72, 6, SL); s.R(164, 84, 6, 84, "#4c5355", 3)
    s.spenning(190, 166, 16) if fri else s.skive(190, 166, 17); s.R(388, 146, 7, 38, EL, 3); s.skive(392, 144, 21, SL, EL, (34, 0)); s.skive(446, 208, 27, SL, EL, (44, 0))
    s.R(148, 216, 20, 12, SL, 3); s.naal(158, 226, b - 4); s.navn(276, 137, navn, 130)
@m("pfaff-260", GRAA)
def _(s): pf26(s, 0, "260")
@m("pfaff-360", GRAA)
def _(s): pf26(s, 1, "360")
@m("pfaff-362", GRAA)
def _(s): pf26(s, 1, "362")

# ---------- Husqvarna ----------
def hv(s, navn, svart=0, auto=0):
    c = s.c; MK = "#22282a" if svart else c["d"]
    s.friarm(118, 400, 262, 52, 84, 540, 328, 20); s.P("M388 236H502Q516 236 516 250V328H388Z", c["k"]); s.hjul(498, 128, 92, "#262c2b", 24)
    s.kasse(134, 502, 84, 74, 222, 392, 160, 328, 38, 3, toph=20, rund=52)
    for i in range(5): s.L(f"M{138+i*.6} {112+i*11}H{176-i}", c["l"], 3)
    s.L("M182 98V218", SL, 4); s.L("M188 74L214 86", ST, 5); s.C(300, 88, 3, c["d"]); s.C(352, 88, 3, c["d"])
    s.C(214, 168, 17, "#22282a"); s.C(214, 168, 9, ST); s.C(396, 148, 20 if auto else 17, "#22282a"); s.L("M396 136V160", SL, 5)
    s.R(436, 116, 38, 122, c["l"], 6); s.C(455, 142, 16, "#22282a"); s.C(455, 142, 8, ST); s.R(446, 176, 18, 40, "#22282a", 6); s.L("M455 182V208", SL, 4); s.C(455, 228, 6, ST)
    s.C(330, 290, 4, SL); s.C(448, 296, 7, GULL); s.naal(164, 222, 258); s.navn(298, 130, navn, 140, 42)
@m("husqvarna-19e", GRONN)
def _(s): hv(s, "19E")
@m("husqvarna-automatic-21", GRONN)
def _(s): hv(s, "21", auto=1)
@m("husqvarna-14", GRONN)
def _(s):
    # Etter museets bilder: rundt hode, stor bunnplate, brunt håndhjul og to brune knapper. Kneespaken er utelatt.
    c = s.c; B, BL = "#6b2a20", "#9a4a3a"
    s.P("M82 334H540Q550 334 551 344L553 358H70L73 344Q74 334 82 334Z", c["d"]); s.P("M82 334H540Q548 334 550 340H74Q76 334 82 334Z", c["l"])
    s.E(512, 132, 21, 50, B); s.E(519, 132, 13, 42, BL); s.E(521, 132, 7, 27, B)
    s.P("M106 262H400V236H496V334H262Q256 316 236 314H146Q104 310 106 262Z", c["k"]); s.L("M112 264H392", c["l"], 5); s.L("M262 330Q254 312 234 310H148", c["d"], 5)
    s.P("M150 82Q152 72 164 72H192Q202 72 214 82L236 92H480Q498 92 498 110V334H392V214Q392 176 354 176H226Q212 176 210 190L206 214Q202 232 182 232H132Q102 232 104 190Q108 118 150 82Z", c["k"])
    s.L("M238 96H478Q492 96 493 110", c["l"], 6); s.L("M228 173H354Q395 173 395 214V328", c["d"], 6); s.L("M160 84V226", "#22282a", 5)
    s.R(174, 60, 18, 14, SL, 4); s.R(352, 52, 4, 40, SM)
    s.C(190, 204, 19, "#22282a"); s.C(190, 204, 11, ST); s.C(190, 204, 5, "#22282a")
    s.R(428, 106, 34, 12, "#22282a", 6); s.C(445, 146, 23, SL); s.C(445, 146, 18, B); s.C(445, 146, 9, BL)
    s.R(464, 182, 7, 50, "#22282a", 3); s.C(467, 214, 9, B); s.R(420, 190, 16, 20, "#22282a", 5)
    s.C(430, 296, 18, SL); s.C(430, 296, 14, B); s.C(430, 296, 7, BL)
    s.R(114, 256, 72, 9, SL, 4); s.naal(148, 230, 258)
    s.navn(302, 134, "14", 130)
@m("husqvarna-20", GRONN)
def _(s):
    c = s.c; s.friarm(118, 400, 266, 48, 84, 540, 328, 20); s.P("M388 240H502Q520 240 520 256V328H388Z", c["k"]); s.R(498, 84, 34, 88, SL, 14); s.R(498, 84, 12, 88, ST, 4)
    s.kasse(134, 502, 86, 80, 224, 392, 164, 328, 42, 3, toph=18, rund=48); s.L("M176 96V218", SL, 4); s.spenning(212, 172, 17); s.skive(388, 146, 20, SL, "#ffffff", (0, -16)); s.R(430, 118, 48, 30, c["l"], 5); s.C(454, 133, 9, "#fff"); s.R(430, 170, 48, 30, c["l"], 5); s.C(454, 185, 9, "#fff"); s.R(424, 288, 60, 16, c["l"], 4); s.naal(162, 224, 262); s.navn(292, 134, "20", 130)
@m("husqvarna-2000", dict(k="#d2ae5a", l="#e6cc8c", d="#a5843a", t="#2b2a20", b="#d2ae5a", s=""))
def _(s):
    c = s.c; s.R(76, 334, 474, 20, "#f4f3ea", 3, "#8797a3"); s.hjul(510, 118, 56, "#f4f3ea", 20, "#8797a3")
    s.P("M116 74H508V200Q508 240 520 262V334H336Q330 316 300 316H92V256H288Q360 256 378 206Q384 142 312 142H222Q192 142 180 208H116Q104 140 116 74Z", c["k"]); s.P("M116 74H508V86H114Z", c["l"])
    s.P("M116 74H128Q120 140 132 208H116Q104 140 116 74Z", "#f4f3ea"); s.R(136, 82, 5, 54, "#22282a", 2)
    s.C(162, 142, 15, "#22282a"); s.C(162, 142, 9, c["l"]); s.P("M372 94H504L498 124H378Z", "#22282a")
    for i, k in enumerate(("#d9a441", "#cf5b4a", "#5b8fc4", "#e7e2d0")): s.R(386 + i * 28, 101, 22, 16, k, 2)
    for x, y in ((404, 156), (466, 156), (466, 222)): s.C(x, y, 22, "#f4f3ea"); s.C(x, y, 14, c["d"]); s.C(x, y, 6, "#f4f3ea")
    s.C(466, 262, 6, "#f4f3ea"); s.naal(146, 208, 254); s.navn(262, 114, "2000", 150)
@m("husqvarna-combina-ii", HVIT)
def _(s):
    s.P("M78 330H300L312 318H534L546 354H70Z", "#343b3f"); s.R(498, 92, 40, 66, "#343b3f", 5)
    s.P("M124 78H506V322H296V312H96V250H290Q382 250 382 196Q380 148 330 142H238Q214 142 200 172L178 206H124Q108 140 124 78Z", s.c["k"], s.c["s"]); s.R(490, 80, 5, 240, SL)
    s.R(108, 98, 24, 26, "#343b3f", 3); s.R(138, 80, 6, 60, "#343b3f"); s.L("M232 147H330Q376 152 377 196", SL, 6)
    s.L("M364 96H484", ST, 5); s.C(398, 134, 23, "#22282a"); s.L("M398 120V148", SL, 6); s.C(458, 134, 23, "#22282a"); s.C(458, 134, 11, ST); s.C(458, 200, 25, "#22282a"); s.L("M458 184V216", SL, 7); s.C(458, 244, 6, "#fff", ST)
    s.R(98, 262, 54, 44, "#fff", 4, ST); s.C(125, 284, 16, "#22282a"); s.L("M125 274V294", SL, 5); s.R(100, 246, 90, 5, SL); s.naal(144, 206, 247); s.navn(254, 112, "Combina", 200, 42)
@m("husqvarna-51a", dict(k="#8d9496", l="#aeb4b5", d="#5d6466", t="#15191a", b="#2a2f31", s=""))
def _(s):
    c = s.c; s.plate(84, 552, 314, 20); s.hjul(500, 132, 116, "#2a2f31", 30); s.kasse(130, 502, 84, 78, 230, 388, 170, 314, 40, 3, toph=20)
    for i in range(6): s.L(f"M133 {110+i*10}H146", c["d"], 3)
    s.L("M168 74L196 98", ST, 5)
    for x in (400, 446): s.R(x - 13, 74, 26, 10, SL, 3); s.R(x - 5, 62, 10, 12, ST, 2)
    s.C(208, 176, 18, "#22282a"); s.C(208, 176, 9, ST); s.R(376, 160, 32, 44, c["l"], 4); s.L("M392 170V198", "#22282a", 13); s.R(428, 146, 34, 138, c["l"], 6); s.R(440, 158, 9, 52, "#22282a", 3); s.C(445, 214, 11, "#22282a"); s.C(445, 256, 15, "#22282a"); s.L("M445 246V266", SL, 5); s.C(482, 156, 12, SL); s.C(482, 156, 5, SM); s.naal(162, 230, 310); s.navn(298, 138, "51A", 140)
@m("husqvarna-33", GRONN)
def _(s):
    s.plate(84, 552, 312, 22); s.eiker(520, 146, 62); s.R(490, 134, 26, 22, SM, 4); s.klassisk(134, 50, 92, 22, 380, 486, 312, 184, 246, 6, 14); s.snelle(300, 114); s.spiss(356, 106, 30)
    s.spenning(202, 202, 17); s.C(430, 138, 24, SL); s.C(430, 138, 17, "#22282a"); s.L("M430 126V150", SL, 6); s.R(420, 176, 32, 54, SL, 8); s.C(436, 200, 12, "#22282a"); s.C(438, 254, 9, SM); s.C(438, 282, 12, SM); s.C(438, 282, 6, ST); s.naal(154, 246, 308); s.navn(306, 150, "33", 140)
@m("husqvarna-10-vs", SVART)
def _(s):
    s.plate(84, 540, 306, 20, GULL); s.R(130, 326, 22, 22, "#1b1d1e", 4); s.R(150, 326, 370, 10, "#33383a", 3); s.eiker(514, 158, 78, n=10); s.klassisk(140, 46, 96, 26, 376, 470, 306, 188, 236, 4, 16)
    s.R(186, 116, 32, 40, ST, 3); s.snelle(414, 104); s.spiss(300, 122, 34); s.spenning(198, 200, 15); s.R(424, 160, 12, 54, GULL, 3); s.R(404, 190, 52, 9, ST, 3); s.L("M452 220H520", ST, 9)
    s.L("M396 288Q430 262 404 246M454 290Q470 268 452 256", GULL, 3); s.naal(156, 236, 302); s.navn(302, 154, "VS", 140, 44)

# ---------- Pfaff ----------
@m("pfaff-30", SVART)
def _(s):
    s.plate(84, 552, 312, 22, GULL); s.eiker(520, 158, 72); s.R(478, 140, 32, 20, ST, 4); s.klassisk(138, 48, 92, 22, 380, 476, 312, 184, 248, 0, 14); s.R(352, 70, 26, 18, ST, 5); s.C(365, 66, 9, SM)
    s.spenning(202, 204, 18); s.R(418, 146, 22, 84, SL, 3); s.R(425, 154, 8, 68, "#22282a"); s.C(429, 188, 9, ST); s.L("M392 298V262Q396 244 412 240M470 298V262", GULL, 3); s.naal(156, 248, 308); s.navn(300, 146, "30", 140)
@m("pfaff-31", SVART)
def _(s):
    s.plate(84, 540, 306, 20, GULL); s.R(430, 326, 20, 26, "#1b1d1e", 3); s.eiker(508, 154, 80, n=9); s.klassisk(148, 36, 106, 16, 388, 468, 306, 190, 236, 2, 12); s.spiss(214, 122, 36); s.spiss(388, 106, 36)
    s.R(156, 66, 7, 42, ST, 2); s.spenning(136, 196, 15); s.R(120, 192, 12, 8, SM, 3); s.L("M480 236L500 250H540", ST, 8); s.C(544, 250, 13, SM); s.L("M398 292V262Q402 246 416 242M462 292V258", GULL, 3); s.naal(164, 236, 302); s.navn(300, 154, "31", 140)
@m("pfaff-k-l", SVART)
def _(s):
    s.plate(84, 540, 308, 22, GULL); s.eiker(514, 160, 84, n=6); s.klassisk(140, 44, 104, 18, 380, 470, 308, 192, 250, 0, 14); s.R(154, 68, 8, 38, ST, 2); s.R(176, 112, 26, 26, ST, 3); s.snelle(258, 124); s.snelle(396, 110)
    s.P("M416 178H432L440 262H408Z", ST); s.R(396, 262, 58, 12, SM, 3); s.L("M396 230H502", ST, 8); s.C(504, 230, 10, SM); s.L("M204 214Q198 232 188 240M394 296Q406 286 400 276M462 296Q452 286 458 276M392 150Q412 132 440 144Q458 154 452 170", GULL, 3.5); s.spenning(196, 176, 12); s.naal(158, 250, 304); s.navn(308, 156, "K / L", 130, 42)
def pf130(s, navn):
    s.plate(84, 552, 312, 22, GULL); s.hjul(500, 134, 104, "#1b1d1e", 26); s.R(528, 112, 14, 44, ST, 5); s.klassisk(136, 50, 88, 26, 380, 484, 312, 186, 252, 2, 12); s.spiss(238, 114, 38); s.spiss(330, 104, 38)
    s.R(362, 104, 44, 32, ST, 4); s.C(384, 150, 24, SL); s.C(384, 150, 15, "#f4f1e6"); s.L("M384 138V162", SM, 6); s.R(436, 150, 22, 70, SL, 3); s.R(443, 156, 8, 58, "#22282a"); s.L("M447 186L468 180", SL, 8)
    s.spenning(204, 210, 18); s.C(178, 114, 5, SL); s.C(178, 214, 4, SL); s.naal(156, 252, 308); s.navn(280, 152, navn, 116)
@m("pfaff-130", SVART)
def _(s): pf130(s, "130")
@m("pfaff-138", SVART)
def _(s):
    s.plate(76, 556, 312, 22); s.R(506, 98, 16, 100, "#1b1d1e", 6); s.R(520, 110, 14, 76, "#33383a", 5); s.R(532, 122, 14, 52, ST, 5); s.klassisk(126, 50, 86, 22, 398, 510, 312, 186, 250, 12, 4); s.spiss(252, 108, 46); s.R(392, 90, 84, 9, SL, 3)
    s.C(176, 136, 11, ST); s.C(202, 136, 11, ST); s.C(182, 176, 16, SL); s.C(182, 176, 8, SM); s.R(352, 110, 36, 22, ST, 4); s.C(370, 148, 21, SL); s.C(370, 148, 13, SM); s.R(426, 136, 16, 86, SL, 4); s.R(431, 142, 6, 74, "#22282a"); s.R(424, 246, 58, 24, SL, 3); s.C(484, 240, 4, ST); s.C(426, 284, 4, ST); s.naal(148, 250, 308); s.navn(280, 150, "138", 120)
@m("pfaff-38", SVART)
def _(s):
    s.plate(76, 556, 312, 22); s.eiker(524, 150, 66, "#2a2e30", 6); s.klassisk(130, 48, 92, 20, 388, 496, 312, 182, 250, 6, 12); s.spiss(238, 112, 36); s.L("M356 98V56H404V98", ST, 3); s.snelle(380, 100)
    s.C(176, 158, 9, ST); s.C(196, 162, 9, ST); s.spenning(184, 200, 17); s.R(346, 122, 30, 20, ST, 4); s.C(361, 160, 18, SL); s.C(361, 160, 11, SM); s.R(424, 142, 16, 60, SL, 3); s.R(429, 148, 6, 48, "#22282a"); s.L("M432 190L450 212", ST, 11); s.R(500, 232, 46, 16, ST, 4); s.C(548, 240, 12, SM); s.naal(150, 250, 308); s.navn(276, 146, "38", 120)
def pfk(s, navn, fri):
    c = s.c; s.R(506, 80, 14, 86, "#f4f3ea", 5, ST); s.R(520, 80, 18, 86, "#f4f3ea", 7, ST)
    if fri: s.friarm(146, 420, 262, 42, 100, 516, 330, 16); s.P("M408 262H506V330H424Q408 320 408 304Z", c["b"]); s.R(120, 346, 24, 8, SM, 3); s.R(474, 346, 24, 8, SM, 3); b = 264
    else: s.plate(84, 552, 278, 15); s.P("M100 293H506V346H494L490 326H118L114 346H100Z", c["d"]); s.R(356, 298, 44, 14, SL, 3); b = 279
    s.kasse(128, 504, 78, 76, 226, 384, 158, b, 14, 0, toph=14, rund=14); s.R(158, 80, 4, 144, c["d"]); s.R(172, 82, 6, 70, "#22282a", 3)
    s.C(196, 180, 18, "#f4f3ea") if not fri else s.spenning(196, 180, 18); s.R(296, 66, 60, 12, SL, 5); s.R(312, 58, 28, 8, "#f4f3ea", 3); s.spiss(286, 79, 36); s.spiss(366, 79, 36)
    if fri: s.R(434, 100, 32, 14, "#22282a", 7); s.C(478, 107, 8, "#f4f3ea")
    else: s.C(456, 114, 12, "#22282a"); s.C(456, 114, 5, ST); s.L("M452 132L466 128", SL, 5)
    s.R(406, 178, 42, 74, "#f4f3ea", 6, ST); s.R(414, 188, 9, 52, "#22282a", 2); s.R(426, 214, 18, 14, SL, 3); s.C(470, 206, 5, SM); s.naal(166, 226, b - 5 + (0 if not fri else -2)); s.navn(290, 120, navn, 130)
@m("pfaff-90", NOYT)
def _(s): pfk(s, "90", 0)
@m("pfaff-93", NOYT)
def _(s): pfk(s, "93", 1)
@m("pfaff-230", dict(k="#8d8472", l="#b3ab99", d="#6b6353", t="#2a2118", b="#a5a397", s=""))
def _(s):
    c = s.c; s.plate(84, 552, 312, 18); s.hjul(500, 132, 112, c["d"], 26); s.kasse(132, 504, 82, 76, 232, 390, 172, 312, 36, 4, toph=30); s.R(134, 111, 369, 3, c["l"]); s.spiss(256, 82, 30); s.snelle(364, 84); s.C(466, 74, 7, SL)
    s.L("M178 96V222", SL, 4); s.L("M206 92V116", SL, 4); s.spenning(212, 184, 17); W = "#fbfaf4"
    s.L("M334 134V150", W, 10); s.L("M400 128V144", W, 10); s.R(350, 124, 36, 22, SL, 5); s.C(368, 158, 22, W); s.C(368, 158, 7, SM); s.L("M366 182L356 190", W, 8); s.C(450, 214, 20, W); s.L("M452 226L462 252", W, 11); s.L("M456 200L468 192", SM, 7); s.C(464, 282, 9, SL); s.naal(164, 232, 308); s.navn(262, 144, "230", 112)

# ---------- Singer og slekt ----------
def si15(s, navn, eik, gull=GULL):
    s.plate(84, 548, 310, 22, gull); s.eiker(520, 146, 58) if eik else s.hjul(502, 142, 104, s.c["b"], 26); s.R(488, 116, 24, 20, ST, 4); s.klassisk(148, 40, 94, 22, 384, 484, 310, 182, 244, 0, 10)
    s.R(110, 194, 34, 16, ST, 4); s.R(128, 188, 10, 28, SM, 4); s.snelle(414, 96); s.R(430, 146, 24, 82, SL, 3); s.C(442, 186, 27, SL); s.C(442, 186, 22, "#22282a"); s.L("M442 168V204", SL, 6); s.L("M444 200L454 212", SL, 6); s.naal(166, 244, 306); s.navn(306, 148, navn, 140)
@m("singer-15-88-89", SVART)
def _(s): si15(s, "15", 1); s.E(442, 256, 11, 15, GULL)
@m("japansk-ha-1", NOYT)
def _(s): si15(s, "HA-1", 0, "")
@m("singer-66", SVART)
def _(s):
    s.plate(84, 552, 310, 22, GULL); s.eiker(518, 158, 78); s.klassisk(136, 46, 96, 28, 382, 480, 310, 190, 254, 2, 12); s.snelle(412, 102); s.spenning(200, 214, 17); s.C(504, 156, 14, ST)
    s.L("M394 294Q418 278 404 262Q396 250 408 240M474 294Q450 280 462 262Q470 250 458 240", GULL, 3.5); s.C(434, 270, 7, "#b5473a"); s.E(434, 212, 13, 18, GULL); s.E(434, 212, 7, 11, "#9d7a30"); s.L("M412 124Q440 112 462 134Q470 150 456 164", GULL, 3.5); s.C(436, 144, 6, "#b5473a"); s.L("M180 116L190 170", GULL, 3); s.naal(154, 254, 306); s.navn(300, 158, "66", 140)
@m("singer-99k", SVART)
def _(s):
    s.plate(118, 526, 312, 22, GULL); s.eiker(496, 176, 66); s.klassisk(164, 42, 116, 26, 366, 456, 312, 206, 262, 2, 10); s.R(172, 76, 8, 28, ST, 2); s.spenning(222, 226, 15); s.spiss(394, 120, 34); s.C(410, 236, 11, SM); s.C(410, 236, 5, ST)
    s.L("M374 298Q396 284 384 268M448 298Q428 284 440 268", GULL, 3); s.L("M392 142Q418 130 440 150", GULL, 3); s.R(134, 334, 18, 14, "#1b1d1e", 2); s.R(494, 334, 18, 14, "#1b1d1e", 2); s.naal(180, 262, 308); s.navn(304, 176, "99K", 126)
@m("singer-215g", SVART)
def _(s):
    s.plate(84, 552, 312, 22); s.hjul(506, 134, 100, "#1b1d1e", 26); s.R(486, 104, 34, 18, ST, 5); s.kasse(140, 500, 88, 66, 252, 388, 176, 312, 38, 4, toph=12, rund=30)
    s.R(136, 98, 26, 146, SL, 6)
    for i in range(4): s.L(f"M{141+i*5.5} 106V236", ST, 2)
    s.R(152, 68, 14, 20, ST, 3); s.snelle(360, 90); s.spiss(420, 90, 30); s.spenning(212, 210, 17); s.C(446, 158, 26, SL); s.C(446, 158, 21, "#22282a"); s.L("M446 142V174", SL, 6); s.C(446, 226, 15, SL); s.C(446, 226, 9, GULL); s.naal(166, 252, 308); s.navn(296, 138, "215G", 150)

def si27(s, navn, liten):
    if liten:
        s.R(96, 330, 446, 26, "#8a5a34", 5); s.R(100, 330, 438, 5, "#b07a4a", 2); s.plate(118, 526, 308, 22, GULL); s.eiker(500, 172, 66); a = (160, 38, 114, 24, 366, 452, 308, 202, 258, 0, 12)
    else: s.plate(84, 548, 310, 22, GULL); s.eiker(520, 156, 76); a = (138, 42, 94, 26, 384, 476, 310, 188, 250, 0, 14)
    hx, hw, top, sag, x0, x1, bunn, ot, hb = a[:9]; s.klassisk(*a); s.R(hx - 1, top - 34, 7, 34, ST, 2); s.R(hx + 34, top + 14, 26, 30, SM, 4); s.snelle(x1 - 62, top + 8); s.C(x1 + 14, top + 46, 13, ST); s.C(x1 + 14, top + 46, 5, SM)
    s.spenning(hx + hw + 16, hb - 46, 14); mx = (x0 + x1) / 2 + 4; s.E(mx, ot + 26, 11, 16, GULL); s.E(mx, ot + 26, 6, 10, "#9d7a30")
    s.L(f"M{mx-32} {bunn-16}Q{mx-14} {bunn-30} {mx-24} {bunn-48}M{mx+32} {bunn-16}Q{mx+14} {bunn-30} {mx+24} {bunn-48}", GULL, 3.5); s.L(f"M{mx-30} {top+36}Q{mx} {top+20} {mx+24} {top+44}", GULL, 3.5)
    if liten: s.C(mx, bunn - 30, 7, "#b5473a"); s.C(mx - 12, bunn - 20, 4, "#5f9a6a"); s.C(mx + 12, bunn - 20, 4, "#5f9a6a")
    else: s.C(mx, bunn - 32, 6, GULL)
    s.naal(hx + 16, hb, bunn - 4); s.navn((hx + hw + x0) / 2 + 24, top + 60, navn, 126, 42 if not liten else 38)
@m("singer-27-127", SVART)
def _(s): si27(s, "127", 0)
@m("singer-28-128", SVART)
def _(s): si27(s, "128", 1)
@m("singer-29k", SVART)
def _(s):
    c = s.c; s.R(430, 330, 116, 22, c["b"], 5); s.P("M436 332C470 300 440 270 412 262H128L112 250Q112 240 122 240H420Q500 240 506 332Z", c["k"]); s.L("M126 243H420", c["l"], 5)
    s.L("M170 96L236 74L396 96Q430 104 440 130M190 122L300 116L400 126", c["k"], 9); s.L("M212 88L232 116L262 80L286 114L318 86L344 118L376 94L396 122", c["k"], 7)
    s.P("M130 122Q130 96 156 96H172Q194 98 198 130H440Q486 134 486 190V250H424V204Q424 186 404 186H206Q202 206 184 206H146Q130 204 130 190Z", c["k"]); s.L("M206 136H440Q476 140 479 186", c["l"], 6); s.R(136, 112, 12, 84, SL, 5); s.R(154, 62, 9, 36, ST, 3); s.R(147, 56, 23, 9, SM, 4)
    s.C(178, 166, 12, ST); s.C(178, 166, 5, SM); s.eiker(516, 178, 70); s.R(488, 170, 22, 18, ST, 4); s.L("M438 316Q458 292 436 274", GULL, 3); s.naal(158, 206, 240); s.navn(312, 160, "29K", 150, 42)
# ---------- andre ----------
@m("bernina-record-730", dict(k="#e4dac2", l="#f0e9d8", d="#c2b697", t="#3b3f2c", b="#e4dac2", s="#9a9075"))
def _(s):
    c = s.c; O = "#6b6f4a"; s.friarm(118, 420, 252, 46, 110, 526, 320, 20, kant=c["s"]); s.R(504, 104, 18, 74, O, 7); s.kasse(118, 506, 80, 78, 200, 392, 156, 320, 22, 2, toph=16, rund=34)
    s.R(246, 74, 84, 9, c["d"], 3); s.R(256, 70, 26, 12, O, 3); s.spiss(312, 78, 14); s.R(158, 84, 6, 60, "#3b3f2c", 2); s.R(124, 150, 34, 4, c["d"]); s.R(168, 170, 9, 22, O, 3)
    s.C(436, 134, 19, SL); s.C(436, 134, 14, O); s.L("M436 146V168", O, 9); s.C(424, 158, 3, "#b5322b"); s.R(452, 196, 16, 40, "#fff", 3, c["s"]); s.R(457, 202, 6, 28, "#3b3f2c"); s.C(480, 226, 9, O); s.C(432, 288, 13, c["d"]); s.C(432, 288, 9, O); s.L("M500 318V352H372", SM, 5); s.naal(152, 200, 248); s.navn(284, 122, "730", 150)
def esup(s, navn):
    c = s.c; s.R(92, 326, 448, 20, c["b"], 10); s.R(100, 326, 432, 5, c["l"], 2); s.P("M110 262H400V322H150Q122 318 116 296Z", c["k"]); s.P("M118 300Q124 320 150 322H400V310H156Q130 310 118 300Z", c["d"]); s.R(108, 256, 92, 7, SL, 2)
    s.P("M136 132Q138 88 186 86H440Q506 86 510 156V326H372Q384 290 384 220Q384 158 340 156H246Q222 158 212 186Q200 224 178 226Q146 226 140 190Z", c["k"]); s.L("M186 91H440Q500 92 504 156V316", c["l"], 7); s.L("M248 159H340Q380 162 380 222", c["d"], 6)
    s.P("M136 132Q138 88 186 86H190Q176 140 184 224Q146 228 140 190Z", c["d"]); s.P("M372 86Q380 58 446 66Q470 70 478 96Q440 84 372 86Z", c["l"]); s.R(196, 78, 34, 8, SL, 4); s.C(286, 82, 6, ST)
    s.L("M398 312L452 226L496 316", SL, 6); s.L("M406 316L452 242L486 314", ST, 4); s.naal(170, 226, 258); s.navn(284, 124, navn, 184, 40)
@m("elna-supermatic", dict(k="#5c7f5f", l="#88a688", d="#41604a", t="#f1f5ea", b="#41604a", s=""))
def _(s): esup(s, "Supermatic")
def star(s, navn, topp, velger=1, hjul=0):
    c = s.c; s.friarm(122, 420, 262, 46, 102, 526, 328, 20, kant=c["s"]); s.R(504, 98, 22, 78, "#f3eedd", 6, c["s"]); s.kasse(122, 506, 80, 88, 196, 396, 160, 328, 16, 0, topp=topp, toph=22, rund=44); s.R(300, 68, 160, 10, SL, 3); s.spiss(430, 70, 12); s.spiss(462, 80, 22)
    if hjul: s.E(362, 80, 24, 12, "#343b3f"); s.R(330, 80, 64, 22, topp); s.L("M352 71V78M362 69V78M372 71V78", SL, 3)
    s.R(178, 88, 7, 74, "#343b3f", 2); s.C(148, 172, 20, "#fff", c["s"]); s.C(148, 172, 10, ST); s.R(141, 134, 14, 18, SL, 5)
    if velger: s.R(338, 128, 48, 14, "#343b3f", 3); s.C(362, 135, 8, SL)
    s.C(446, 138, 24, "#fff", c["s"]); s.C(446, 138, 14, ST); s.L("M446 128V148", "#fff", 5); s.R(126, 257, 92, 6, "#343b3f", 1); s.naal(164, 196, 257); s.navn(264, 132, navn, 130, 42)
ELF = dict(k="#f3eedd", l="#a9cdb4", d="#d5cdb4", t="#2d3a33", b="#f3eedd", s="#9b9680")
@m("elna-star", ELF)
def _(s): star(s, "Star", "#a9cdb4")
@m("elna-automatic", ELF)
def _(s): star(s, "ST", "#a9cdb4")
@m("elna-zig-zag", dict(ELF, l="#b3b9bb"))
def _(s): star(s, "ZZ", "#b3b9bb")
@m("elna-rettsom", dict(ELF, l="#b3b9bb"))
def _(s): star(s, "EC", "#b3b9bb", 0)
@m("elna-special", dict(ELF, l="#dfa9ae"))
def _(s): star(s, "SP", "#dfa9ae", 1, 1)
@m("elna-lotus", dict(k="#d9dcdb", l="#eceeed", d="#b3b8b8", t="#26323a", b="#d9dcdb", s="#8d979c"))
def _(s):
    c = s.c; MG = "#555c60"
    s.P("M150 296L92 340H214L232 296Z", MG); s.P("M232 296H398L452 340H208Z", c["l"], c["s"]); s.R(150, 340, 28, 10, "#343b3f", 2); s.R(440, 340, 28, 10, "#343b3f", 2)
    s.kasse(150, 474, 84, 76, 222, 370, 166, 322, 8, 4, toph=14, rund=8); s.P("M151 92Q151 85 158 85H176V222H168Q155 222 154 212Z", MG); s.R(472, 104, 24, 218, MG, 5); s.C(490, 146, 14, "#343b3f"); s.R(186, 72, 226, 10, MG, 4); s.R(430, 66, 12, 18, "#343b3f", 3)
    s.R(196, 92, 6, 72, "#343b3f", 2); s.C(222, 184, 17, "#343b3f"); s.C(222, 184, 8, SL)
    for x in (372, 426): s.C(x, 130, 23, "#343b3f"); s.C(x, 130, 17, "#4a5155"); s.L(f"M{x} 116V144", SL, 5)
    s.R(234, 290, 134, 7, SL, 2); s.R(150, 290, 90, 7, "#343b3f", 1); s.naal(200, 222, 290); s.navn(280, 130, "Lotus", 124, 42)

def gk(s, navn, topp, gu):
    c = s.c; s.plate(84, 552, 314, 18); s.hjul(500, 134, 100, "#f1ead6" if not gu else c["l"], 28); s.kasse(130, 504, 80, 84, 232, 392, 174, 314, 36, 6, topp=topp, toph=34)
    s.spiss(330, 81, 26); s.spiss(376, 81, 26); s.R(148, 62, 18, 10, ST, 3); s.R(152, 70, 10, 11, SM); s.R(202, 68, 12, 26, SL, 3); s.L("M192 100V206", "#22282a", 5)
    s.spenning(214, 192, 19)
    if gu:
        for i in range(4): s.L(f"M{144+i*9} 124V210", c["d"], 3)
        s.R(232, 122, 160, 46, c["l"], 6); s.R(258, 126, 108, 12, "#fbf7e6", 2); s.L("M312 127V137", "#b5322b", 3); s.C(244, 154, 9, SL); s.C(380, 154, 9, SL); s.C(442, 142, 22, SL); s.C(442, 142, 14, "#fff"); s.navn(312, 153, navn, 90, 26, "#2f4a3d")
        s.R(424, 204, 34, 74, SL, 5); s.R(436, 212, 9, 54, "#22282a", 2); s.C(444, 252, 9, "#fff"); s.C(410, 288, 8, SL)
    else:
        for i in range(4): s.L(f"M140 {134+i*9}H166", c["d"], 4)
        s.R(346, 104, 38, 48, SL, 5); s.R(353, 122, 24, 24, "#22282a", 3); s.C(404, 146, 10, SL); s.R(434, 140, 20, 72, SL, 4); s.R(440, 146, 8, 60, "#22282a", 2); s.L("M444 184L460 190", "#f1ead6", 10); s.R(462, 298, 36, 16, "#f1ead6", 5); s.C(538, 150, 9, SM); s.navn(276, 144, navn, 112, 42)
    s.naal(164, 232, 310)
@m("gritzner-gu", dict(GRONN, k="#5f8a72", l="#efe7cf", d="#3f6351", b="#527a65"))
def _(s): gk(s, "GU", "#efe7cf", 1)
@m("kayser-ka-s", dict(GRONN, k="#5a8069", l="#86a893", d="#41604f", b="#4d705c"))
def _(s): gk(s, "KA-S", "#eadfc6", 0)
@m("necchi-bu", SVART)
def _(s):
    s.plate(84, 552, 312, 22, GULL); s.R(488, 100, 40, 66, "#33383a", 5); s.R(526, 88, 16, 92, "#1b1d1e", 6); s.R(538, 96, 7, 76, SL, 3); s.klassisk(140, 44, 90, 26, 384, 484, 312, 186, 242, 16, 6); s.C(186, 104, 7, SL); s.spiss(254, 112, 28); s.snelle(396, 104)
    s.R(332, 122, 96, 48, SL, 4); s.R(340, 130, 56, 8, "#22282a", 2); s.C(406, 134, 5, SM); s.R(340, 150, 78, 8, "#22282a", 2); s.C(366, 154, 7, SL); s.R(438, 134, 24, 112, SL, 4); s.R(446, 144, 8, 72, "#22282a", 2); s.C(450, 176, 9, ST); s.C(450, 228, 7, SM); s.C(190, 202, 19, SL); s.C(190, 202, 12, "#f4f1e6"); s.C(190, 202, 5, SM); s.naal(158, 242, 308); s.navn(268, 146, "BU", 100, 44)
@m("adler-30", SVART)
def _(s):
    c = s.c; s.R(468, 226, 60, 130, c["d"], 6); s.P("M150 262L200 254H480V292H214Z", c["k"]); s.P("M150 262L200 254H480V262H196Z", c["l"]); s.C(488, 274, 12, SL); s.C(488, 274, 6, SM)
    s.L("M154 88L196 78L372 82Q414 86 440 110M182 100L300 118L380 128", c["d"], 7); s.L("M212 82L222 104L258 82L272 112L308 82L322 118L356 84L372 122", c["d"], 6)
    s.P("M128 138H190V148H440V204H214L190 210V226H128Z", c["k"]); s.R(128, 138, 26, 88, c["l"], 4); s.L("M194 151H436", c["l"], 6); s.R(150, 78, 10, 62, ST, 3); s.R(143, 72, 24, 10, SM, 4); s.R(166, 160, 26, 32, SM, 5); s.C(192, 176, 9, ST)
    s.C(466, 172, 88, SL, ST, 4); s.C(466, 172, 74, "#e9eceb"); s.C(466, 172, 16, ST); s.C(466, 172, 7, SM); s.R(528, 138, 18, 22, "#22282a", 8); s.naal(160, 226, 262); s.navn(300, 180, "30", 130)
@m("tsjajka-115", NOYT)
def _(s):
    c = s.c; s.plate(84, 552, 312, 18); s.hjul(500, 130, 100, c["d"], 24); s.kasse(134, 502, 80, 76, 234, 392, 172, 312, 20, 6, toph=18); s.spiss(356, 80, 30); s.spiss(394, 80, 30); s.R(296, 72, 30, 8, SL, 3)
    for i in range(6): s.L(f"M141 {152+i*11}H166", c["d"], 3)
    s.spenning(214, 186, 16); s.R(174, 88, 5, 80, "#22282a", 2); s.C(400, 124, 18, SL); s.C(400, 124, 9, "#22282a"); s.P("M438 126L470 134L458 206L436 202Z", SL); s.L("M452 142L448 186", "#22282a", 6); s.C(452, 172, 8, "#fff"); s.C(440, 270, 8, SL); s.R(408, 302, 34, 10, SL, 4); s.naal(164, 234, 308); s.navn(290, 138, "115-1", 160)

# ---------- flere Singer ----------
TAN = dict(k="#d9c49c", l="#f1e7cf", d="#b59d72", t="#4a3a22", b="#d9c49c", s="#94805a")
@m("singer-221-222", SVART)
def _(s):
    s.hjul(472, 168, 92, "#1b1d1e", 22); s.R(436, 226, 74, 58, "#26292a", 14); s.R(498, 238, 12, 34, "#4e5557", 5)
    s.P("M108 282H222V298H122Q108 298 108 290Z", "#1b1d1e"); s.L("M114 285H216", "#4e5557", 4); s.R(216, 280, 8, 22, ST, 2)
    s.R(222, 282, 262, 46, "#1b1d1e", 6); s.R(226, 283, 254, 4, "#4e5557", 2); s.R(234, 296, 238, 22, "#26292a", 4); s.L("M234 322H472", GULL, 2.5)
    for x in (236, 456): s.R(x, 328, 16, 9, "#0e1011", 3)
    s.klassisk(224, 38, 124, 16, 388, 462, 284, 200, 246, 0, 8); s.R(222, 277, 86, 5, SL); s.spiss(398, 124, 30); s.L("M292 132Q318 116 344 128", ST, 9); s.C(224, 224, 14, SL); s.C(224, 224, 7, SM)
    s.R(418, 196, 16, 54, SL, 4); s.R(423, 202, 6, 42, "#22282a"); s.L("M426 218L440 214", SL, 6); s.E(426, 266, 9, 11, GULL); s.L("M392 146Q418 134 442 152", GULL, 3.5); s.L("M400 272Q392 262 398 250M452 272Q460 262 452 250", GULL, 3)
    s.naal(240, 246, 279); s.navn(328, 172, "221", 104, 42)
def slant(s, navn, skive=0, lys="", fri=0):
    """400- og 301-serien: skrått hode og lyskasse under armen."""
    c = s.c; mork = c["k"] == "#1f2223"; s.hjul(506, 134, 104, c["b"] if mork else c["l"], 24, c["s"])
    if fri:
        s.P("M84 292H214V318H100Q84 316 84 304Z", c["k"], c["s"]); s.R(206, 288, 338, 44, c["k"], 6, c["s"]); s.R(210, 290, 330, 5, c["l"], 2); s.R(262, 300, 5, 30, c["d"])
        for x in (184, 330, 512): s.P(f"M{x} 318H{x+22}L{x+18} 346H{x+4}Z", c["d"])
        b = 288
    else: s.plate(84, 548, 310, 20, "", c["s"]); b = 310
    s.kasse(134, 508, 80, 78, 232, 396, 170, b, 22, 20, toph=22, rund=30)
    lc = lys or c["l"]; s.P("M238 142H396V178H252Q236 178 232 164Z", lc, c["s"] or "#4e5557")
    s.R(420, 176, 40, 88, "#22282a", 5); s.R(436, 184, 8, 44, SL, 2); s.L("M440 206L456 202", "#fff", 7); s.C(440, 246, 10, SL); s.C(440, 246, 5, "#22282a")
    s.L("M180 92L176 178", "#22282a" if not mork else SL, 4); s.spenning(214, 192, 17); s.R(152, 66, 14, 14, ST, 3); s.C(480, 72, 6, SL); s.L("M474 80H492", ST, 4)
    if skive:
        s.P("M242 104H404L396 140H250Z", "#22282a"); s.R(356, 116, 32, 7, SL, 3); s.C(312, 118, 25, "#f6f1e2", c["s"]); s.C(304, 118, 3, SM); s.C(320, 118, 3, SM); s.snelle(276, 86); s.snelle(376, 86); s.navn(330, 162, navn, 110, 32)
    else: s.spiss(366, 81, 34); s.R(262, 156, 118, 8, SL if mork else "#22282a", 4); s.navn(312, 121, navn, 130, 42)
    s.naal(176, 232, b - 4)
@m("singer-301", SVART)
def _(s): s.P("M96 322H536L520 350H112Z", "#33393b"); slant(s, "301", 0, "#33393b"); s.R(108, 332, 416, 4, GULL, 2)
@m("singer-401", TAN)
def _(s): slant(s, "401", 1)
@m("singer-404", TAN)
def _(s): slant(s, "404")
@m("singer-411-431", dict(TAN, k="#dccfb2", b="#dccfb2", l="#efe7d4", d="#b8a988", s="#968a6c"))
def _(s): slant(s, "431", 1, fri=1)
@m("singer-185k", dict(k="#cdb189", l="#e2cda9", d="#a3865c", t="#4a3220", b="#7d5b3f", s="#8c7049"))
def _(s):
    s.R(338, 178, 60, 70, "#5d4431", 14); s.hjul(500, 140, 128, "#7d5b3f", 28); s.R(484, 122, 20, 34, ST, 5); s.plate(96, 540, 312, 20); s.kasse(140, 494, 88, 74, 244, 396, 176, 312, 44, 6, toph=46, rund=30)
    s.R(152, 62, 14, 26, ST, 3); s.R(148, 58, 22, 8, SM, 3); s.L("M184 100V206", "#22282a", 4); s.snelle(424, 88); s.C(330, 84, 7, ST); s.spenning(214, 210, 18); s.R(424, 176, 38, 96, "#22282a", 8); s.R(439, 184, 8, 44, SL, 2); s.L("M443 208L458 204", "#fff", 7); s.C(443, 252, 11, "#f6f1e2")
    s.naal(170, 244, 308); s.navn(306, 140, "185K", 150, 42)
@m("singer-206-306", SVART)
def _(s):
    s.plate(84, 552, 312, 22, GULL); s.hjul(504, 136, 122, "#1b1d1e", 28); s.C(498, 210, 18, ST); s.C(498, 210, 8, SM); s.klassisk(134, 56, 84, 14, 376, 490, 312, 180, 250, 0, 8); s.R(376, 74, 100, 12, "#33393b", 5); s.spiss(330, 86, 34); s.spiss(404, 76, 24)
    s.C(420, 122, 24, SL); s.C(420, 122, 15, "#22282a"); s.L("M420 110V134", SL, 5); s.C(436, 178, 17, SL); s.C(436, 178, 9, SM); s.R(418, 208, 38, 72, SL, 5); s.R(432, 216, 9, 52, "#22282a", 2); s.L("M437 242L454 238", "#fff", 7)
    s.spenning(208, 212, 18); s.naal(154, 250, 308); s.navn(292, 142, "306", 130)
@m("singer-237", dict(k="#e2d2a8", l="#efe5c8", d="#bba878", t="#fff7e2", b="#e2d2a8", s="#9a8a5e"))
def _(s):
    s.hjul(506, 146, 128, "#efe5c8", 26, s.c["s"]); s.plate(88, 548, 312, 18, "", s.c["s"]); s.kasse(132, 510, 80, 82, 238, 396, 176, 312, 18, 10, toph=18, rund=20)
    s.P("M236 108H488Q496 108 496 116V250Q496 260 486 260H440Q430 260 428 250L414 172Q412 162 402 162H250Q236 162 234 150Z", "#93764a", "#5e4a2c"); s.R(172, 90, 8, 88, "#22282a", 3); s.spenning(222, 196, 19)
    s.R(368, 128, 58, 7, "#22282a", 3); s.R(402, 122, 9, 19, SL, 3); s.R(464, 176, 9, 62, "#22282a", 3); s.L("M468 206L484 202", "#fff", 8); s.C(468, 134, 11, "#c5452f"); s.R(344, 50, 30, 28, "#c5452f", 3); s.R(340, 76, 38, 5, "#8a2f20", 2); s.R(160, 70, 16, 10, "#22282a", 3); s.R(272, 70, 12, 10, "#22282a", 3); s.spiss(438, 80, 18)
    s.naal(168, 238, 308); s.navn(300, 136, "237", 110, 42)
@m("singer-48k", SVART)
def _(s):
    s.plate(92, 520, 310, 24, GULL); s.eiker(490, 142, 82); s.klassisk(144, 34, 92, 8, 394, 456, 310, 170, 252, -4, 12); s.R(148, 54, 8, 40, ST, 2); s.R(166, 78, 14, 22, SM, 4); s.spiss(330, 100, 34); s.snelle(386, 92); s.R(462, 276, 34, 30, ST, 4); s.C(484, 262, 19, SL); s.C(484, 262, 9, SM); s.spenning(196, 230, 14)
    for x, y in ((398, 120), (424, 136), (434, 168), (424, 212), (424, 252)): s.C(x, y, 8, GULL); s.C(x, y, 3.5, "#1f2223")
    s.L("M380 128Q410 104 440 126Q456 150 444 184Q430 206 424 232Q416 262 434 284M404 146Q418 152 412 166M410 236Q398 252 406 274", GULL, 3); s.L("M150 110V236", GULL, 3); s.L("M250 300H380", GULL, 3)
    s.naal(158, 252, 306); s.navn(292, 138, "48K", 130, 42)

# ---------- nye fra utvidet kildesøk ----------
@m("anker-rz", SVART)
def _(s):
    s.P("M150 330H470L452 350H400V360H350V350H168Z", "#2a2e30"); s.plate(84, 540, 312, 20); s.hjul(484, 138, 128, SL, 22, SM); s.C(482, 170, 15, ST, SM); s.L("M214 74L282 92", "#33393b", 18); s.L("M216 70L280 87", "#5d6567", 4); s.klassisk(140, 46, 84, 28, 384, 474, 312, 186, 252, 2, 12); s.spiss(372, 92, 38)
    s.P("M356 128Q394 96 434 126L402 170Q392 176 384 168Z", SL, SM); s.L("M366 130Q394 110 424 130", SM, 4); s.L("M394 158L394 128", "#22282a", 5); s.C(394, 162, 9, "#fff")
    s.R(436, 146, 24, 82, SL, 10); s.R(444, 156, 8, 58, "#22282a", 3); s.C(448, 208, 9, "#fff", SM); s.E(430, 258, 13, 18, GULL); s.E(430, 258, 7, 11, "#9d7a30"); s.R(402, 288, 56, 14, SL, 6); s.spenning(204, 208, 19); s.C(200, 106, 9, ST); s.R(480, 236, 28, 46, "#d9dbd2", 9); s.naal(158, 252, 308); s.navn(290, 154, "RZ", 100, 42)
@m("pfaff-332", dict(k="#d8c9a6", l="#ebe1c8", d="#b09f78", t="#40351f", b="#cdbd97", s="#8f8059"))
def _(s):
    c = s.c; W = "#fffdf4"; s.hjul(506, 130, 108, c["d"], 24); s.friarm(140, 396, 262, 46, 100, 524, 332, 16); s.P("M384 250H510V332H384Z", c["b"], c["s"]); s.kasse(130, 506, 80, 76, 228, 388, 168, 252, 34, 4, toph=30); s.R(131, 109, 374, 3, "#fffaf0"); s.R(222, 66, 108, 12, c["l"], 5); s.spiss(352, 80, 38); s.spiss(396, 80, 38)
    s.L("M174 94V214", "#4c5355", 4); s.spenning(208, 182, 18); s.C(372, 100, 14, SL, SM); s.C(372, 100, 5, SM); s.L("M342 134V152", W, 10); s.L("M406 122V140", W, 10); s.C(374, 150, 21, W, c["s"]); s.C(374, 150, 8, ST); s.C(448, 206, 22, SL); s.C(448, 206, 15, W); s.L("M450 210L466 242", W, 11); s.C(446, 290, 9, W); s.C(484, 290, 7, W)
    s.naal(158, 228, 258); s.navn(264, 142, "332", 104, 42)

@m("anker-phoenix-gloria", dict(k="#dccfb0", l="#eee6d0", d="#b8a880", t="#40351f", b="#dccfb0", s="#938663"))
def _(s):
    c = s.c; s.P("M102 290H538L550 344H90Z", c["k"], c["s"]); s.P("M105 290H535L538 298H103Z", c["l"]); s.L("M94 332H546", c["d"], 5); s.hjul(504, 138, 104, c["l"], 24, c["s"]); s.kasse(134, 508, 80, 78, 236, 400, 170, 290, 40, 8, toph=22, rund=22)
    s.C(332, 114, 27, SL, SM); s.C(332, 114, 18, "#fff"); s.C(332, 114, 5, SM); s.C(396, 116, 24, c["l"], SM, 5); s.R(444, 124, 40, 13, "#fff", 6, SM); s.C(452, 218, 24, SL, SM); s.C(452, 218, 16, "#fff"); s.L("M452 208V228", SM, 5)
    s.L("M176 94V216", "#4c5355", 4); s.spenning(214, 194, 18); s.spiss(300, 82, 26); s.spiss(372, 82, 26); s.naal(166, 236, 287); s.navn(242, 128, "Gloria", 112, 36)
@m("husqvarna-1310-4310", NOYT)
def _(s):
    c = s.c; MK = "#22282a"; s.hjul(506, 134, 98, MK, 24); s.plate(84, 540, 314, 12); s.kasse(130, 504, 84, 78, 240, 386, 172, 314, 10, 10, toph=8, rund=46); s.R(131, 94, 34, 142, c["l"], 5); s.R(140, 100, 16, 24, "#fff", 3); s.R(170, 90, 5, 84, MK, 2); s.R(150, 76, 326, 7, c["d"], 3); s.spiss(420, 78, 18); s.spiss(456, 78, 18)
    for x, y in ((404, 150), (462, 152), (460, 218)): s.C(x, y, 22, MK); s.C(x, y, 13, "#4a5155"); s.L(f"M{x} {y-14}V{y+6}", SL, 5)
    s.R(410, 296, 34, 16, MK, 4); s.naal(172, 240, 310); s.navn(292, 128, "1310", 150)

# ---------- 0.8: Bernina, nye Pfaff og mindre europeiske merker ----------
def alfa(s, navn, blank=0):
    c = s.c; s.P("M96 326H536L530 352H102Z", "#c9a873" if blank else c["d"]); s.plate(84, 548, 308, 20, "" if blank else GULL)
    s.hjul(506, 134, 104, c["k"], 14); s.R(526, 78, 12, 118, SL, 6); s.R(468, 116, 48, 22, ST, 4)
    s.klassisk(142, 40, 92, 24, 390, 476, 308, 180, 242, 0, 34); s.R(154, 60, 8, 34, ST, 2); s.R(146, 54, 24, 10, SL, 4); s.spiss(420, 90, 40); s.R(406, 84, 28, 7, "#2f5d49" if blank else c["l"], 3)
    s.R(106, 188, 32, 18, ST, 5); s.R(122, 184, 9, 26, c["d"], 4); s.C(434, 168, 31, SL if not blank else c["l"], c["d"]); s.C(434, 168, 24, c["k"] if blank else "#f0ebdc"); s.R(431, 146, 7, 42, "#15191a", 2); s.C(418, 184, 8, SL)
    s.C(434, 244, 19, GULL); s.C(434, 244, 11, "#8f2f2a" if blank else c["k"]); s.R(500, 214, 18, 46, c["d"], 4); s.C(520, 224, 5, SL); s.naal(162, 242, 304); s.navn(290, 148, navn, 128)
@m("alfa-44", dict(k="#56808f", l="#87adb9", d="#3c616e", t="#f1ecd2", b="#49707e", s=""))
def _(s): alfa(s, "44", 1)
@m("alfa-40", SVART)
def _(s): alfa(s, "40")
@m("koehler-11-30", SVART)
def _(s):
    s.plate(84, 552, 312, 24, GULL); s.eiker(520, 142, 74, n=5); s.R(488, 124, 28, 22, ST, 4); s.klassisk(140, 46, 90, 22, 386, 480, 290, 182, 250, 0, 14)
    s.P("M362 290H498L510 314H350Z", s.c["d"]); s.R(364, 286, 132, 7, s.c["l"], 3); s.R(152, 64, 10, 30, ST, 2); s.C(157, 62, 8, SL); s.spiss(250, 114, 40); s.spiss(404, 90, 40)
    s.spenning(206, 200, 16); s.P("M436 150H456L450 242H432Z", SL); s.L("M446 160L441 232", "#22282a", 6); s.L("M444 202L470 196", SL, 7); s.C(472, 196, 7, SM); s.C(488, 246, 8, ST); s.naal(162, 250, 308); s.navn(300, 146, "11-30", 140)

def b53(s, navn, enkel, mork):
    """Bernina 530 og 532: friarm på flat sokkel, mørk topp og mørkt friarmbord."""
    c = s.c; k = c["s"]; s.P("M100 324Q104 308 124 306H520Q530 318 528 348H96Z", c["k"], k); s.P("M98 340H528V349H96Z", c["d"])
    s.friarm(114, 420, 250, 56, 140, 400, 300, 4, kant=k); s.P("M112 306H430L470 320H112Z", mork); s.P("M112 246H396V258H114Z", mork)
    s.R(502, 88, 24, 92, mork, 11); s.kasse(120, 506, 78, 76, 200, 392, 154, 326, 26, 2, topp=mork, toph=17, rund=34); s.P("M394 246H505V326H394Z", c["l"], k)
    s.P("M116 120Q104 150 114 190H126V120Z", mork); s.R(144, 100, 6, 84, "#3b4246", 2); s.C(196, 180, 21, mork); s.C(196, 180, 12, SL)
    if not enkel: s.R(280, 70, 26, 13, SL, 3); s.R(330, 72, 14, 10, SL, 3)
    s.C(434, 126, 20, mork); s.L("M434 138V160", mork, 9); s.C(434, 126, 9, SL)
    s.R(456, 152, 18, 54, mork, 6); s.R(462, 158, 6, 42, SL); s.R(458, 174, 14, 9, c["l"], 2, mork); s.C(478, 224, 6, mork)
    s.C(434, 288, 17, mork); s.C(434, 288, 9, SL); s.L("M494 322V354H376", SM, 6); s.naal(148, 200, 246); s.navn(290, 124, navn, 140)
@m("bernina-530", HVIT)
def _(s): b53(s, "530", 0, "#3b4246")
@m("bernina-532", NOYT)
def _(s): b53(s, "532", 1, "#4c7397")

def pf74(s, navn, hjulf, stolpe):
    """Pfaff 74 og 92: glatt kropp på flat plate, rund broderiskive på toppen."""
    c = s.c; s.hjul(506, 124, 100, hjulf, 24, "" if hjulf != "#f4f3ea" else ST); s.R(534, 104, 10, 42, ST, 4); s.plate(84, 548, 304, 14)
    if stolpe: s.P("M104 318H534V352H512V334L300 326Z", c["d"])
    s.kasse(130, 504, 84, 76, 236, 388, 166, 305, 14, 0, toph=13, rund=16); s.R(156, 86, 4, 146, c["d"]); s.R(172, 90, 6, 70, "#22282a", 3)
    s.spenning(198, 188, 20); s.spiss(278, 84, 34); s.spiss(378, 84, 34); s.R(288, 72, 80, 13, SL, 6); s.R(300, 62, 56, 11, "#6b7376", 5); s.R(314, 55, 28, 8, SL, 3)
    s.R(430, 110, 40, 18, "#22282a", 9); s.C(442, 119, 7, SL); s.C(468, 119, 13, "#f4f3ea", ST); s.C(468, 119, 4, SM)
    s.R(406, 208, 42, 80, "#f4f3ea", 5, ST); s.R(414, 218, 10, 50, "#22282a", 2); s.R(424, 250, 20, 13, SL, 3); s.R(431, 262, 5, 18, "#22282a"); s.R(462, 214, 14, 26, c["d"], 4); s.C(469, 221, 3.5, SL); s.C(469, 233, 3.5, SL)
    s.naal(166, 236, 300); s.navn(300, 126, navn, 130)
@m("pfaff-74", NOYT)
def _(s): pf74(s, "74", "#22282a", 0)
@m("pfaff-92", NOYT)
def _(s): pf74(s, "92", "#f4f3ea", 1)
@m("pfaff-96-97", NOYT)
def _(s):
    c = s.c; W = "#f4f3ea"; s.hjul(506, 130, 104, W, 24, ST); s.friarm(130, 400, 262, 44, 96, 526, 328, 20); s.P("M378 252H504Q518 252 518 266V330H378Z", c["k"]); s.L("M392 256H500", c["l"], 5); s.R(112, 347, 22, 8, SM, 3); s.R(488, 347, 22, 8, SM, 3)
    s.kasse(130, 504, 82, 74, 220, 392, 170, 254, 12, 0, toph=10, rund=12); s.P("M206 152Q208 138 222 138H503V160H198Z", c["l"]); s.L("M206 161H503", c["d"], 3)
    for x in (252, 452): s.R(x - 18, 146, 36, 6, "#22282a", 3); s.R(x - 5, 142, 10, 14, W, 2, SM)
    s.R(166, 84, 7, 66, "#22282a", 3); s.spenning(186, 186, 20); s.spiss(288, 82, 36); s.spiss(360, 82, 36); s.R(308, 72, 32, 11, W, 4, ST); s.R(420, 72, 8, 11, SL, 2); s.R(456, 74, 22, 9, W, 4, ST)
    s.E(434, 216, 21, 30, W, ST); s.R(432, 194, 8, 42, "#22282a", 4); s.R(418, 222, 18, 11, SL, 2, SM); s.C(478, 216, 5, SM); s.naal(160, 220, 258); s.navn(318, 112, "96 / 97", 170, 38)
LGRAA = dict(k="#c6cac9", l="#e0e3e2", d="#9aa1a2", t="#22282a", b="#b9bebe", s="#7c8689")
@m("pfaff-285-297", LGRAA)
def _(s):
    c = s.c; M = "#2a2f31"; s.hjul(506, 124, 90, M, 22); s.R(92, 302, 444, 42, c["l"], 5, c["s"]); s.L("M96 326H532", c["d"], 3); s.R(110, 343, 26, 8, SM, 3); s.R(492, 343, 26, 8, SM, 3)
    s.kasse(134, 504, 84, 72, 220, 392, 164, 304, 10, 0, toph=22, rund=10); s.P("M218 146H503V164H206Z", M); s.C(188, 180, 24, M); s.C(188, 180, 10, SL); s.R(162, 92, 5, 60, M, 2); s.spiss(332, 84, 38); s.spiss(436, 84, 38)
    s.R(400, 184, 90, 26, c["l"], 3, c["s"]); s.L("M412 197H438M452 197H478", M, 4); s.R(436, 220, 20, 62, M, 4); s.R(418, 246, 26, 18, M, 4); s.R(442, 226, 8, 24, SL, 2); s.naal(162, 220, 298); s.navn(318, 124, "285", 150, 40)
def pf12(s, navn, fri):
    """Pfaff 1212 og 1222: kantet lys kropp med én stor bryter."""
    c = s.c; M = "#2a2f31"; s.hjul(506, 122, 88, M, 20)
    s.friarm(150, 410, 268, 40, 92, 534, 330, 18, kant=c["s"]); s.R(388, 262, 130, 70, c["k"], 4, c["s"]); s.R(172, 280, 56, 4, c["d"])
    s.P("M138 90Q138 82 146 82H496Q504 82 504 90V266H392V172H282L228 224H142Z", c["k"], c["s"]); s.P("M139 104V90Q139 83 146 83H496Q503 83 503 90V104Z", c["l"]); s.L("M140 105H503", c["s"], 2.5); s.L("M141 162H290", c["s"], 2.5)
    s.R(250, 164, 142, 10, M, 2); s.R(182, 82, 6, 72, M, 2); s.L("M168 186V206M168 186H184", M, 4); s.spiss(388, 82, 32); s.spiss(446, 82, 32)
    s.C(448, 166, 34, "#fbfbf8", M, 3.5); s.C(448, 166, 24, c["l"], M); s.R(425, 160, 46, 12, M, 3); s.R(500, 214, 10, 18, M, 4); s.R(420, 262, 40, 7, M, 2)
    s.naal(172, 224, 264); s.navn(286, 132, navn, 152, 38)
@m("pfaff-1212", LGRAA)
def _(s): pf12(s, "1212", 1)
@m("pfaff-1222", dict(LGRAA, k="#d3d6d4", l="#e9ebea", b="#c6caca"))
def _(s): pf12(s, "1222", 1)
@m("pfaff-ringschiff", SVART)
def _(s):
    s.plate(84, 540, 308, 22, GULL); s.eiker(508, 154, 88, n=7); s.klassisk(138, 48, 98, 22, 386, 470, 308, 188, 250, 0, 14); s.R(152, 66, 10, 36, ST, 2); s.R(148, 60, 18, 9, SM, 3); s.snelle(396, 102)
    s.spenning(120, 172, 13); s.R(180, 108, 7, 66, SL, 3); s.L("M212 186Q204 210 194 226M396 296Q408 280 402 262M464 296Q454 280 460 262M148 250", GULL, 3.5); s.C(430, 156, 22, "none", GULL, 3.5); s.C(430, 156, 11, "none", GULL, 3); s.C(430, 156, 4, GULL)
    s.R(424, 206, 34, 46, ST, 5); s.C(462, 214, 17, SL); s.C(462, 214, 7, SM); s.C(436, 246, 9, SM); s.naal(162, 250, 304); s.navn(302, 148, "Ringschiff", 142, 36)
@m("veritas-8014", dict(k="#4b6a53", l="#f4f2ea", d="#35503d", t="#f3e6c4", b="#9dbbac", s=""))
def _(s):
    c = s.c; W = "#f4f2ea"; K = "#8f9a94"; E = "#eedfbd"; s.hjul(504, 138, 104, "#eee4cd", 24, K); s.R(538, 116, 14, 46, "#fbf8ee", 6, K)
    s.P("M130 322H490L470 334V354H446L440 336H150Z", c["d"]); s.R(82, 304, 456, 19, "#9dbbac", 8); s.R(88, 304, 444, 5, "#c0d6ca", 2); s.P("M94 300H210V304H88Z", SL)
    s.kasse(136, 504, 86, 72, 228, 392, 170, 305, 34, 10, topp=W, toph=30, rund=20); s.P("M127 118H158L170 226H150Q132 220 129 180Z", W, K); s.P("M127 122V110Q130 88 170 84Q330 66 480 84Q503 90 504 122Z", W, K); s.L("M134 123H502", "#22282a", 3.5)
    s.R(280, 66, 18, 10, "#8aa0b5", 3); s.R(440, 72, 34, 10, "#22282a", 3); s.R(168, 92, 6, 88, "#22282a", 3)
    s.C(196, 196, 22, "#fbf5e4", K); s.C(196, 196, 14, E); s.C(352, 150, 27, "#fbf5e4", K); s.C(352, 150, 18, E); s.C(314, 144, 8, E)
    s.R(410, 138, 62, 40, "#1d2422", 3); s.L("M418 158H464M426 144V172M440 144V172M454 144V172", "#5c6a63", 2); s.L("M462 262H500", "#fbf5e4", 13); s.C(446, 258, 27, "#fbf5e4", K); s.C(446, 258, 18, E); s.naal(172, 228, 300); s.navn(243, 152, "8014", 86, 40)

# ---------- 0.9: japanske maskiner, Bernina 105, Borletti og Jones ----------
def jp(s, hjulf, top="", toph=22, front="", bein=1, bed="", r=20, rund=26, skraa=2):
    """Japansk flatmaskin: rett kropp, egen frontplate, stoppeknapp på toppen og smal plate."""
    c = s.c; k = c["s"]; s.hjul(506, 128, 94, hjulf, 24, k and "#7c8689"); s.R(530, 108, 12, 42, SL, 5)
    if bein: s.P("M130 324H500L488 332H476L470 354H452L446 334H196L190 354H172L166 332H142Z", c["d"])
    s.R(84, 304, 460, 20, bed or c["b"], 8, k); s.R(90, 304, 448, 4.5, c["l"] if not bed else "#5b6568", 2); s.P("M92 300H214V304H86Z", SL)
    s.kasse(136, 504, 84, 70, 230, 390, 166, 305, r, skraa, topp=top, toph=toph, rund=rund)
    if front: s.P(f"M127 112Q127 85 150 85H172V230H142Q130 230 129 216Z", front, k)
    s.R(174, 88, 6, 78, "#22282a", 3); s.R(170, 66, 14, 18, ST, 3); s.R(166, 62, 22, 8, SL, 3); s.C(518, 296, 8, SL); s.C(518, 296, 3.5, SM)
def bryter(s, x, y, r, ytre=SL, midt="#f4f3ea", strek=1):
    s.C(x, y, r, ytre, SM, 2); s.C(x, y, r * .66, midt)
    if strek: s.L(f"M{f(x)} {f(y - r * .5)}V{f(y + r * .1)}", SM, 3)
@m("brother-opus-141", NOYT)
def _(s):
    c = s.c; jp(s, "#22282a", front=c["d"]); s.P("M292 108H476V140H352L338 152H298Q292 152 292 146Z", "#f4f3ea", SM); s.R(304, 116, 44, 12, "#22282a", 2); s.L("M384 126H464", SM, 5); s.C(428, 126, 5, c["d"]); s.C(456, 126, 5, c["d"])
    s.L("M372 126L356 156", SL, 9); s.C(372, 126, 13, SL, SM, 2); bryter(s, 430, 198, 28, strek=0); s.R(398, 288, 34, 14, SL, 4); s.spiss(300, 84, 18); s.spiss(346, 84, 18); s.spenning(198, 184, 15); s.naal(162, 230, 300); s.navn(234, 132, "141", 94, 42)
@m("janome-532", dict(k="#4f8f74", l="#a9d0b8", d="#39705a", t="#f6f3e4", b="#4f8f74", s=""))
def _(s):
    c = s.c; jp(s, "#a9d0b8", top="#a9d0b8", toph=26, front="#a9d0b8", bein=0); s.P("M242 122H484V276H452L426 168Q422 150 404 148H242Q236 148 236 135Q236 122 242 122Z", "#dcebdc", c["d"])
    for x in (290, 302, 314, 326, 338, 402, 414, 426, 438): s.R(x, 129, 4, 11, "#b5322b", 1)
    s.R(330, 103, 50, 9, "#22282a", 2); s.R(358, 97, 8, 22, SL, 2); s.C(396, 107, 7, SL); s.C(462, 170, 19, SL, SM); s.C(462, 170, 12, "#b5322b"); s.C(462, 170, 5, SL); s.C(448, 206, 8, SM); s.R(396, 286, 30, 17, SL, 4); s.R(214, 66, 10, 20, SL, 3)
    s.spenning(198, 188, 18); s.naal(162, 230, 300); s.R(434, 278, 52, 11, "#22282a", 2)
    s.navn(248, 98, "532", 100, 29, "#22402f")
@m("janome-525", dict(k="#f6f4ee", l="#ffffff", d="#cfd0ca", t="#4a3327", b="#f6f4ee", s="#9a9c96"))
def _(s):
    c = s.c; B = "#6b4433"; s.R(74, 324, 480, 28, "#ecd793", 8, "#b9a25c"); jp(s, "#f6f4ee", front="#ffffff", bein=0); s.R(190, 106, 296, 9, B, 3); s.R(298, 103, 40, 15, SL, 3, SM)
    s.P("M400 116H492V262Q492 274 480 274H424Q412 274 410 262Z", B); s.P("M410 124H484V258Q484 266 476 266H428Q420 266 419 258Z", "#fbfaf5")
    s.R(420, 130, 54, 14, "#b5322b", 2); s.R(428, 133, 5, 8, "#fff"); s.R(442, 133, 5, 8, "#fff"); s.R(456, 133, 5, 8, "#fff"); s.C(447, 190, 26, "#ead9a4", SM, 2); s.C(447, 190, 17, SL); s.L("M447 176V204", SM, 4); s.C(447, 240, 11, "#ead9a4", SM, 2)
    s.C(408, 296, 12, SL, SM, 2); s.spiss(404, 84, 18); s.R(446, 66, 20, 18, SL, 4); s.spenning(200, 190, 19); s.naal(162, 230, 300); s.navn(292, 141, "525", 130, 40)
@m("janome-360-361", NOYT)
def _(s):
    c = s.c; W = "#f4f3ea"; s.hjul(506, 122, 84, W, 20, ST); s.friarm(124, 420, 268, 46, 104, 530, 334, 16); s.P("M384 262H524V336H384Z", c["b"]); s.L("M108 334H380", c["l"], 4)
    s.kasse(134, 504, 84, 74, 226, 392, 170, 264, 12, 6, toph=20, rund=16); s.P("M125 86H184V148H127Z", c["d"]); s.R(136, 150, 40, 9, "#22282a", 3); s.L("M190 88V160Q190 176 198 180", "#22282a", 5); s.R(152, 68, 16, 16, SL, 4); s.spiss(396, 84, 34); s.spiss(426, 84, 34); s.R(454, 72, 24, 12, SL, 4)
    s.R(208, 140, 196, 20, W, 3, ST)
    for i in range(8): s.R(214 + i * 23.5, 144, 18, 12, "#22282a", 2); s.L(f"M{218 + i * 23.5} 150H{227 + i * 23.5}", W, 2)
    s.R(424, 104, 74, 154, c["l"], 5); bryter(s, 460, 134, 24, "#22282a", W); bryter(s, 460, 194, 24, "#22282a", W); s.R(446, 232, 30, 13, W, 3, SM); s.naal(160, 228, 262); s.navn(304, 119, "360", 160, 36)
@m("riccar-108", dict(NOYT))
def _(s):
    c = s.c; jp(s, SL, top=c["k"], front=c["d"], rund=52, r=16); s.C(318, 134, 40, c["l"]); bryter(s, 318, 134, 28, SL, "#f4f3ea"); s.L("M340 110L350 98", SL, 6); s.R(412, 142, 38, 92, "#f4f3ea", 3, SM); s.R(425, 156, 11, 62, "#22282a", 4); s.C(431, 196, 11, SL, SM, 2); s.R(466, 118, 32, 13, ST, 4)
    s.R(394, 284, 24, 20, "#f4f3ea", 4, SM); s.spenning(200, 186, 17); s.naal(162, 230, 300); s.navn(232, 128, "108", 88, 40)
@m("riccar-104b", dict(NOYT))
def _(s):
    c = s.c; jp(s, c["d"], top=c["d"], toph=14); s.R(252, 104, 226, 52, c["l"], 24)
    for i in range(5): s.L(f"M{266} {112 + i * 9}H{464}", c["k"], 1.5)
    bryter(s, 288, 130, 23, "#f4f3ea", "#22282a"); s.C(430, 130, 24, "#f4f3ea", SM, 2); s.L("M418 142L442 118", SM, 10); s.C(452, 194, 25, SL, SM, 2); s.C(452, 194, 13, "#f4f3ea"); s.P("M414 224Q426 216 432 230L428 262H418L412 236Z", "#22282a"); s.C(456, 240, 9, "#22282a", SL)
    s.R(414, 292, 8, 14, "#22282a"); s.R(438, 292, 8, 14, "#22282a"); s.spiss(412, 84, 34); s.C(198, 186, 15, "#22282a"); s.C(198, 186, 7, SL); s.naal(162, 230, 300); s.navn(358, 131, "104B", 70, 36)
def morse(s, navn, fire):
    c = s.c; K = "#22282a"; BL = "#3f7fae"; jp(s, SL if fire else c["l"], bed="" if fire else BL, front=c["l"])
    s.R(196, 108, 262, 48, K, 4, SL); s.R(200, 112, 164, 40, "#4b5458", 3); s.R(478, 104, 24, 32, ST, 4)
    if fire:
        s.R(204, 114, 156, 9, BL, 2)
        for i, q in enumerate(("#d9533c", "#5fa8d6", "#e0b04a") * 4): s.R(372 + i * 6.6, 116, 4, 16, q, 1)
        s.L("M376 144H446", SL, 4); s.C(414, 144, 6, SL)
    else: s.P("M382 116H452V148H372Z", BL); s.L("M388 126H446M384 138H446", "#9cc4de", 3)
    s.R(406, 170, 80, 122, K, 4, SL)
    for i in range(7): s.L(f"M412 {180 + i * 7}H480", "#4b5458", 1.5)
    s.C(446, 204, 25, "#4b5458", SL, 3); s.C(446, 204, 14, "#f4f3ea"); s.P("M416 262Q446 240 476 262L470 280Q446 266 422 280Z", BL); s.L("M446 276L434 250", SL, 6)
    s.spenning(200, 194, 18); s.spiss(330, 84, 32) if not fire else s.L("M314 76H346M372 76H404", SL, 6); s.spiss(384, 84, 32) if not fire else None; s.naal(162, 230, 300); s.navn(282, 137 if fire else 132, navn, 150, 27 if fire else 36, "#f4f3ea")
KREM = dict(k="#f1ead6", l="#fbf7ea", d="#cbc2a6", t="#26323a", b="#f1ead6", s="#96906f")
@m("morse-4300", KREM)
def _(s): morse(s, "4300", 0)
@m("morse-4400", KREM)
def _(s): morse(s, "4400", 1)
@m("toyota-2260", NOYT)
def _(s):
    c = s.c; s.hjul(506, 130, 84, c["d"], 20); s.P("M100 270Q100 262 108 262H512Q522 262 522 272V344H108Q100 344 100 336Z", c["k"]); s.P("M100 330H522V346H108Q100 346 100 338Z", c["d"]); s.L("M328 264V330", c["d"], 3); s.L("M112 312H322", c["d"], 5); s.P("M108 258H214V262H102Z", SL)
    s.kasse(140, 504, 84, 72, 222, 398, 168, 264, 8, 2, toph=18, rund=14); s.L("M132 142H188", c["d"], 3); s.L("M190 88Q178 130 192 176", "#22282a", 5); s.R(176, 70, 14, 14, SL, 3); s.R(234, 74, 30, 10, SL, 4); s.R(456, 70, 24, 14, SL, 4); s.C(424, 128, 32, "#f4f3ea", SM, 2.5); s.C(424, 128, 20, c["l"]); s.L("M424 100V118", SM, 4); s.R(444, 196, 18, 22, "#22282a", 5)
    s.naal(162, 222, 258); s.navn(298, 130, "2260", 180, 40)
@m("nelco-deluxe", NOYT)
def _(s):
    c = s.c; jp(s, SL, front=c["l"], bein=0); s.L("M186 158H400", c["d"], 3); s.P("M334 106H468V162H342Q334 162 334 154Z", "#f4f3ea", SM); s.R(336, 154, 130, 8, "#22282a", 2)
    for i in range(6): s.L(f"M{346 + i * 10} 113V120", SM, 2); s.L(f"M{410 + i * 9} 113V120", SM, 2)
    s.L("M400 134V158", SL, 8); s.C(400, 134, 16, "#22282a", SL); s.C(360, 98, 6, "#22282a"); s.L("M382 78H414M432 78H464", SL, 6); s.R(478, 104, 24, 32, ST, 4); s.C(440, 214, 28, "#f4f3ea", "#22282a", 6); s.C(440, 214, 13, SL, SM, 2)
    s.R(424, 292, 13, 12, "#22282a", 2); s.R(454, 292, 13, 12, "#22282a", 2); s.R(204, 66, 9, 20, SL, 3); s.spenning(200, 190, 18); s.naal(162, 230, 300); s.navn(262, 132, "Deluxe", 128, 34)
@m("wards-urr-260", NOYT)
def _(s):
    c = s.c; jp(s, SL, front=c["l"], bein=0, r=12); s.L("M186 112H502", c["d"], 3); bryter(s, 330, 134, 20, SL, "#f4f3ea"); bryter(s, 390, 134, 20, SL, "#f4f3ea"); s.R(404, 182, 90, 74, "#22282a", 3, SL); s.R(462, 187, 27, 64, "#f4f3ea", 2); s.C(434, 218, 24, "#4b5458", SL, 2); s.C(434, 218, 9, "#22282a"); s.L("M414 248H452", SL, 2)
    s.R(396, 286, 24, 18, SL, 4); s.R(218, 66, 14, 18, SL, 3); s.R(462, 66, 28, 14, "#22282a", 4); s.R(470, 78, 8, 8, SM); s.C(200, 190, 17, "#22282a", SL); s.L("M190 190H210M200 180V200", SL, 2.5); s.naal(162, 230, 300); s.navn(244, 137, "260", 100, 42)
@m("universal-knb", NOYT)
def _(s):
    c = s.c; jp(s, SL, top=c["l"], toph=22, front=c["l"], bein=0); s.P("M252 112H476L462 166H262Q252 166 252 156Z", c["d"], SL); s.R(334, 118, 64, 24, "#22282a", 2)
    for i in range(6): s.L(f"M{342 + i * 9.6} 122V138", "#d8b45a", 3)
    s.C(292, 138, 22, SL, SM, 2); s.C(292, 138, 13, "#22282a"); s.L("M270 144H314", SL, 6); s.C(434, 138, 22, SL, SM, 2); s.C(434, 138, 13, "#22282a"); s.L("M412 144H456", SL, 6); s.C(366, 154, 6, "#f4f3ea")
    s.L("M448 226L432 262", SL, 8); s.C(450, 214, 32, "#f4f3ea", "#22282a", 5); s.C(450, 214, 18, SL, SM, 2); s.C(450, 214, 8, "#f4f3ea"); s.spiss(384, 84, 36); s.spiss(430, 84, 36); s.spenning(200, 192, 18); s.naal(162, 230, 300); s.navn(217, 130, "KNB", 50, 34)
@m("bernina-105", SVART)
def _(s):
    s.P("M104 326H520L500 336H480L474 354H454L448 338H206L200 350H184L178 336H130Z", s.c["d"]); s.plate(76, 556, 308, 18); s.R(468, 116, 48, 18, ST, 4); s.hjul(504, 140, 108, "#1b1d1e", 14); s.R(524, 84, 12, 116, SL, 6)
    s.klassisk(146, 38, 94, 20, 392, 484, 308, 178, 240, 2, 2); s.spiss(262, 112, 40); s.spiss(338, 104, 40); s.R(156, 60, 10, 34, ST, 2); s.C(184, 128, 12, SL); s.L("M177 128H191", SM, 3); s.L("M124 126Q134 130 142 134", ST, 5); s.R(112, 178, 28, 34, ST, 4); s.C(112, 192, 10, SL); s.C(112, 192, 4, SM)
    s.C(436, 222, 27, "#8d9496"); s.C(436, 222, 22, "#1b1d1e"); s.C(436, 222, 11, "#8d9496"); s.L("M458 214L496 204", SL, 7); s.R(490, 176, 12, 62, ST, 5); s.C(496, 236, 8, SL); s.naal(162, 240, 304); s.navn(300, 144, "105", 130, 44, "#f1f1ec")
@m("borletti-1102", dict(k="#a5adb0", l="#c6cccd", d="#7f888b", t="#1f2527", b="#a5adb0", s=""))
def _(s):
    c = s.c; K = "#33393b"; s.R(144, 326, 24, 24, "#8a6a48", 2); s.R(462, 326, 24, 24, "#8a6a48", 2); s.R(76, 308, 488, 20, "#a98258", 3); s.R(76, 308, 488, 5, "#c9a67c", 2); s.R(120, 300, 392, 9, c["k"], 4); s.P("M128 296H226V300H122Z", SL)
    s.R(500, 92, 24, 96, SL, 4); s.R(520, 108, 20, 62, ST, 6); s.kasse(134, 502, 84, 72, 222, 408, 170, 302, 38, 4, topp="#f5f4ee", toph=20, rund=20); s.P("M396 180L330 158H396Z", c["k"]); s.R(338, 118, 62, 46, c["l"], 8); s.R(364, 104, 22, 9, K, 3); s.R(172, 92, 6, 64, K, 3); s.R(214, 70, 6, 16, SL, 2)
    s.P("M410 146H484L494 280H414Z", c["l"]); s.L("M432 154L456 176", SL, 6); s.C(432, 154, 8, K); s.C(456, 176, 7, K); s.C(452, 200, 13, K); s.R(447, 195, 10, 10, SL, 1); s.L("M430 226Q452 214 474 226", K, 5); s.C(428, 226, 7, K); s.C(474, 224, 7, K); s.L("M440 246Q454 242 466 248", K, 5); s.C(468, 247, 7, "#f5f4ee"); s.C(454, 266, 13, K); s.P("M454 258L461 271H447Z", SL)
    s.spenning(198, 178, 18); s.naal(162, 222, 296); s.navn(256, 134, "1102", 116, 40)
@m("jones-family-cs", SVART)
def _(s):
    s.P("M76 322H552L564 350H64Z", "#7a4a26"); s.R(82, 312, 464, 14, "#b5652f", 4); s.plate(98, 440, 298, 15, GULL); s.R(520, 108, 26, 100, "#1b1d1e", 9); s.R(440, 194, 90, 12, "#1b1d1e", 4); s.L("M540 204L548 232", SM, 6); s.L("M548 234H562", "#b5652f", 11); s.R(452, 126, 38, 20, "#1b1d1e", 4); s.eiker(486, 146, 72, n=6)
    s.klassisk(142, 42, 100, 20, 368, 446, 298, 186, 246, -6, 12); s.R(150, 72, 16, 30, ST, 3); s.R(144, 68, 28, 10, SL, 4); s.spiss(250, 116, 36); s.spiss(364, 98, 40); s.E(188, 142, 13, 18, SL); s.L("M181 142H195", SM, 3); s.spenning(150, 206, 14)
    s.C(406, 160, 30, GULL); s.C(406, 160, 23, "#1f2223"); s.C(406, 160, 17, GULL); s.C(406, 160, 8, "#a8322b"); s.L("M406 196V214M396 206H416", GULL, 4); s.P("M384 274Q408 250 432 274L426 288H390Z", GULL); s.C(408, 276, 7, "#a8322b"); s.L("M414 248H474", ST, 8); s.C(478, 248, 11, SM); s.C(446, 272, 13, SM); s.C(446, 272, 5, SL); s.naal(166, 246, 294); s.navn(290, 152, "CS", 110, 44)

# Kjennetegnene som forstørres: midtpunkt, radius og hvor mye.
_HV, _STAR = ((462, 177, 67.5, 1.24),), ((446, 138, 26, 1.5), (148, 172, 22, 1.4), (362, 135, 26, 1.35))
KJENNETEGN = {
    "elna-1-grasshopper": ((502, 328, 45, 1.45), (339, 84, 46, 1.35), (136, 177, 24, 1.6), (501, 272, 50, 1.2)), "elna-supermatic": ((455, 300, 75, 1.3),),
    "elna-star": _STAR, "elna-automatic": _STAR, "elna-zig-zag": _STAR, "elna-rettsom": _STAR, "elna-special": _STAR + ((362, 82, 28, 1.6),),
    "elna-lotus": ((372, 130, 24, 1.15), (426, 130, 24, 1.15), (222, 184, 18, 1.45)),
    "husqvarna-19e": _HV, "husqvarna-automatic-21": _HV, "husqvarna-1310-4310": ((404, 150, 23, 1.25), (462, 152, 23, 1.25), (460, 218, 23, 1.35)),
    "pfaff-260": ((330, 92, 31, 1.45),), "pfaff-360": ((330, 92, 31, 1.45),), "pfaff-362": ((330, 92, 31, 1.45),), "pfaff-230": ((368, 158, 26, 1.35), (454, 226, 42, 1.3)),
    "pfaff-332": ((374, 150, 24, 1.4), (452, 216, 36, 1.35), (372, 100, 16, 1.3)), "pfaff-90": ((427, 215, 45, 1.25), (326, 68, 34, 1.3)), "pfaff-93": ((427, 215, 45, 1.25), (326, 68, 34, 1.3)),
    "pfaff-130": ((384, 134, 44, 1.3),), "pfaff-138": ((370, 140, 36, 1.3),), "pfaff-k-l": ((424, 226, 52, 1.2),),
    "singer-15-88-89": ((442, 186, 30, 1.25),), "japansk-ha-1": ((442, 186, 30, 1.25),), "singer-201k": ((442, 180, 40, 1.3), (505, 247, 40, 1.2)), "singer-66": ((434, 212, 20, 1.4), (434, 270, 34, 1.15)),
    "singer-27-127": ((434, 214, 18, 1.5),), "singer-28-128": ((413, 228, 18, 1.4),), "singer-221-222": ((470, 254, 48, 1.3), (318, 126, 30, 1.4)),
    "singer-401": ((312, 112, 32, 1.24), (440, 220, 48, 1.2)), "singer-404": ((440, 220, 48, 1.3),), "singer-411-431": ((312, 112, 32, 1.24), (440, 220, 48, 1.2)), "singer-301": ((440, 220, 48, 1.3),),
    "singer-185k": ((443, 224, 52, 1.2),), "singer-206-306": ((420, 122, 25, 1.25), (436, 178, 18, 1.25)), "singer-237": ((360, 66, 26, 1.25), (474, 206, 34, 1.2)),
    "gritzner-gu": ((442, 142, 23, 1.3), (441, 241, 41, 1.2)), "kayser-ka-s": ((365, 128, 32, 1.25), (446, 176, 40, 1.2)), "anker-rz": ((394, 146, 46, 1.25), (430, 258, 20, 1.35)),
    "anker-phoenix-gloria": ((332, 114, 28, 1.2), (452, 218, 26, 1.35)), "tsjajka-115": ((400, 124, 19, 1.35), (452, 168, 48, 1.25)), "adler-30": ((537, 149, 16, 1.6), (466, 172, 92, 1.12), (178, 176, 24, 1.3)),
    "bernina-record-730": ((436, 146, 32, 1.45), (460, 216, 32, 1.35), (432, 288, 15, 1.5), (268, 76, 45, 1.3), (440, 335, 74, 1.12)),
    "husqvarna-2000": ((404, 156, 23, 1.25), (466, 156, 23, 1.25), (466, 222, 23, 1.35), (162, 142, 16, 1.4)),
    "husqvarna-combina-ii": ((398, 134, 24, 1.22), (458, 134, 24, 1.22), (458, 200, 26, 1.3), (125, 284, 38, 1.2)),
    "husqvarna-51a": ((208, 176, 19, 1.35), (445, 215, 72, 1.18), (423, 74, 38, 1.4)), "husqvarna-33": ((430, 138, 25, 1.35), (436, 203, 36, 1.2)),
    "husqvarna-20": ((454, 159, 54, 1.25),), "necchi-bu": ((380, 146, 55, 1.18), (450, 190, 58, 1.18), (190, 202, 20, 1.35)), "singer-215g": ((446, 158, 27, 1.4), (446, 226, 16, 1.5)),
    "singer-29k": ((178, 166, 13, 1.7), (315, 104, 150, 1.12)), "singer-48k": ((484, 280, 44, 1.25),), "pfaff-31": ((520, 246, 45, 1.3),), "singer-99k": ((410, 236, 12, 1.7),),
    "alfa-44": ((434, 168, 34, 1.2), (434, 244, 21, 1.35)), "alfa-40": ((434, 168, 34, 1.2), (434, 244, 21, 1.35)), "koehler-11-30": ((446, 196, 52, 1.2),),
    "bernina-530": ((434, 138, 34, 1.35), (465, 179, 30, 1.2), (434, 288, 18, 1.35), (310, 76, 38, 1.35)), "bernina-532": ((434, 138, 34, 1.35), (465, 179, 30, 1.2), (434, 288, 18, 1.35)),
    "pfaff-74": ((328, 72, 52, 1.2), (427, 248, 48, 1.15), (456, 119, 28, 1.25)), "pfaff-92": ((328, 72, 52, 1.2), (427, 248, 48, 1.15), (456, 119, 28, 1.25)),
    "pfaff-96-97": ((434, 216, 32, 1.25), (252, 149, 20, 1.3), (452, 149, 20, 1.3)), "pfaff-285-297": ((440, 250, 38, 1.25),), "pfaff-1212": ((448, 166, 37, 1.3),), "pfaff-1222": ((448, 166, 37, 1.3),),
    "pfaff-ringschiff": ((444, 226, 40, 1.2),), "veritas-8014": ((352, 150, 30, 1.18), (446, 258, 30, 1.18), (196, 196, 24, 1.2)),
    "brother-opus-141": ((430, 198, 31, 1.25), (366, 138, 28, 1.3)), "janome-532": ((462, 170, 21, 1.35),), "janome-525": ((447, 190, 28, 1.12),), "janome-360-361": ((460, 134, 26, 1.12), (460, 194, 26, 1.12)),
    "riccar-108": ((322, 130, 45, 1.25), (431, 188, 52, 1.12)), "riccar-104b": ((452, 194, 27, 1.2), (288, 130, 25, 1.2), (430, 130, 26, 1.2), (422, 240, 26, 1.2)), "morse-4300": ((446, 204, 28, 1.18),), "morse-4400": ((446, 204, 28, 1.18),),
    "toyota-2260": ((424, 128, 35, 1.08),), "nelco-deluxe": ((440, 214, 32, 1.25), (400, 142, 27, 1.2)), "wards-urr-260": ((330, 134, 22, 1.25), (390, 134, 22, 1.25), (448, 219, 60, 1.08)), "universal-knb": ((442, 226, 46, 1.2),),
    "bernina-105": ((436, 222, 28, 1.25), (126, 194, 32, 1.2)), "borletti-1102": ((444, 165, 24, 1.25), (452, 200, 15, 1.25), (454, 266, 15, 1.25)), "jones-family-cs": ((406, 160, 32, 1.2),),
}
for i, (farge, fn) in A.items():
    t = T(farge); fn(t)
    if TYD:
        for z in KJENNETEGN.get(i, ()): t.zoom(*z)
    t.ut(i)
print(len(A), "tegninger")
