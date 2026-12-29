"""Lager referanser i APA 7-stil av kildedataene.

Ingen referanse skrives for hånd. Feltene hentes fra tittel, utgiver, utgitt, bok og skaffes,
og data/apa.json sier hvilke navn som er personer, leksika, tidsskrifter og nettsteder.
Det som mangler, blir borte etter reglene i APA 7, aldri gjettet. web/app.js setter delene
sammen på det valgte språket.
"""
import re
from urllib.parse import urlparse

MND = "januar februar mars april mai juni juli august september oktober november desember".split()
DATO = re.compile(r"^(?:(\d{1,2})\. (%s) )?(\d{4})$" % "|".join(MND))
CJK = r"[\u3040-\u9fff]"
AVHANDLING = {"doktoravhandling": "phd", "masteroppgave": "master", "bacheloroppgave": "bachelor", "studentoppgave": "student", "avhandling": "avh"}
# Den norske beskrivelsen står der kilden mangler en tittel, eller den ikke er skrevet ned.
BESKRIVELSE = re.compile(r"\b(bruksanvisning(er)?|servicemanual|servicehåndbok|justeringsmanual|vedlikeholdsveiledning|prisliste|oversikt over|tittelen? ikke kontrollert)\b|(-oversikt|, modeller|, historie|, lærebok|, (vår|firmaets egen) historie)$", re.I)
VERK = re.compile(r"^(.+?), ((?:annonse|reklametekst for Singer) )?i (.+?)(?:, bind (\d+))?(?: (\d{4}))?, side (\d+)$")
HALE = re.compile(r"\s*(\((foto|fotografi|blogg|forumtråd|film|arkivguide)\)|, film|, side \d+|, objektside|, reklameblad)$")


def initialer(fornavn):
    """«Jean-Pierre K.» blir «J.-P. K.», og «Claudia Alice de» blir «C. A. de»."""
    return " ".join(o if o.islower() else "-".join(d[0].upper() + "." for d in o.split("-") if d) for o in re.sub(r"\.(?=\S)", ". ", fornavn).split())


def person(navn, r):
    """Etternavn og initialer. Unntakene, som «de la Cruz-Fernández», står i data/apa.json."""
    navn = re.sub(r"\s*\((?=[^)]*[\u3040-\u9fff])[^)]*\)", "", navn).strip()
    m = re.match(r"^[\u3040-\u9fff]+ \((.+)\)$", navn)
    navn = m.group(1) if m else navn
    if navn in r["navneform"]:
        return r["navneform"][navn]
    if " " not in navn:
        return navn
    for_, etter = navn.rsplit(" ", 1)
    return etter + ", " + initialer(for_)


def forfatterlinje(navn):
    if len(navn) > 20:
        return ", ".join(navn[:19]) + ", . . . " + navn[-1]
    return navn[0] if len(navn) == 1 else ", ".join(navn[:-1]) + ", & " + navn[-1]


def delt(tekst, r):
    """Navnene i «A, B og C», eller None når noe av det ikke er en kjent person."""
    navn = [re.sub(r" \(%s+\)$" % CJK, "", x.strip()) for x in re.split(r" og ", tekst) if x.strip()]
    return navn if navn and all(x in r["_personer"] for x in navn) else None


def bokforfattere(tekst):
    return [x.strip() for x in re.split(r", | og ", re.sub(r"\s*\((red\.|utg\.)\)", "", tekst)) if x.strip()]


def vert(url, r):
    d = (urlparse(url).hostname or "")
    d = d[4:] if d.startswith("www.") else d
    while d:
        if d in r["verter"]:
            return r["verter"][d]
        d = d.partition(".")[2]
    return ""


def doi(k):
    d = k.get("skaffes", {}).get("doi", "")
    m = re.match(r"^https?://(?:dx\.)?doi\.org/(10\..+)$", k["url"])
    return d or (m.group(1) if m else "")


