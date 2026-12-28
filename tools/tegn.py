#!/usr/bin/env python3
"""Lager de stiliserte modelltegningene. Egne former, tegnet etter å ha sett på kildene. Ingen logoer."""
import json, sys
from pathlib import Path
UT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "data/tegninger"; BG = "#e2eef8"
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
        s.R(x - 5, y, 10, (yb - y) * .45, ST, 2); s.R(x - 1.5, y + (yb - y) * .4, 3, (yb - y) * .6 - 2, SM)
        s.R(x + 8, y, 5, (yb - y) - 14, ST); s.P(f"M{f(x)} {f(yb-14)}H{f(x+24)}V{f(yb-7)}H{f(x-8)}Z", SM)
    def eiker(s, x, y, r, c="#1b1d1e", n=9, fl=.42):
        import math
        s.E(x, y, r * fl, r, "none", c, 9)
        s.E(x, y, r * fl - 4, r - 4, "none", ST, 2)
        for i in range(n):
            a = 2 * math.pi * i / n; s.L(f"M{f(x)} {f(y)}L{f(x + math.cos(a)*(r*fl-3))} {f(y + math.sin(a)*(r-3))}", c, 4)
        s.E(x, y, 7, 13, ST)
    def hjul(s, x, y, h, c, b=22, kant=""):
        s.R(x - 14, y - 12, 18, 24, SM); s.R(x, y - h/2, b, h, c, b * .42, kant); s.R(x + b - 7, y - h*.4, 7, h*.8, SL, 3.5, kant and "#9aa7b0")
    def skive(s, x, y, r, ytre=SL, indre="#f0ebdc", spak=None, spakf="#f0ebdc"):
        s.C(x, y, r, ytre)
        if spak: s.L(f"M{f(x)} {f(y)}L{f(x+spak[0])} {f(y+spak[1])}", spakf, r * .42)
        s.C(x, y, r * .64, indre)
    def spenning(s, x, y, r=15): s.C(x, y, r, SL); s.C(x, y, r * .7, ST); s.C(x, y, r * .36, SM)
    def spiss(s, x, y, h=26): s.R(x - 2, y - h, 4, h, SM)
    def snelle(s, x, y): s.R(x - 2, y - 42, 4, 10, SM); s.R(x - 15, y - 34, 30, 32, "#f1eee2", 2); s.R(x - 18, y - 36, 36, 5, "#b98b52", 2); s.R(x - 18, y - 5, 36, 5, "#b98b52", 2)
    def plate(s, x0, x1, y, h=20, gull="", kant=""):
        s.R(x0, y, x1 - x0, h, s.c["b"], 6, kant); s.R(x0 + 4, y, x1 - x0 - 8, 4.5, s.c["l"], 2)
        if gull: s.R(x0 + 12, y + h - 7, x1 - x0 - 24, 2.5, gull)
        s.P(f"M{f(x0+6)} {f(y-4)}H{f(x0+112)}V{f(y)}H{f(x0)}Z", SL)
    # --- kropper ---
    def klassisk(s, hx, hw, top, sag, x0, x1, bunn, ot, hb, skulder=0, ut=10):
        """Støpt arm med smal midje: hode til venstre, søyle x0-x1 til høyre."""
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
@m("pfaff-360", NOYT)
def _(s): pf26(s, 1, "360")
@m("pfaff-362", NOYT)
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
@m("husqvarna-20", NOYT)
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
@m("pfaff-230", NOYT)
def _(s):
    c = s.c; s.plate(84, 552, 312, 18); s.hjul(500, 132, 112, c["d"], 26); s.kasse(132, 504, 82, 76, 232, 390, 172, 312, 36, 4, toph=30); s.R(134, 111, 369, 3, "#eef4f9"); s.spiss(256, 82, 30); s.snelle(364, 84); s.C(466, 74, 7, SL)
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

# ---------- andre ----------
@m("bernina-record-730", dict(k="#e4dac2", l="#f0e9d8", d="#c2b697", t="#3b3f2c", b="#e4dac2", s="#9a9075"))
def _(s):
    c = s.c; O = "#6b6f4a"; s.friarm(118, 420, 252, 46, 110, 526, 320, 20, kant=c["s"]); s.R(504, 104, 18, 74, O, 7); s.kasse(118, 506, 80, 78, 200, 392, 156, 320, 22, 2, toph=16, rund=34)
    s.R(246, 74, 84, 9, c["d"], 3); s.R(256, 70, 26, 12, O, 3); s.spiss(312, 78, 14); s.R(158, 84, 6, 60, "#3b3f2c", 2); s.R(124, 150, 34, 4, c["d"]); s.R(168, 170, 9, 22, O, 3)
    s.C(436, 134, 19, SL); s.C(436, 134, 14, O); s.L("M436 146V168", O, 9); s.C(424, 158, 3, "#b5322b"); s.R(452, 196, 16, 40, "#fff", 3, c["s"]); s.R(457, 202, 6, 28, "#3b3f2c"); s.C(480, 226, 9, O); s.C(432, 288, 13, c["d"]); s.C(432, 288, 9, O); s.L("M500 318V352H372", SM, 5); s.naal(152, 200, 248); s.navn(284, 122, "730", 150)