def felt(k, r):
    """Delene av referansen, uten ord som må oversettes. Tomme deler er ikke med.

    f forfatter, e redaktør, a dato, t tittel, m visning (i kursiv, p vanlig, b beskrivelse, d dom),
    n nummer i parentes, k type i klamme, ki institusjon, i verket den står i, w verket er et leksikon,
    j tidsskrift, v bind, h hefte, s sider, u utgiver eller nettsted, l lenke, d dato for lesing.
    """
    ut = {"t": HALE.sub("", k["tittel"]), "a": k["utgitt"], "m": "i"}
    verk = VERK.match(k["tittel"])
    fast = r["poster"].get(k["id"], {})
    type_, bok, skaffes = k["ressurstype"], k.get("bok"), k.get("skaffes", {})
    utgiver = k["utgiver"]
    if bok and not bok["forfatter"] and not bok["forlag"]:
        utgiver = ""
    m = re.match(r"^(US) ([\d,]+)[:,] (.+)$", ut["t"])
    if type_ == "patent" and m:
        navn = [x for x in re.split(r" og ", utgiver.split(" for ")[0]) if x in r["_personer"]]
        ut.update(f=forfatterlinje([person(x, r) for x in navn]) if navn else "", t=re.sub(r" \([A-Z]\w+\)$", "", m.group(3)), n="U.S. Patent No. " + m.group(2), a=k["utgitt"][:4], u="U.S. Patent and Trademark Office", l=k["url"])
        return rens(ut, fast)
    if utgiver in r["domstoler"]:
        ut.update(m="d", n=r["domstoler"][utgiver], l=k["url"])
        ut["a"] = ut["a"] or ((re.search(r"(?:^|\D)(\d{4})$", utgiver) or [""])[0])[-4:]
        return rens(ut, fast)

    forfattere, resten = [], []
    if bok:
        forfattere = [person(x, r) if x in r["_personer"] else x for x in bokforfattere(bok["forfatter"])]
        if re.search(r"\((red|utg)\.\)", bok["forfatter"]):
            ut["e"] = 1
        forlag = bok["forlag"]
        # Forlaget sløyfes når det er forfatteren selv.
        if forlag and forlag != "Eget forlag" and forlag != bok["forfatter"].replace(" (utg.)", ""):
            ut["u"] = forlag
        if not forfattere and forlag and forlag in r["grupper_som_forfatter"]:
            forfattere, ut["u"] = [forlag], ""
    else:
        if re.search(r"\((red\.|redaktør)\)", utgiver):
            ut["e"] = 1
        utgiver = re.sub(r"\s*\((red\.|redaktør|blogg|digital utgave|museum-digital|Projekt Runeberg|Project Gutenberg|DIGAR|Google Patents)\)", "", utgiver)
        deler = []
        for bit in re.split(r"[,;] (?![^(]*\))", utgiver):
            m = None if delt(bit, r) else re.match(r"^(.+?) \(([^)]+)\)$", bit)
            inni = m and delt(m.group(2).split(",")[0], r)
            deler += [m.group(1), m.group(2).split(",")[0]] if inni else [bit]
        for bit in deler:
            hvem = delt(bit, r)
            if hvem:
                forfattere += [person(x, r) for x in hvem]
            elif not re.search(r"ikke kontrollert", bit):
                resten.append(bit)
        fordel(ut, resten, forfattere, type_, r)
    if forfattere:
        ut["f"] = forfatterlinje(forfattere)
    if k["tittel"].startswith("[") or k["id"] in r["_beskrivelser"] or BESKRIVELSE.search(k["tittel"]):
        ut["m"], ut["t"] = "b", re.sub(r"^\[(.*)\]$", r"\1", ut["t"])
    elif ut.get("j") or ut.get("i"):
        ut["m"] = "p"
    if verk:
        # «Symaskinen, i Uppfinningarnas bok, bind 6, side 477» og «Modern Singer, annonse i Idun 1888, side 156»
        ut.update(t=verk.group(1), v=verk.group(4) or "", s=verk.group(6), m="p", i="", j="", w="")
        ut["j" if verk.group(5) or verk.group(2) else "i"] = verk.group(3)
        if verk.group(2):
            ut["k"] = "annonse"
        if ut.get("u") == verk.group(3):
            ut["u"] = ""
    if type_ in ("forum_post", "video"):
        ut["k"] = type_
    if not ut["a"] and type_ in ("user_manual", "service_manual"):
        m = re.search(r" \((\d{4})\)$", ut["t"])
        if m:
            ut["a"], ut["t"] = m.group(1), ut["t"][:m.start()]
    # Datoen er ofte føyd til tittelen i dataene. Da står den to ganger.
    m = re.search(r", (\d{1,2}\. \w+ \d{4})$", ut["t"])
    if m and tall(m.group(1)) == k["utgitt"]:
        ut["t"] = ut["t"][:m.start()]
    d = doi(k)
    if d:
        ut["l"] = "https://doi.org/" + d
    elif not bok:
        # En trykt bok får ingen lenke. Lenken i dataene går til en katalog, ikke til boken.
        ut["l"] = k["url"]
        v = vert(k["url"], r)
        if v and not any(v in (ut.get(x) or "") for x in ("f", "u", "i", "j")):
            ut["u"] = (ut["u"] + "; " if ut.get("u") else "") + v
    # Sider som endres uten at den gamle utgaven er lagret på samme lenke, får dato for når de ble lest.
    if ut.get("i") in r["wikier"] and k["lenke_testet"]:
        ut["d"] = k["lenke_testet"]
    return rens(ut, fast)


def tall(tekst):
    m = DATO.match(tekst)
    if not m:
        return ""
    return m.group(3) if not m.group(1) else "%s-%02d-%02d" % (m.group(3), MND.index(m.group(2)) + 1, int(m.group(1)))


def fordel(ut, resten, forfattere, type_, r):
    """Legger det som ikke er personer, på plass som tidsskrift, bok, leksikon, institusjon eller nettsted."""
    igjen, forrige = [], ""
    for bit in resten:
        if tall(bit):
            ut["a"] = ut["a"] or tall(bit)
        elif re.match(r"^(ca\. |trolig )\d{4}", bit):
            ut["a"] = ut["a"] or bit.replace("trolig ", "ca. ").replace("–82", "–1982")
        elif re.match(r"^s\. \d", bit):
            ut["s"] = bit[3:]
        elif re.match(r"^sid(e|en) \d+$", bit):
            ut["s"] = bit.split()[1]
        elif bit.split(" (")[0] in AVHANDLING:
            ut["k"] = AVHANDLING[bit.split(" (")[0]]
        elif re.match(r"^(kapittel \d+ )?(kapittel )?i [A-ZÅÆØ]", bit):
            verk = re.sub(r"^(kapittel \d+ )?(kapittel )?i ", "", bit)
            ut["j" if verk in r["_tidsskrifter"] else "i"] = verk
        else:
            igjen.append(r["offisielle_navn"].get(bit, bit))
    if ut.get("k") and igjen:
        ut["ki"] = igjen.pop(0)
    rest = []
    for bit in igjen:
        m = re.match(r"^(.+?),? (?:nr\. )?(\d+|\d{4}/\d+(?:/\d+)?|15/16) ?(?:\(([^)]+)\))?$", bit)
        navn = m.group(1) if m else bit
        if bit in r["_leksika"]:
            ut["i"], ut["w"] = r["leksika"][bit], 1
        elif bit in r["_tidsskrifter"] or m and (type_ == "forskning" or navn in r["_tidsskrifter"]) and navn not in r["_rapporter"]:
            ut["j"] = navn if m else bit
            if m:
                ut["v"], ut["h"] = m.group(2), m.group(3) or ""
        elif m and navn in r["_rapporter"]:
            ut["n"], ut["u"] = bit, r["rapporter"][navn]
        else:
            rest.append(bit)
    if type_ == "blogg" and rest and not ut.get("j") and rest[0] not in r["_nettsteder"]:
        ut["j"] = rest.pop(0).replace("Bloggen ", "")
    if not forfattere and rest and rest[0] not in r["_nettsteder"] and not ut.get("i"):
        # Når nettstedet er en avis eller et leksikon, er det ikke forfatteren. Da begynner referansen med tittelen.
        if not ut.get("j"):
            forfattere.append(rest.pop(0))
    rest = [x for x in rest if (x in r["_nettsteder"] or x not in r["_utelates"]) and not re.match(r"^(hos|vist hos|etter|via|foto:|omslaget|\d)", x, re.I)]
    if rest and not ut.get("w"):
        ut["u"] = rest[0]


def rens(ut, fast):
    ut.update(fast)
    if ut.get("u") and ut.get("u") == ut.get("f"):
        ut["u"] = ""
    return {a: b for a, b in ut.items() if b not in ("", None)}


def regler(r, kilder):
    """Gjør listene klare for oppslag."""
    r = dict(r)
    for x in ("personer", "beskrivelser", "leksika", "tidsskrifter", "nettsteder", "rapporter", "utelates"):
        r["_" + x] = set(r[x])
    for k in kilder:
        # Forfatterfeltet for bøker har bare personer, med unntak av gruppene i listen.
        for x in bokforfattere(k["bok"]["forfatter"] if k.get("bok") else k.get("skaffes", {}).get("forfatter", "")):
            if x not in r["grupper_som_forfatter"]:
                r["_personer"].add(x)
    return r


def alle(kilder, r):
    r = regler(r, kilder)
    return {k["id"]: felt(k, r) for k in kilder}


def mangler(a):
    """Det som mangler i en referanse: forfatter, år eller tittel."""
    return [n for n, borte in (("forfatter", not a.get("f") and a["m"] != "d"), ("år", not a.get("a")), ("tittel", a["m"] == "b")) if borte]


def feil(r, kilder):
    """Oppslag i data/apa.json som ikke treffer noen kilde."""
    kjente = {k["id"] for k in kilder}
    return [f"data/apa.json: ukjent kilde {i}" for i in list(r["poster"]) + r["beskrivelser"] if i not in kjente]


def kort(k, a):
    """Utelater det siden alt har på kilden, så filen ikke blir større enn nødvendig."""
    return {x: y for x, y in a.items() if not (x == "t" and y == k["tittel"] or x == "l" and y == k["url"])}