@m("elna-supermatic", dict(k="#5c7f5f", l="#88a688", d="#41604a", t="#f1f5ea", b="#41604a", s=""))
def _(s):
    c = s.c; s.R(92, 326, 448, 20, c["b"], 10); s.R(100, 326, 432, 5, c["l"], 2); s.P("M110 262H400V322H150Q122 318 116 296Z", c["k"]); s.P("M118 300Q124 320 150 322H400V310H156Q130 310 118 300Z", c["d"]); s.R(108, 256, 92, 7, SL, 2)
    s.P("M136 132Q138 88 186 86H440Q506 86 510 156V326H372Q384 290 384 220Q384 158 340 156H246Q222 158 212 186Q200 224 178 226Q146 226 140 190Z", c["k"]); s.L("M186 91H440Q500 92 504 156V316", c["l"], 7); s.L("M248 159H340Q380 162 380 222", c["d"], 6)
    s.P("M136 132Q138 88 186 86H190Q176 140 184 224Q146 228 140 190Z", c["d"]); s.P("M372 86Q380 58 446 66Q470 70 478 96Q440 84 372 86Z", c["l"]); s.R(196, 78, 34, 8, SL, 4); s.C(286, 82, 6, ST)
    s.L("M398 312L452 226L496 316", SL, 6); s.L("M406 316L452 242L486 314", ST, 4); s.naal(170, 226, 258); s.navn(284, 124, "Supermatic", 184, 40)
@m("elna-star", dict(k="#f3eedd", l="#a9cdb4", d="#d5cdb4", t="#2d3a33", b="#f3eedd", s="#9b9680"))
def _(s):
    c = s.c; s.friarm(122, 420, 262, 46, 102, 526, 328, 20, kant=c["s"]); s.R(504, 98, 22, 78, "#f3eedd", 6, c["s"]); s.kasse(122, 506, 80, 88, 196, 396, 160, 328, 16, 0, toph=22, rund=44); s.R(300, 68, 160, 10, SL, 3); s.spiss(430, 70, 12); s.spiss(462, 80, 22)
    s.R(178, 88, 7, 74, "#343b3f", 2); s.C(148, 172, 20, "#fff", c["s"]); s.C(148, 172, 10, ST); s.R(141, 134, 14, 18, SL, 5); s.R(338, 128, 48, 14, "#343b3f", 3); s.C(362, 135, 8, SL); s.C(446, 138, 24, "#fff", c["s"]); s.C(446, 138, 14, ST); s.L("M446 128V148", "#fff", 5); s.R(126, 257, 92, 6, "#343b3f", 1); s.naal(164, 196, 257); s.navn(264, 132, "Star", 130, 42)
def gk(s, navn, topp, gu):
    c = s.c; s.plate(84, 552, 314, 18); s.hjul(500, 134, 100, "#f1ead6" if not gu else c["l"], 28); s.kasse(130, 504, 80, 84, 232, 392, 174, 314, 36, 6, topp=topp, toph=34)
    s.spiss(330, 81, 26); s.spiss(376, 81, 26); s.R(148, 62, 18, 10, ST, 3); s.R(152, 70, 10, 11, SM); s.R(202, 68, 12, 26, SL, 3); s.L("M192 100V206", "#22282a", 5)
    s.spenning(214, 192, 19)
    if gu:
        for i in range(4): s.L(f"M{144+i*9} 124V210", c["d"], 3)
        s.R(232, 122, 160, 46, c["l"], 6); s.R(258, 126, 108, 12, "#fbf7e6", 2); s.L("M312 127V137", "#b5322b", 3); s.C(244, 154, 9, SL); s.C(380, 154, 9, SL); s.C(442, 142, 22, SL); s.C(442, 142, 14, "#fff"); s.navn(312, 153, navn, 90, 26)
        s.R(424, 204, 34, 74, SL, 5); s.R(436, 212, 9, 54, "#22282a", 2); s.C(444, 252, 9, "#fff"); s.C(410, 288, 8, SL)
    else:
        for i in range(4): s.L(f"M140 {134+i*9}H166", c["d"], 4)
        s.R(346, 104, 38, 48, SL, 5); s.R(353, 122, 24, 24, "#22282a", 3); s.C(404, 146, 10, SL); s.R(434, 140, 20, 72, SL, 4); s.R(440, 146, 8, 60, "#22282a", 2); s.L("M444 184L460 190", "#f1ead6", 10); s.R(462, 298, 36, 16, "#f1ead6", 5); s.C(538, 150, 9, SM); s.navn(276, 144, navn, 112, 42)
    s.naal(164, 232, 310)
@m("gritzner-gu", NOYT)
def _(s): gk(s, "GU", "#c6daea", 1)
@m("kayser-ka-s", dict(GRONN, k="#5a8069", l="#86a893", d="#41604f", b="#4d705c"))
def _(s): gk(s, "KA-S", "#eadfc6", 0)
@m("necchi-bu", SVART)
def _(s):
    s.plate(84, 552, 312, 22, GULL); s.R(488, 100, 40, 66, "#33383a", 5); s.R(526, 88, 16, 92, "#1b1d1e", 6); s.R(538, 96, 7, 76, SL, 3); s.klassisk(140, 44, 90, 26, 384, 484, 312, 186, 242, 16, 6); s.C(186, 104, 7, SL); s.spiss(254, 112, 28); s.snelle(396, 104)
    s.R(332, 122, 96, 48, SL, 4); s.R(340, 130, 56, 8, "#22282a", 2); s.C(406, 134, 5, SM); s.R(340, 150, 78, 8, "#22282a", 2); s.C(366, 154, 7, SL); s.R(438, 134, 24, 112, SL, 4); s.R(446, 144, 8, 72, "#22282a", 2); s.C(450, 176, 9, ST); s.C(450, 228, 7, SM); s.C(190, 202, 19, SL); s.C(190, 202, 12, "#f4f1e6"); s.C(190, 202, 5, SM); s.naal(158, 242, 308); s.navn(268, 146, "BU", 100, 44)
@m("adler-30", NOYT)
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

for i, (farge, fn) in A.items():
    t = T(farge); fn(t); t.ut(i)
print(len(A), "tegninger")
