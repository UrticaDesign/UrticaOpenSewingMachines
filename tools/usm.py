#!/usr/bin/env python3
"""Verktøy for UrticaOpenSewingMachines. Bruker bare Python 3.9+ sitt standardbibliotek.

  python3 tools/usm.py kontroller            kontrollerer data mot skjema og prosjektregler
  python3 tools/usm.py redaktor              bygger dist/redaktor.html (privat, med redaktørkø)
  python3 tools/usm.py utkast                bygger docs/index.html (åpent utkast uten avviste kilder og strømråd)
  python3 tools/usm.py offentlig             bygger dist/urtica-opensewingmachines.html (bare godkjent)
  python3 tools/usm.py avgjorelser FIL.json  fører avgjørelser fra redaktørkøen inn i data/kilder.json
  python3 tools/usm.py rettelser FIL.json    fører redaktørens egne tekster inn i dataene og låser dem
  python3 tools/usm.py svar FIL.json         fører inn kontroll og oversettelser av redaktørens tekster
  python3 tools/usm.py notater               skriver ett Markdown-notat per maskin til 40-modeller/
  python3 tools/usm.py nummer                gir nye kilder et fast nummer
  python3 tools/usm.py referanser            lister referanser som mangler forfatter, år eller tittel
  python3 tools/usm.py lenker                tester lenkene (krever nett) og oppdaterer bare lenkestatus
"""
import base64, copy, datetime, hashlib, json, os, re, sys, unicodedata, urllib.error, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import apa

ROT = Path(os.environ.get("USM_ROT", Path(__file__).resolve().parent.parent))
# Hvilke felt som faller bort når opplysningen mangler godkjent kilde.
FELT = {
    "aar": {"aar_fra": None, "aar_til": None, "datering_type": "ukjent", "dato_presisjon": "ukjent", "usikkerhetsintervall": ""},
    "sted": {"lokaliteter": []}, "sting": {"stingtype": []}, "drivverk": {"drivverk": []}, "betjening": {"betjening": []},
    "arm": {"arm": "ukjent"}, "materiale": {"materiale": []}, "griper": {"gripertype": ""},
    "spole": {"spoleplassering": "ukjent", "spolesystem": ""}, "naal": {"naalesystem": ""}, "naalretning": {"naal_flat_side": "ukjent"},
    "tilbehor": {"tilbehor": []}, "plattform": {"konstruksjon_fra": ""},
    "spenning": {"spenning": {"volt": None, "stromtype": "ukjent", "merkeplate": ""}},
}


# Hundretallet i kildenummeret viser typen. Når 100–199 er fullt, fortsetter bruksanvisninger på 1100–1199.
GRUPPE = {"user_manual": 1, "service_manual": 2, "parts_list": 2, "patent": 3, "catalog": 3, "museum": 4, "database": 4, "laerebok": 4,
          "nettside": 5, "blogg": 5, "forum_post": 5, "video": 5, "offentlig_veiledning": 6, "forskning": 7, "bok": 8}
# Sider som består av deler med avsnitt. Et avsnitt vises når alle kildene er godkjent.
TEMASIDER = ("alder", "reparere", "avbetaling", "arbeidstid", "nyemaskiner", "verksteder", "rettssaker", "sammenlign", "singersystemet", "organisering", "nettverk", "personnettverk", "patentkrigen", "ligner", "slekt", "utvikling", "zigzag", "handsom", "casas", "barthelemy-thimonnier", "elias-howe", "isaac-singer", "helen-blanchard", "ramon-casas", "georg-pfaff", "lina-pfaff", "jane-rae", "arthur-macmanus", "philipp-mees", "tavaro", "bernina", "husqvarna", "viking", "vikingforhandleren", "oljekannen", "husqvarna1885", "husqvarnanumrene", "pfaffbyen", "gritznerbyen", "reklame", "design", "minner", "skolen", "krig", "mellomkrig", "monstre", "verden", "andrebehov", "tryggbruk", "syom", "agenten", "bevare", "stjalet", "reddet", "salgogreklame", "innkreverne", "japanusa", "oppfinnelsen", "singerstreiken", "japanskenavn", "servicetekniker", "svart", "alfa", "necchi", "wittenberge", "podolsk", "veritas", "reparasjonskafeer", "kvinnerfabrikk", "systuene", "hjemmesommen", "kjonnogsom", "modellnavnene", "clydebank", "elizabethport", "bridgeport", "newengland", "kayser", "duerkopp", "kochsadler", "haidneu", "phoenixanker", "naumann", "altenburg", "frister", "wertheim", "mundlos", "meisterzuendapp", "janome", "brother", "riccar", "jukitoyota", "jones", "rastgasser", "lucznik", "oliva", "sovjetfabrikker", "bagatcugir", "white", "wanzer", "raymond", "midtvesten", "sigma", "borletti", "helvetia", "mora", "danskefabrikker", "franskefabrikker", "godeco", "usha", "nefertiti", "pinnock", "singeretter1945", "tikkakoski", "minervalada")
# Sider som holdes utenfor det åpne til en fagperson har lest dem og står med navn og dato i data/publisering.json under «fagsjekk».
FAGSJEKK = ("servicetekniker",)


class Feil(Exception):
    pass

SPRAAK = ("no", "da", "sv", "en", "de")


def les(sti):
    return json.loads((ROT / sti).read_text(encoding="utf-8"))


def skriv(sti, tekst):
    p = ROT / sti
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(tekst, encoding="utf-8", newline="\n")


def dumps(o):
    return json.dumps(o, ensure_ascii=False, indent=2) + "\n"


def tegninger():
    """Modelltegningene ligger som én SVG per maskin-id. Tekster og kilder står i data/tegninger.json."""
    t = les("data/tegninger.json")
    for p in sorted((ROT / "data/tegninger").glob("*.svg")):
        t["modeller"].setdefault(p.stem, {})["svg"] = p.read_text(encoding="utf-8")
    return t


def last():
    return {
        "maskiner": [json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROT / "data/maskiner").glob("*.json"))],
        "kilder": les("data/kilder.json"), "sikkerhet": les("data/sikkerhet.json"), "sjekkliste": les("data/sjekkliste.json"),
        "raad": les("data/raad.json"), "ordliste": les("data/ordliste.json"), "merker": les("data/merker.json"), "historie": les("data/historie.json"), "sytips": les("data/sytips.json"), # Siden om trygg bruk kan utelates der koden er åpen, til en fagperson har sjekket den.
        **{s: les(f"data/{s}.json") for s in TEMASIDER if s not in ("tryggbruk", *FAGSJEKK) or (ROT / f"data/{s}.json").exists()}, "tilbehor": les("data/tilbehor.json"), "sommer": les("data/sommer.json"), "steder": les("data/steder.json"), "singer_fabrikker": les("data/singer_fabrikker.json"), "fabrikker": les("data/fabrikker.json"), "virker": les("data/virker.json"),
        "tegninger": tegninger(),
    }


# ---------- kontroll ----------
TYPER = {"string": str, "array": list, "object": dict, "boolean": bool, "null": type(None)}


def har_type(v, t):
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    return isinstance(v, TYPER[t])


def valider(v, s, sti=""):
    """Dekker de delene av JSON Schema som skjemaene her bruker."""
    f = []
    t = s.get("type")
    if t:
        t = t if isinstance(t, list) else [t]
        if not any(har_type(v, x) for x in t):
            return [f"{sti}: feil type, ventet {'/'.join(t)}"]
    if "enum" in s and v not in s["enum"]:
        f.append(f"{sti}: «{v}» er ikke en tillatt verdi")
    if isinstance(v, str) and "pattern" in s and not re.search(s["pattern"], v):
        f.append(f"{sti}: «{v}» har feil format")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if v < s.get("minimum", v) or v > s.get("maximum", v):
            f.append(f"{sti}: {v} er utenfor grensen")
    if isinstance(v, list) and "items" in s:
        for i, x in enumerate(v):
            f += valider(x, s["items"], f"{sti}[{i}]")
    if isinstance(v, dict):
        egenskaper = s.get("properties", {})
        f += [f"{sti}: mangler «{k}»" for k in s.get("required", []) if k not in v]
        for k, x in v.items():
            if k in egenskaper:
                f += valider(x, egenskaper[k], f"{sti}.{k}")
            elif s.get("additionalProperties") is False:
                f.append(f"{sti}: ukjent felt «{k}»")
    return f


def raadliste(raad):
    yield from raad["start"]
    yield from raad["feil"]
    for g in ("olje", "driv"):
        for liste in raad[g].values():
            yield from liste


def kontroller(d):
    feil = []
    ms, ks = les("schema/machine.schema.json"), les("schema/source.schema.json")
    kilder, numre = {}, {}
    for k in d["kilder"]:
        n = "kilde " + str(k.get("id"))
        nr = k.get("nr")
        if isinstance(nr, int):
            if nr in numre:
                feil.append(f"{n}: nummer {nr} er brukt av {numre[nr]}")
            numre[nr] = k.get("id")
            if nr // 100 % 10 != GRUPPE.get(k.get("ressurstype")):
                feil.append(f"{n}: nummer {nr} hører ikke til typen {k.get('ressurstype')}")
        feil += valider(k, ks, n)
        if k.get("id") in kilder:
            feil.append(f"{n}: id finnes to ganger")
        kilder[k.get("id")] = k
        if k.get("status") == "approved":
            if not k.get("kontrollert_av") or not k.get("kontrollert_dato"):
                feil.append(f"{n}: godkjent uten navn og dato")
            if re.search(r"\b(KI|AI|Claude|ChatGPT|GPT|Gemini|Copilot)\b", k.get("kontrollert_av", ""), re.I):
                feil.append(f"{n}: KI kan ikke godkjenne en kilde")
        if k.get("status") == "rejected" and not (k.get("avvist_grunn") and k.get("kontrollert_dato")):
            feil.append(f"{n}: avvist uten årsak og dato")
        if not k.get("url") and not k.get("arkivreferanse"):
            feil.append(f"{n}: mangler både adresse og arkivreferanse")
    ider = {m.get("id") for m in d["maskiner"]}
    if len(ider) != len(d["maskiner"]):
        feil.append("to maskiner har samme id")

    def belegg(b, n):
        for i in b.get("kilder", []):
            if i not in kilder:
                feil.append(f"{n}: ukjent kilde «{i}»")
        if len(set(b.get("kilder", []))) != len(b.get("kilder", [])):
            feil.append(f"{n}: samme kilde står to ganger")
        if b.get("nivaa") != "trenger_kilde" and not b.get("kilder"):
            feil.append(f"{n}: har nivå {b.get('nivaa')} uten kilde")
        if b.get("nivaa") == "bekreftet" and not any(kilder.get(i, {}).get("status") == "approved" for i in b["kilder"]):
            feil.append(f"{n}: bekreftet uten godkjent kilde")

    for m in d["maskiner"]:
        n = "maskin " + str(m.get("id"))
        feil += valider(m, ms, n)
        for k, b in m.get("belegg", {}).items():
            belegg(b, f"{n}.{k}")
        brukt = {i for b in m.get("belegg", {}).values() for i in b.get("kilder", [])}
        for del_, avsnitt in m.get("omtale", {}).items():
            for x in avsnitt:
                belegg(x, f"{n}.omtale.{del_}")
                if not set(x.get("kilder", [])) <= brukt:
                    feil.append(f"{n}.omtale.{del_}: kilden må også stå ved en opplysning")
        for i in m.get("samme_plattform_som", []) + ([m["konstruksjon_fra"]] if m.get("konstruksjon_fra") else []):
            if i not in ider:
                feil.append(f"{n}: viser til ukjent maskin «{i}»")
        if m.get("aar_fra") and m.get("aar_til") and m["aar_fra"] > m["aar_til"]:
            feil.append(f"{n}: aar_fra er etter aar_til")
        if not (ROT / "data/maskiner" / f"{m.get('id')}.json").exists():
            feil.append(f"{n}: filnavnet må være lik id")
    for k in d["kilder"]:
        if k.get("ressurstype") == "forskning" and "tilgang" not in k:
            feil.append(f"kilde {k.get('id')}: forskning må si hvor mye som er lest (tilgang)")
    for merke, x in d["merker"].items():
        for del_ in ("kort", "om", "fabrikk"):
            for y in x[del_]:
                belegg(y, f"merke {merke}.{del_}")
        if x["ikon"] and x["ikon"] not in {m.get("id") for m in d["maskiner"] if m.get("merke") == merke}:
            feil.append(f"merke {merke}: ikon er ikke en av merkets maskiner")
        if merke not in {m.get("merke") for m in d["maskiner"]} and not (x["kort"] and x["mangler"]):
            feil.append(f"merke {merke}: har verken maskiner eller tekst og kjente modeller")
        for y in x["mangler"]:
            if not y.get("modell") or not y.get("kilder") or not set(y["kilder"]) <= set(kilder):
                feil.append(f"merke {merke}: «{y.get('modell')}» mangler navn eller gyldig kilde")
    t = d.get("tegninger", {"modeller": {}, "kortnavn": {}})
    for i in list(t["modeller"]) + list(t["kortnavn"]):
        if i not in ider:
            feil.append(f"tegning {i}: maskinen finnes ikke")
    for i, x in t["modeller"].items():
        if not x.get("svg") or not x.get("navn") or not x.get("form") or (x.get("farge_kjent") and not x.get("farge")):
            feil.append(f"tegning {i}: mangler fil, navn eller kilde for form og farge")
            continue
        try:
            for e in ET.fromstring(x["svg"]).iter():
                if e.tag.split("}")[-1] not in ("svg", "path", "rect", "circle", "ellipse", "text") or any(a.lower().startswith("on") or "href" in a or a == "style" for a in e.attrib):
                    feil.append(f"tegning {i}: har innhold som ikke er tillatt")
        except ET.ParseError:
            feil.append(f"tegning {i}: er ikke gyldig SVG")
    for navn, avsnitt in historiedeler(d["historie"]):
        for i, x in enumerate(avsnitt):
            belegg(x, f"historie {navn} {i + 1}")
            if not x.get("tekst"):
                feil.append(f"historie {navn} {i + 1}: mangler tekst")
    feil += kontroller_tidslinje(d)
    feil += kontroller_steder(d["steder"], kilder)
    feil += kontroller_singer_fabrikker(d, kilder)
    feil += kontroller_fabrikker(d, kilder)
    for x in sytipsliste(d["sytips"]):
        if not x["kilder"] or not set(x["kilder"]) <= set(kilder):
            feil.append(f"sytips «{x['tittel']['no']}»: mangler gyldig kilde")
    for x in virkerliste(d["virker"]):
        if not x["kilder"] or not set(x["kilder"]) <= set(kilder):
            feil.append(f"virker «{(x.get('tittel') or x['tekst'])['no'][:40]}»: mangler gyldig kilde")
    feil += kontroller_stikkord(les("data/stikkord.json"), kilder)
    feil += kontroller_sommer(d, kilder)
    if "nettverk" in d:
        feil += kontroller_nettverk(d["nettverk"], kilder)
    if "personnettverk" in d:
        feil += kontroller_personnettverk(d["personnettverk"], kilder)
    if "slekt" in d:
        feil += kontroller_slekt(d)
    feil += kontroller_fortellinger(d, kilder) + kontroller_personer(d, kilder)
    for side in (s for s in TEMASIDER if s in d):
        for y in [y for x in d[side]["deler"] for y in x["avsnitt"]]:
            if not y["kilder"] or not set(y["kilder"]) <= set(kilder):
                feil.append(f"{side} {y['id']}: mangler gyldig kilde")
            if any(kilder[i].get("bok") and kilder[i]["tilgang"] == "ikke_lest" for i in y["kilder"] if i in kilder):
                feil.append(f"{side} {y['id']}: bygger på en papirbok som ikke er lest")
            if not set(y.get("maskiner", {}).get("ider", [])) <= {m["id"] for m in d["maskiner"]}:
                feil.append(f"{side} {y['id']}: ukjent maskin")
            if "spor" in y:
                feil += kontroller_fargerad(f"{side} {y['id']}", y, next(x for x in d[side]["deler"] if y in x["avsnitt"]))
            for r in y.get("maal", {}).get("rader", []):
                if r["antall"] != int(r["pris"] / r["lonn"] + 0.5):
                    feil.append(f"{side} {y['id']}: antallet stemmer ikke med pris delt på lønn")
    ider = {m["id"] for m in d["maskiner"]}
    for x in [y for z in d["alder"]["deler"] for y in z["avsnitt"]]:
        if not x["kilder"] or not set(x["kilder"]) <= set(kilder):
            feil.append(f"alder {x['id']}: mangler gyldig kilde")
        if x.get("oppslag", x["kilder"][0] if x["kilder"] else "") not in x["kilder"] or x.get("maskin", next(iter(ider))) not in ider:
            feil.append(f"alder {x['id']}: ukjent oppslag eller maskin")
    for x in d["sytips"]["kursboker"]["liste"]:
        if x["kilde"] not in kilder or x["gruppe"] not in d["sytips"]["kursboker"]["grupper"]:
            feil.append(f"kursbok {x['kilde']}: ukjent kilde eller gruppe")
    for i, r in enumerate(raadliste(d["raad"])):
        belegg(r, f"råd {i + 1}")
    return feil


TEMA = {"fabrikk", "arbeid", "teknikk", "strom", "krig", "japan"}


def merke_id(merke):
    """Samme adresse som merkeId i web/app.js."""
    x = "".join(c for c in unicodedata.normalize("NFD", merke.lower().replace("ł", "l")) if not unicodedata.combining(c))
    return "merke-" + re.sub(r"[^a-z0-9]+", "-", x).strip("-")


# Adresser til artikler som er avtalt, men ikke ute. En lenke dit vises som vanlig tekst til siden finnes. Se artikkel-lenker/artikler.md.
PLANLAGTE_ARTIKLER = {"maskin-bernina-117l", "maskin-bernina-531", "maskin-bernina-542", "maskin-bernina-600", "maskin-bernina-610", "maskin-bernina-640", "maskin-bernina-642", "maskin-bernina-644", "maskin-bernina-700", "maskin-bernina-709", "maskin-bernina-717", "maskin-bernina-718", "maskin-bernina-719", "maskin-bernina-727", "maskin-bernina-731", "maskin-bernina-732", "maskin-bernina-740", "maskin-bernina-741", "maskin-bernina-742", "maskin-bernina-800", "maskin-bernina-801", "maskin-bernina-802", "maskin-bernina-803", "maskin-bernina-807", "maskin-bernina-808", "maskin-bernina-809", "maskin-bernina-810", "maskin-bernina-811", "maskin-bernina-812", "maskin-bernina-817", "maskin-bernina-818", "maskin-bernina-819", "maskin-bernina-840", "maskin-bernina-841", "maskin-bernina-842", "maskin-bernina-900", "maskin-bernina-910", "maskin-bernina-930", "maskin-bernina-931", "stuemobel"} | {"omreisende", "syerskene", "stuemobel", "singerkortene", "fortjeneste", "lovgivning", "husqvarnaskolene", "huskvarnabyen", "frihet", "verktoy", "elektrisk", "finland", "levetid", "maskin-singer-family-1858", "behovet", "opplaering", "encyclopedien", "japanfor", "stoppeklokken", "industri", "trikotasje", "tilskjaeringen"}


def tidslinjemaal(d):
    """Stedene i verktøyet en hendelse kan lenke til."""
    return ({"maskin-" + str(m.get("id")) for m in d["maskiner"]} | {merke_id(str(m.get("merke"))) for m in d["maskiner"]}
            | {"historie-" + x["id"] for x in d["historie"]["deler"]} | {s for s in TEMASIDER if s in d})


def uten_valgfrie(l, beholdes):
    """Tar ut avsnitt merket «valgfri» når de ikke skal være med. Mellomtittelen følger med til neste avsnitt i samme del."""
    ut, tittel = [], None
    for x in l:
        if x.get("valgfri") and not beholdes(x):
            tittel = x.get("mellomtittel", tittel)
            continue
        if tittel and "mellomtittel" not in x:
            x = dict(x, mellomtittel=tittel)
        tittel = None
        ut.append(x)
    return ut


def uten_valgfrie_i(f, beholdes):
    """Samme for en hel artikkel eller fortelling: avsnittene, tidsstripen og oppsummeringen."""
    for x in (f, f.get("oppsummering", {})):
        for k in ("avsnitt", "stripe"):
            if k in x:
                x[k] = uten_valgfrie(x[k], beholdes)


def artikkeldeler(f):
    """Alt i en artikkel som må ha godkjente kilder før den vises: avsnitt, tidsstripe, oppsummering og figurer."""
    return f["avsnitt"] + f["stripe"] + f.get("oppsummering", {}).get("avsnitt", []) + [x["figur"] for x in f["avsnitt"] if "figur" in x]


def artikkelsum(f):
    """Sjekksum av artikkelens tekst uten oppsummeringen. Endrer teksten seg, må noen lese oppsummeringen på nytt og sette ny sum."""
    return hashlib.sha256(json.dumps([[x["tekst"]["no"], x.get("figur", {}).get("rader")] for x in f["avsnitt"]], ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def kontroller_fortellinger(d, kilder):
    """Hver fortelling må ha gyldige kilder på alt, lenker til steder som finnes, og de samme lenkene på alle språk."""
    feil, maal = [], tidslinjemaal(d) | PLANLAGTE_ARTIKLER | {"virker"} | set(FAGSJEKK)
    for side in (s for s in TEMASIDER if s in d and "fortelling" in d[s]):
        f = d[side]["fortelling"]
        for a in [f["aar"]] + [x["aar"] for x in f["stripe"]]:
            if not re.fullmatch(r"\d{4}(–\d{4})?", a) or a[:4] > a[-4:]:
                feil.append(f"fortelling {side}: årstallet {a} må være ÅÅÅÅ eller ÅÅÅÅ–ÅÅÅÅ")
        for i, x in enumerate(artikkeldeler(f)):
            if not x["kilder"] or not set(x["kilder"]) <= set(kilder):
                feil.append(f"fortelling {side} {i + 1}: mangler gyldig kilde")
        if "oppsummering" in f and f["oppsummering"]["sjekksum"] != artikkelsum(f):
            feil.append(f"fortelling {side}: artikkelen er endret etter at oppsummeringen ble lest. Les den på nytt, og sett sjekksum til {artikkelsum(f)}")
        for i, x in enumerate(f["avsnitt"] + f.get("oppsummering", {}).get("avsnitt", [])):
            lenker = {s: re.findall(r"\[\[([^|\]]+)\|[^\]]+\]\]", v) for s, v in x["tekst"].items()}
            if any(v != lenker["no"] for v in lenker.values()) or not set(lenker["no"]) <= maal:
                feil.append(f"fortelling {side} {i + 1}: ukjent lenke, eller ulike lenker på språkene")
        for x in f["veier"]:
            if x["slag"] not in ("samtidig", "for", "etter") or x["til"] not in maal:
                feil.append(f"fortelling {side}: ukjent vei videre til {x['til']}")
    for m in [m for m in d["maskiner"] if "artikkel" in m] + [{"id": f"merke {k}", "artikkel": x["artikkel"]} for k, x in d["merker"].items() if "artikkel" in x]:
        a, n = m["artikkel"], f"artikkel {m.get('id')}"
        if not a["avsnitt"] or not a["avsnitt"][0]["kilder"]:
            feil.append(f"{n}: må begynne med et avsnitt med kilde")
        for i, x in enumerate(a["avsnitt"]):
            if not set(x["kilder"]) <= set(kilder) or len(set(x["kilder"])) != len(x["kilder"]):
                feil.append(f"{n} {i + 1}: ukjent kilde, eller samme kilde to ganger")
            lenker = {s: re.findall(r"\[\[([^|\]]+)\|[^\]]+\]\]", v) for s, v in x["tekst"].items()}
            if any(v != lenker["no"] for v in lenker.values()) or not set(lenker["no"]) <= maal:
                feil.append(f"{n} {i + 1}: ukjent lenke, eller ulike lenker på språkene")
        for x in a["veier"]:
            if x["til"] not in maal:
                feil.append(f"{n}: ukjent vei videre til {x['til']}")
    return feil


def kontroller_personer(d, kilder):
    """Personsidene: bilder med kilde og alternativ tekst, og de samme lenkene på alle språk."""
    feil = []
    for side in (s for s in TEMASIDER if d.get(s, {}).get("person")):
        for y in [y for x in d[side]["deler"] for y in x["avsnitt"]]:
            l = [re.findall(r"\[\[([^|\]]+)\|", y["tekst"][s]) for s in SPRAAK]
            if any(x != l[0] for x in l) or any(not x.startswith("https://") and x not in TEMASIDER and x not in PLANLAGTE_ARTIKLER for x in l[0]):
                feil.append(f"{side} {y['id']}: ukjent lenke, eller ulike lenker på språkene")
    for x in bildesteder(d):
        b = x["bilde"]
        if not b["kilder"] or not set(b["kilder"]) <= set(kilder) or not b["alt"]["no"] or not re.fullmatch(r"(privat/)?[a-z0-9-]+\.(png|jpg)", b["fil"]):
            feil.append(f"bilde {b['fil']}: mangler gyldig kilde, alternativ tekst eller filnavn")
        elif b["aapen"] and (b["fil"].startswith("privat/") or not (ROT / "data/bilder" / b["fil"]).exists()):
            feil.append(f"bilde {b['fil']}: et åpent bilde må ligge i data/bilder")
    return feil


def kontroller_slekt(d):
    """Strekene må gå mellom kjente maskiner som har en plass i familien."""
    feil, maskiner = [], {m["id"] for m in d["maskiner"]}
    for f in d["slekt"]["deler"]:
        for y in f["avsnitt"]:
            if y["type"] not in ("bygg", "utgave", "etter", "del") or not y["par"] or not {i for p in y["par"] for i in p} <= maskiner & set(f["plass"]):
                feil.append(f"slekt {y['id']}: ukjent type, eller en maskin som ikke finnes i familien")
    return feil


def kontroller_personnettverk(n, kilder):
    """Hver kontakt må gå mellom kjente personer i samme gruppe, og ligge innenfor leveårene til begge."""
    feil, personer = [], {p["id"]: p for p in n["personer"]}
    for p in n["personer"]:
        if "liv" in p and (not p["liv"]["kilder"] or not set(p["liv"]["kilder"]) <= set(kilder)):
            feil.append(f"person {p['id']}: leveårene mangler gyldig kilde")
    for d, y in [(d, y) for d in n["deler"] for y in d["avsnitt"]]:
        ider = {i for p in y["par"] for i in p}
        if y["type"] not in ("arbeid", "penger", "avtale", "familie", "strid") or not ider <= set(personer) & set(d["plass"]) & set(d.get("smal", d["plass"])):
            feil.append(f"personnettverk {y['id']}: ukjent type eller person")
            continue
        liv = [personer[i].get("liv", {}) for i in ider]
        if y["til"] < y["aar"] or any(y["aar"] < (x.get("fodt") or 0) or y["til"] > (x.get("dod") or 9999) for x in liv):
            feil.append(f"personnettverk {y['id']}: årene er i feil rekkefølge eller utenfor leveårene")
    return feil


def kontroller_nettverk(n, kilder):
    """Forbindelsene må gå mellom kjente firmaer, og årene til produsentene må stå i rekkefølge og ha gyldige kilder."""
    feil, firmaer = [], {f["id"] for f in n["firmaer"]}
    for y in [y for x in n["deler"] for y in x["avsnitt"] if "par" in y]:
        if y["type"] not in ("kjop", "patent", "bygd", "folk") or not {i for p in y["par"] for i in p} | set(y.get("inn", [])) <= firmaer:
            feil.append(f"nettverk {y['id']}: ukjent type eller firma")
        if y.get("slutt", y["aar"]) < y["aar"]:
            feil.append(f"nettverk {y['id']}: slutter før den begynner")
    for b in n.get("tidsbilder", []):
        if b["fra"] > b["til"] or not set(b["kilder"]) <= set(kilder) or any(not b["tekst"].get(s) for s in SPRAAK):
            feil.append(f"nettverk {b['id']}: tidsbildet har feil år, ukjent kilde eller mangler et språk")
    sett = set()
    for p in n["produsenter"]:
        fra, til, sen = p["sy"][0] or p.get("kjent"), p["sy"][1], p.get("sen", {})
        ender = [a for a in (til, p.get("sist"), sen.get("til"), sen.get("sist")) if isinstance(a, int)]
        if p["id"] in sett or not fra or not (ender or til == "naa") or any(a < fra for a in ender) or p.get("firma", [fra])[0] > fra:
            feil.append(f"produsent {p['id']}: id brukt to ganger, eller årene mangler eller står i feil rekkefølge")
        if not p["kilder"] or not set(p["kilder"]) | set(sen.get("kilder", [])) <= set(kilder):
            feil.append(f"produsent {p['id']}: mangler gyldig kilde")
        sett.add(p["id"])
    return feil


def kontroller_fargerad(n, y, del_):
    """En rad på fargetidslinjen må høre til et kjent spor, ha farger som passer til mønsteret, og år i rekkefølge innenfor aksen."""
    feil, a = [], del_["akse"]
    if y["spor"] not in {s["id"] for s in del_["spor"]}:
        feil.append(f"{n}: ukjent spor «{y['spor']}»")
    antall = {"hel": (1,), "todelt": (2,), "enten": (2, 3)}.get(y["monster"], ())
    if len(y["farger"]) not in antall or not all(re.fullmatch(r"#[0-9a-f]{6}", f) for f in y["farger"]):
        feil.append(f"{n}: fargene passer ikke til mønsteret")
    aar = [v for p in y["perioder"] for v in (p["fra"], p["til"])]
    if not aar or aar != sorted(aar) or aar[0] < a["fra"] or aar[-1] > a["til"]:
        feil.append(f"{n}: årene er ikke i rekkefølge eller utenfor aksen")
    if not all(y["tekst"].get(s) for s in SPRAAK):
        feil.append(f"{n}: fargen mangler navn på et språk")
    return feil


def kontroller_tidslinje(d):
    feil, maal, merker = [], tidslinjemaal(d), {m.get("merke") for m in d["maskiner"]}
    for x in d["historie"]["tidslinje"]:
        n = f"tidslinje {x['aar']} «{x['tekst']['no'][:40]}»"
        if not re.fullmatch(r"\d{4}", x["aar"]):
            feil.append(f"{n}: året må være fire sifre")
        if x["til"] not in maal:
            feil.append(f"{n}: lenker til ukjent sted «{x['til']}»")
        if not x["tema"] or not set(x["tema"]) <= TEMA or not set(x["merker"]) <= merker:
            feil.append(f"{n}: ukjent tema eller merke")
    for x in d["historie"]["deler"]:
        for i, a in enumerate(x["avsnitt"]):
            feil += [f"historie {x['id']} {i + 1}: lenker til ukjent sted «{r}»" for r in a.get("til", []) if r not in maal]
    return feil


def kontroller_steder(s, kilder):
    """Hvert sted på kartet må ha navn, gyldig posisjon og bare kilder som finnes. Er alle kildene tatt ut, står stedet igjen for historien og modellene."""
    feil, sett = [], set()
    if not re.fullmatch(r"[Mlz0-9 -]+", s["kart"]["land"]):
        feil.append("steder: kartet har ugyldige tegn")
    for p in s["steder"]:
        if p["id"] in sett or not re.fullmatch(r"[a-z0-9-]+", p["id"]):
            feil.append(f"sted {p['id']}: id-en er ugyldig eller brukt to ganger")
        sett.add(p["id"])
        if p["type"] not in ("by", "region", "land") or not (-57 <= p["lat"] <= 80 and -180 <= p["lon"] <= 180):
            feil.append(f"sted {p['id']}: ugyldig type eller posisjon")
        ukjent = [i for i in p["kilder"] if i not in kilder]
        if ukjent:
            feil.append(f"sted {p['id']}: ukjent kilde {', '.join(ukjent)}")
    return feil


def kontroller_fabrikker(d, kilder):
    """Hvert årstall må ha kilder og komme i rekkefølge. Er sluttåret ukjent, står «til» tomt (null), og «sist» er de siste årene vi vet at fabrikken laget symaskiner."""
    feil, sett, steder = [], set(), {p["id"] for p in d["steder"]["steder"]}
    for p in d["fabrikker"]:
        n = f"fabrikk {p['id']}"
        if p["id"] in sett or not re.fullmatch(r"[a-z0-9-]+", p["id"]) or p["sted"] not in steder:
            feil.append(f"{n}: id-en er ugyldig eller brukt to ganger, eller stedet finnes ikke")
        sett.add(p["id"])
        aar = [p["fra"]] + p["sist"] + ([p["til"]] if p["til"] else [])
        if any(x["slag"] not in ("", "ca", "senest", "tiaar") or not isinstance(x["aar"], int) for x in aar) or [x["aar"] for x in aar] != sorted(x["aar"] for x in aar):
            feil.append(f"{n}: årene er ugyldige eller står i feil rekkefølge")
        for x in aar + p["avsnitt"]:
            if not x["kilder"] or not set(x["kilder"]) <= set(kilder):
                feil.append(f"{n}: mangler gyldig kilde")
    return feil


def kontroller_singer_fabrikker(d, kilder):
    """Hver fabrikk må ha kjent type, gyldig posisjon, år i rekkefølge og kilder som finnes. Mangler åpningsår eller sluttår, står feltet tomt (null), og «sist» er det siste året vi har funnet."""
    feil, sett, steder = [], set(), {p["id"] for p in d["steder"]["steder"]}
    for p in d["singer_fabrikker"]:
        n = f"Singer-fabrikk {p['id']}"
        if p["id"] in sett or not re.fullmatch(r"[a-z0-9-]+", p["id"]):
            feil.append(f"{n}: id-en er ugyldig eller brukt to ganger")
        sett.add(p["id"])
        if p["type"] not in ("egen", "samarbeid", "tapt") or ("tapt" in p) != (p["type"] == "tapt"):
            feil.append(f"{n}: ukjent type, eller tapsår som ikke passer til typen")
        if not (-57 <= p["lat"] <= 80 and -180 <= p["lon"] <= 180) or p["sted"] not in steder:
            feil.append(f"{n}: ugyldig posisjon eller ukjent sted")
        aar = [x for x in (p["fra"], p.get("tapt"), p["til"]) if x is not None]
        if aar != sorted(aar) or not isinstance(p["sist"], int) or p["sist"] < 1945 or (p["til"] is not None and p["sist"] != p["til"]):
            feil.append(f"{n}: årene henger ikke sammen")
        for y in p["avsnitt"]:
            ukjent = [i for i in y["kilder"] if i not in kilder]
            if ukjent or not y["kilder"] or not y["tekst"]:
                feil.append(f"{n}: mangler tekst eller gyldig kilde {', '.join(ukjent)}")
    return feil


def kontroller_sommer(d, kilder):
    """Sidene om tilbehør og sømmer: gyldige kilder, lenker som finnes, og tegninger uten kode."""
    feil, t, s = [], d["tilbehor"], d["sommer"]
    alle = [("tilbehor", y) for x in t["deler"] for y in x["avsnitt"]] + [("sommer", y) for x in s["grupper"] for y in x["sommer"]]
    alle += [(side, y) for side in TEMASIDER if side in d for x in d[side]["deler"] for y in x["avsnitt"] if "figur" in y or "lenker" in y]
    maal = {(a, y["id"]) for a, y in alle} | {("ordliste", x["id"]) for x in d["ordliste"]} | {("maskin", m.get("id")) for m in d["maskiner"]}
    for side, y in alle:
        n = f"{side} {y['id']}"
        if not y["kilder"] or not set(y["kilder"]) <= set(kilder):
            feil.append(f"{n}: mangler gyldig kilde")
        feil += [f"{n}: lenker til ukjent sted {x['side']}-{x['id']}" for x in y["lenker"] if x["side"] not in ("sytips", "virker", *TEMASIDER) and (x["side"], x["id"]) not in maal]
        if "figur" in y:
            for e in ET.fromstring(y["figur"]).iter():
                if e.tag.split("}")[-1] not in ("svg", "g", "path", "rect", "circle", "ellipse", "line", "text") or any(a.lower().startswith("on") or "href" in a or a == "style" for a in e.attrib):
                    feil.append(f"{n}: tegningen har innhold som ikke er tillatt")
    for b, x in [(b, x) for b in (t["litteratur"], d["monstre"]["litteratur"], d["syom"]["litteratur"]) for x in b["liste"]]:
        if x["kilde"] not in kilder or x["gruppe"] not in b["grupper"]:
            feil.append(f"litteratur {x['kilde']}: ukjent kilde eller gruppe")
    return feil


def sytipsliste(s):
    """Alle tips og øvelser på sytipssiden."""
    return [y for x in s["deler"] for y in x["avsnitt"]] + s["ovelser"]["liste"]


def virkerliste(v):
    """Alle steg, avsnitt og typer på siden «Slik virker symaskinen»."""
    return v["steg"] + [y for x in v["deler"] for y in x["avsnitt"] + x.get("typer", [])]


def historiedeler(h):
    """Tidslinjen og hver del av historiesiden, som (navn, avsnitt)."""
    return [("tidslinje", h["tidslinje"])] + [(x["id"], x["avsnitt"]) for x in h["deler"]]


def mangler_sprak(x, sti=""):
    """Finner tekster som ikke står på alle fem språk."""
    if isinstance(x, dict) and "no" in x and "en" in x:
        fylt = [bool(x.get(k)) for k in SPRAAK]
        return [f"{sti}: teksten mangler på et av språkene"] if any(fylt) and not all(fylt) else []
    deler = x.items() if isinstance(x, dict) else enumerate(x) if isinstance(x, list) else ()
    return [f for k, v in deler for f in mangler_sprak(v, f"{sti}/{k}")]


def kontroller_innsending(i):
    """Skjemaadressen må være https, og ingen e-postadresse får stå i filen."""
    feil, tekst = [], json.dumps(i, ensure_ascii=False)
    if re.search(r"[^\s\"]@[^\s\"]|mailto:", tekst, re.I):
        feil.append("innsending: filen inneholder en e-postadresse")
    for sprak, url in i["skjema"].items():
        if url and not re.match(r"https://[^\s/?#]+/", url):
            feil.append(f"innsending: skjemaadressen for {sprak} må begynne med https://")
    if any(i["skjema"].values()) and not all(i["leverandor"].get(k) for k in SPRAAK):
        feil.append("innsending: leverandor må si hvem som lagrer innsendingene før skjemaet åpnes")
    typer = set(i["typer"])
    for f in i["felt"] + i["samtykke"]:
        if not set(f["naar"]) <= typer or not all(f["tekst"].get(k) for k in SPRAAK):
            feil.append(f"innsending: feltet {f['id']} mangler tekst eller har ukjent type")
        if "filer" in f and not set(f["filer"]["typer"]) <= {"jpg", "jpeg", "png", "heic", "pdf"}:
            feil.append(f"innsending: feltet {f['id']} tillater en filtype som ikke er godkjent")
    return feil


def kontroller_salg(s, maskiner):
    """Søkelenkene må være https og ha plass til søkeordet."""
    feil, ider = [], {x["id"] for x in s["land"]}
    for x in s["land"]:
        for y in x["steder"]:
            if not re.fullmatch(r"https://[a-z0-9.-]+/[^\s{}]*\{q\}[^\s{}]*", y["url"]) or y["mellomrom"] not in ("+", "-", "%20"):
                feil.append(f"salg: søkelenken til {y['navn']} ({x['id']}) er ugyldig")
    if set(s["forst"]) != set(SPRAAK) or not all(set(v) <= ider for v in s["forst"].values()):
        feil.append("salg: «forst» må ha gyldige land for alle språk")
    feil += [f"salg: ukjent maskin «{i}»" for i in s["sok"] if i not in {m.get("id") for m in maskiner}]
    return feil


def kontroller_grupper(grupper, maskiner):
    """Lenker til grupper: https, kjent merke og maskin, og ingen medlemstall eller navn på personer."""
    feil, merker, ider = [], {m.get("merke") for m in maskiner}, {m.get("id") for m in maskiner}
    lov = {"id", "navn", "url", "plattform", "spraak", "merker", "maskiner", "status", "innmelding", "om"}
    for g in grupper:
        if not re.match(r"https://[^\s/]+/", g["url"]) or set(g) - lov or g["status"] not in ("aapnet", "innlogging", "ikke_aapnet") or g["innmelding"] not in ("", "soknad", "aapen"):
            feil.append(f"grupper: {g['id']} har ugyldig lenke, status eller felt")
        feil += [f"grupper: {g['id']} viser til ukjent «{x}»" for x in g["merker"] + g["maskiner"] if x not in merker | ider]
    return feil


def kontroller_museer(m):
    """Museumslenkene må være https, søkene må ha plass til søkeordet, og vi sier fra om søket er prøvd."""
    feil = []
    for x in m["sok"]:
        if not re.fullmatch(r"https://[a-z0-9.-]+/[^\s{}]*\{q\}[^\s{}]*", x["url"]) or x["mellomrom"] not in ("+", "%20") or x["status"] not in ("provd", "ikke_provd"):
            feil.append(f"museer: søket hos {x['navn']} er ugyldig")
    feil += [f"museer: lenken til {x['navn']} er ugyldig" for x in m["besok"] + m["samling"] + m["teknikk"] + m["arbeid"] if not re.match(r"https?://[^\s/]+/", x["url"])]
    return feil


def kontroller_aviser(a):
    """Avislenkene må være https, og hvert arkiv må ha søkeord på sitt eget språk og et kjent svar på om det er åpent."""
    feil = []
    for x in a["sok"]:
        if not re.fullmatch(r"https://[a-z0-9.-]+/[^\s{}]*\{q\}[^\s{}]*", x["url"]) or x["mellomrom"] not in ("+", "%20") or x["status"] not in ("provd", "ikke_provd") or x["adgang"] not in ("fri", "delvis", "konto", "ukjent"):
            feil.append(f"aviser: søket hos {x['navn']} er ugyldig")
        feil += [f"aviser: temaet {t['id']} mangler søkeord på {x['sprak']}" for t in a["tema"] if not t["ord"].get(x["sprak"])]
    return feil


# ---------- stikkord ----------
AAR = r"(1[789]\d\d)(?![\d.]\d|\d|-tallet| (?:ansatte|arbeidere|sting|(?:sy)?maskiner|kroner|patenter|gjenstander|kvinner|kilder|mark|pund|dollar|personer|andre)\b)"


def stikkordtekst(k):
    """Tittel og omtale på norsk. Setninger som bare sier hva som mangler eller ikke er lest, er tatt bort."""
    s = k.get("sammendrag") or {}
    tekst = [k["hva_kilden_skrev"]["no"]] + [x["no"] for x in s.get("avsnitt", [])] + ([s["tittel"]["no"]] if s else [])
    setninger = [x for t in tekst for x in re.split(r"(?<=[.!?]) (?=[A-ZÆØÅ])", t)
                 if not re.search(r"\bKI\b|\b(ikke|ingen|bare|uten)\b[^.]*\b(nevnt|oppgi\w*|lest|omtal\w*|gjennomgått|undersøkt|sagt|sier|leses|vises)\b|mangler\b|Lenken |Siden er ", x)]
    return k["tittel"] + ". " + " ".join(setninger)


def aarstiaar(tekst):
    """Tiårene fra 1790 til 1979 som er nevnt, også tiårene mellom to årstall i «1940–1952» og «fra 1940 til 1952»."""
    ut = {int(a) // 10 * 10 for a in re.findall(r"(?<![\d.,:-])" + AAR, tekst) if 1790 <= int(a) < 1980}
    for a, b in re.findall(r"(?<![\d.,:-])(1[789]\d\d)(?:-årene)?(?:[–-]| (?:til|to|og til)(?: omtrent)? )(\d{4}|\d{2})(?!\d)", tekst):
        b = int(b) if len(b) == 4 else int(a[:2] + b)
        if 1790 <= int(a) <= b <= 2030:
            ut |= {n for n in range(int(a) // 10 * 10, min(b, 1979) + 1, 10)}
    return sorted(ut)


def stikkord(d):
    """Setter stikkord på hver kilde ut fra reglene i data/stikkord.json. Alt regnes ut på nytt ved hver bygging, så nye kilder kommer med av seg selv.

    Returnerer (grupper med navn til visning, {kilde-id: [stikkord-id]}).
    """
    r, ui = les("data/stikkord.json"), les("web/ui.json")
    plass = {"no": 0, "en": 1, "da": 2, "sv": 3, "de": 4}
    likt = lambda n: {s: n for s in SPRAAK}
    fra_ui = lambda k: {s: ui[k][plass[s]] for s in SPRAAK}
    treff = {k["id"]: set() for k in d["kilder"]}
    tekst = {k["id"]: stikkordtekst(k) for k in d["kilder"]}
    navn = {g: {} for g in ("merke", "land", "sted", "tid", "type", "spraak")}

    def sett(gruppe, id_, visning, kilder):
        navn[gruppe][f"{gruppe}-{id_}"] = visning
        for i in kilder:
            if i in treff:
                treff[i].add(f"{gruppe}-{id_}")

    # Merker: navnet i tittel eller omtale, eller kilden er brukt om høyst tre merker.
    brukt = {}
    for m in d["maskiner"]:
        for i in {i for b in m["belegg"].values() for i in b["kilder"]}:
            brukt.setdefault(i, set()).add(m["merke"])
    for x, m in d["merker"].items():
        for i in {i for del_ in ("kort", "om", "fabrikk") for y in m[del_] for i in y["kilder"]}:
            brukt.setdefault(i, set()).add(x)
    merker = {x: r["merkeregler"].get(x, re.escape(x)) for x in sorted({*d["merker"], *(m["merke"] for m in d["maskiner"])} - {"Flere merker", "Anker-Phoenix"})}
    merker.update({x["navn"]: x.get("finn", re.escape(x["navn"])) for x in r["merker"]})
    for x, regel in merker.items():
        finn = re.compile(rf"(?<!\w)(?:{regel})(?:s?(?!\w)|(?<=\W))")
        sett("merke", merke_id(x)[6:], likt(x), {i for i, t in tekst.items() if finn.search(t)} | {i for i, m in brukt.items() if x in m and len(m) <= 3})

    # Steder fra kartet, og landene de ligger i. Er landet ukjent, står stedet bare som sted.
    land = {x["navn"]["no"]: {"navn": x["navn"], "kilder": {i for i, t in tekst.items() if re.search(rf"(?<!\w)(?:{x['finn']})s?(?!\w)", t)}} for x in r["land"]}
    for p in d["steder"]["steder"]:
        kilder = set(p["kilder"]) | {i for i, t in tekst.items() if p["type"] == "by" and any(re.search(rf"(?<!\w){re.escape(o)}s?(?!\w)", t) for o in p["ord"])}
        if p["type"] != "land":
            sett("sted", p["id"], p["navn"], kilder)
        l = p["land"] or (p["navn"] if p["type"] == "land" else None)
        if l:
            n = r["slaa_sammen"].get(l["no"], l["no"])
            land.setdefault(n, {"navn": l, "kilder": set()})["kilder"] |= kilder
    for n, x in land.items():
        sett("land", merke_id(n)[6:], x["navn"], x["kilder"])

    for i, t in tekst.items():
        for a in aarstiaar(t):
            sett("tid", a, {s: v.replace("{n}", str(a)) for s, v in fra_ui("tl_tiaar").items()}, [i])
    for k in d["kilder"]:
        sett("type", k["ressurstype"], fra_ui("ty_" + k["ressurstype"]), [k["id"]])
        for s in k["originalsprak"].split(", "):
            sett("spraak", s, fra_ui("spr_" + s), [k["id"]])

    grupper = []
    for g in r["grupper"]:
        for o in g["ord"]:
            finn = re.compile(o["finn"])
            for i, t in tekst.items():
                if any(not re.search(r"\b(ikke|ingen|uten|aldri|verken)( \w+)?( \w+)? $", t[:x.start()].lower()) for x in finn.finditer(t.lower())):
                    treff[i].add(o["id"])
        grupper.append({"id": g["id"], "tittel": g["tittel"], "ord": [{"id": o["id"], "navn": o["navn"]} for o in g["ord"]]})
    for i, l in r["legg_til"].items():
        treff.get(i, set()).update(l)
    for i, l in r["fjern"].items():
        treff.get(i, set()).difference_update(l)
    grupper = [{"id": g, "tittel": fra_ui("sg_" + g), "ord": [{"id": i, "navn": n} for i, n in navn[g].items()]} for g in ("merke",)] + grupper + [
        {"id": g, "tittel": fra_ui("sg_" + g), "ord": [{"id": i, "navn": n} for i, n in sorted(navn[g].items())]} for g in ("land", "sted", "tid", "type", "spraak")]
    i_bruk = set().union(*treff.values()) if treff else set()
    for g in grupper:
        g["ord"] = [o for o in g["ord"] if o["id"] in i_bruk]
    rekkefolge = {o["id"]: n for n, o in enumerate(o for g in grupper for o in g["ord"])}
    return [g for g in grupper if g["ord"]], {i: sorted(l, key=rekkefolge.get) for i, l in treff.items()}


def uten_emneord(d):
    """Kilder som bare har stikkord for merke, sted, tid, type eller språk. De trenger en ny regel eller en linje i «legg_til»."""
    emner = {o["id"] for g in les("data/stikkord.json")["grupper"] for o in g["ord"]}
    return [i for i, l in stikkord(d)[1].items() if not emner & set(l)]


def kontroller_stikkord(r, kilder):
    feil, sett_ = [], set()
    for g in r["grupper"]:
        for o in g["ord"]:
            if o["id"] in sett_ or not re.fullmatch(r"[a-z0-9]+", o["id"]):
                feil.append(f"stikkord {o['id']}: id-en er ugyldig eller brukt to ganger")
            sett_.add(o["id"])
            try:
                re.compile(o["finn"])
            except re.error as e:
                feil.append(f"stikkord {o['id']}: ugyldig regel ({e})")
    for felt in ("legg_til", "fjern"):
        for i, l in r[felt].items():
            ukjent = [x for x in l if x not in sett_ and "-" not in x]
            if ukjent:
                feil.append(f"stikkord {felt} {i}: ukjent stikkord {', '.join(ukjent)}")
    return feil


# ---------- redaktørens egne tekster ----------
# Det redaktøren skriver med blyanten, går foran alt annet. data/egne_tekster.json er låsen: kontrollen stopper
# bygget når en låst tekst er endret eller borte. Bare kommandoen «rettelser» skal endre en låst tekst.
EGNE = "data/egne_tekster.json"
EGNEFELT = ("tekst", "kjennetegn", "ingress", "forklaring", "tittel", "problem", "forbehold", "merknad", "videre", "videre_tekst")
EGNESIDER = ("historie", "merker", "sytips", *[s for s in TEMASIDER if s != "tryggbruk"], "tilbehor", "sommer", "singer_fabrikker", "fabrikker", "virker", "ordliste")


def egne_tekster():
    return les(EGNE) if (ROT / EGNE).exists() else []


def er_tekst(x):
    return isinstance(x, dict) and all(isinstance(x.get(k), str) for k in SPRAAK)


def tekststeder(d):
    """Alle steder redaktøren kan endre, som {id: (sted, felt, fil)}. Id-en bygger på den norske teksten der den står i dag."""
    ut = {}

    def gaa(x, rot, fil):
        if isinstance(x, list):
            for y in x:
                gaa(y, rot, fil)
        elif isinstance(x, dict):
            felt = [f for f in EGNEFELT if er_tekst(x.get(f))]
            if felt:
                i = grunn = hashlib.sha1(f"{rot}|{x[felt[0]]['no']}".encode("utf-8")).hexdigest()[:10]
                n = 1
                while i in ut:
                    n += 1
                    i = f"{grunn}-{n}"
                ut[i] = (x, felt, fil)
            for k, y in x.items():
                if k not in felt:
                    gaa(y, f"{rot}:{k}" if fil == "data/merker.json" or ":" in rot else rot, fil)

    for m in d["maskiner"]:
        gaa(m, "maskin:" + m["id"], f"data/maskiner/{m['id']}.json")
    for s in EGNESIDER:
        if s in d:
            gaa(d[s], s, f"data/{s}.json")
    return ut


def egne_steder(d, egne):
    """Som tekststeder, men med den faste id-en for tekster redaktøren har endret."""
    fast = {e["naa"]: e["rid"] for e in egne}
    return {fast.get(i, i): (i, *v) for i, v in tekststeder(d).items()}


def kontroller_egne(d):
    egne = egne_tekster()
    steder, feil = egne_steder(d, egne) if egne else {}, []
    for e in egne:
        n = f"{EGNE}: låst tekst {e['rid']} ({e['spraak']})"
        if e["rid"] not in steder:
            feil.append(f"{n} er endret eller borte. Redaktøren har skrevet den, og den skal stå: «{next(iter(e['tekst'].values()))[:80]}»")
            continue
        x = steder[e["rid"]][1]
        feil += [f"{n}: «{f}» er endret. Redaktøren har skrevet den, og den skal stå: «{v[:80]}»" for f, v in e["tekst"].items() if x.get(f, {}).get(e["spraak"]) != v]
    return feil


def kan_vises(e):
    """Åpne utgaver får teksten når den er kontrollert mot kildene eller redaktøren har valgt, og når den er oversatt."""
    klar = e.get("aapen") or e.get("kontroll", {}).get("status") in ("stemmer", "uten") or e.get("valg") in ("behold", "egen", "begrunnet")
    return bool(klar and (e["spraak"] != "no" or e.get("aapen") or e.get("oversatt") == e["ttid"]))


def med_foer(x, e, laast):
    for f, foer in e["foer_alle"].items():
        for s in SPRAAK if e["spraak"] == "no" else (e["spraak"],):
            if s == e["spraak"] or s not in laast:
                x[f][s] = foer[s]


def uten_ventende(d):
    """Returnerer en kopi der egne tekster som ikke er klare, er byttet med den forrige teksten."""
    d, egne = copy.deepcopy(d), egne_tekster()
    steder = egne_steder(d, egne) if egne else {}
    for e in egne:
        x = steder[e["rid"]][1]
        if not kan_vises(e):
            med_foer(x, e, {y["spraak"] for y in egne if y["rid"] == e["rid"]})
        else:
            if e.get("valg") == "egen":
                x["egen"] = True
            for s, v in e.get("grunn", {}).items():
                if s == e["spraak"] or s not in x.get("egen_grunn", {}):
                    x.setdefault("egen_grunn", {})[s] = v
    return d


def bytt_tekster(sti, ny):
    """Skriver bare de tekstene som er endret, så resten av filen står som før."""
    raa = (ROT / sti).read_text("utf-8")

    def ulike(a, b, vei=()):
        if isinstance(a, dict):
            return [x for k in a for x in ulike(a[k], b[k], (*vei, k))]
        if isinstance(a, list):
            return [x for i in range(len(a)) for x in ulike(a[i], b[i], (*vei, i))]
        return [(vei, a, b)] if a != b else []

    for vei, a, b in ulike(json.loads(raa), ny):
        fasit, sted = json.loads(raa), None
        x = fasit
        for k in vei[:-1]:
            x = x[k]
        x[vei[-1]] = b
        gammel, neste, fra = json.dumps(a, ensure_ascii=False), json.dumps(b, ensure_ascii=False), 0
        while (fra := raa.find(gammel, fra)) >= 0:
            forsok = raa[:fra] + neste + raa[fra + len(gammel):]
            if json.loads(forsok) == fasit:
                sted = forsok
                break
            fra += 1
        raa = sted or dumps(fasit)
    skriv(sti, raa)


def lagre_egne(d, egne, filer):
    # Id-en følger teksten slik den er nå.
    naa = {id(x): i for i, (x, _, _) in tekststeder(d).items()}
    for e in egne:
        e["naa"] = naa[id(e.pop("_x"))]
    for fil in sorted(filer):
        navn = Path(fil).stem
        bytt_tekster(fil, next(m for m in d["maskiner"] if m["id"] == navn) if "/maskiner/" in fil else d[navn])
    skriv(EGNE, dumps(sorted(egne, key=lambda e: (e["rid"], e["spraak"]))))
    krev_gyldig(last())


def rettelser(fil):
    """Fører inn det redaktøren har skrevet, fra databasen. Redaktørens tekst går alltid foran."""
    inn = json.loads(Path(fil).read_text("utf-8"))
    if inn.get("type") != "usm-tekster" or not isinstance(inn.get("tekster"), list):
        raise Feil("Dette er ikke en fil med redaktørens tekster.")
    d, egne, filer, n = last(), egne_tekster(), set(), 0
    krev_gyldig(d)
    steder = egne_steder(d, egne)
    for e in egne:
        if e["rid"] in steder:
            e["_x"] = steder[e["rid"]][1]
    mangler = []
    for a in inn["tekster"]:
        e = next((e for e in egne if (e["rid"], e["spraak"]) == (a["rid"], a["spraak"])), None)
        if a["spraak"] not in SPRAAK or (a.get("angret") and not e):
            continue
        if e and e.get("bestilt") and e["ttid"] > a.get("tid", a["ttid"]):
            continue  # endringen redaktøren ba om, er nyere enn det som ble skrevet på siden
        if a["rid"] not in steder or any(f not in steder[a["rid"]][2] for f in a["tekst"]):
            mangler.append(f"{a['rid']} ({a['spraak']}): «{next(iter(a['tekst'].values()))[:80]}»")
            continue
        _, x, _, sti = steder[a["rid"]]
        laast = {y["spraak"] for y in egne if y["rid"] == a["rid"]}
        if a.get("angret"):
            med_foer(x, e, laast)
            egne.remove(e)
        else:
            if any(not str(v).strip() for v in a["tekst"].values()):
                raise Feil(f"{a['rid']}: tom tekst.")
            if not e:
                e = {"rid": a["rid"], "spraak": a["spraak"], "foer_alle": {}, "_x": x}
                egne.append(e)
            for f, v in a["tekst"].items():
                e["foer_alle"].setdefault(f, dict(x[f]))
                x[f][a["spraak"]] = v
            if e.get("ttid") != a["ttid"]:
                e.pop("kontroll", None)
            # Begrunnelsen følger bare med når redaktøren har valgt å vise den.
            grunn = str(a.get("begrunnelse") or "").strip() if a.get("begrunnelse_vis") is True else ""
            if not grunn:
                e.pop("grunn", None)
            elif e.get("grunn", {}).get(a["spraak"]) != grunn:
                e["grunn"] = {a["spraak"]: grunn}
            e.pop("bestilt", None)
            e.update(tekst=a["tekst"], ttid=a["ttid"], dato=a.get("dato", ""), valg=a.get("valg", ""), ny_kilde=a.get("ny_kilde", ""))
        filer.add(sti)
        n += 1
    if mangler:
        raise Feil("Fant ikke stedet for disse tekstene. De må føres inn for hånd, ikke hoppes over:\n  " + "\n  ".join(mangler))
    lagre_egne(d, egne, filer)
    vent = [e for e in egne if not kan_vises(e)]
    print(f"Førte inn {n} av redaktørens tekster. {len(vent)} venter på kontroll, oversettelse eller valg.")
    for e in vent:
        print(f"  {e['rid']} {e['spraak']} ttid={e['ttid']}")


def bestilt(fil):
    """Fører inn en endring redaktøren selv har bedt om i en låst tekst. Bare det nevnte bytte gjøres, og låsen følger med."""
    d, egne, filer = last(), egne_tekster(), set()
    steder = egne_steder(d, egne)
    for e in egne:
        e["_x"] = steder[e["rid"]][1]
    for a in json.loads(Path(fil).read_text("utf-8")):
        e = next((e for e in egne if (e["rid"], e["spraak"]) == (a["rid"], a["spraak"])), None)
        if not e or a["ttid"] <= e["ttid"]:
            raise Feil(f"{a['rid']} ({a['spraak']}): teksten finnes ikke, eller redaktøren har skrevet noe nyere.")
        for s, gammel, ny in [(s, *x) for s, l in a["bytt"].items() for x in l]:
            treff = [f for f in e["tekst"] if e["_x"][f][s].count(gammel) == 1]
            if len(treff) != 1:
                raise Feil(f"{a['rid']} ({s}): fant ikke «{gammel}» nøyaktig én gang.")
            e["_x"][treff[0]][s] = e["_x"][treff[0]][s].replace(gammel, ny)
            for y in egne:
                if (y["rid"], y["spraak"]) == (e["rid"], s):
                    y["tekst"][treff[0]] = e["_x"][treff[0]][s]
        e.update(ttid=a["ttid"], oversatt=a["ttid"], kontroll=a["kontroll"], bestilt=True)
        filer.add(steder[e["rid"]][3])
    lagre_egne(d, egne, filer)
    print("Førte inn endringene redaktøren ba om.")


def svar(fil):
    """Fører inn kontroll mot kildene og oversettelser av redaktørens tekster. Rører aldri en låst tekst."""
    d, egne, filer = last(), egne_tekster(), set()
    steder = egne_steder(d, egne)
    for e in egne:
        e["_x"] = steder[e["rid"]][1]
    for a in json.loads(Path(fil).read_text("utf-8")):
        e = next((e for e in egne if (e["rid"], e["spraak"], e["ttid"]) == (a["rid"], a["spraak"], a["ttid"])), None)
        if not e:
            raise Feil(f"{a['rid']} ({a['spraak']}): teksten er endret siden den ble lest, eller finnes ikke.")
        if "kontroll" in a:
            if a["kontroll"].get("status") not in ("stemmer", "mangler", "motsier", "uten", "ulest"):
                raise Feil(f"{a['rid']}: ukjent status.")
            e["kontroll"] = a["kontroll"]
        if "grunn" in a and e.get("grunn"):
            e["grunn"] = {**{s: v for s, v in a["grunn"].items() if s in SPRAAK}, e["spraak"]: e["grunn"][e["spraak"]]}
        if "oversatt" in a:
            laast = {y["spraak"] for y in egne if y["rid"] == e["rid"]}
            for f in e["tekst"]:
                for s in SPRAAK:
                    if s not in laast:
                        e["_x"][f][s] = a["oversatt"][f][s]
            e["oversatt"] = e["ttid"]
            filer.add(steder[e["rid"]][3])
    lagre_egne(d, egne, filer)
    print("Førte inn svarene.")


def krev_gyldig(d):
    salg, grupper, museer = les("data/salg.json"), les("data/grupper.json"), les("data/museer.json")
    aviser = les("data/aviser.json")
    feil = kontroller_grupper(grupper, d["maskiner"]) + mangler_sprak(grupper, "grupper") + kontroller(d) + mangler_sprak(d) + mangler_sprak(salg, "salg") + kontroller_salg(salg, d["maskiner"]) + kontroller_innsending(les("data/innsending.json")) + mangler_sprak(museer, "museer") + kontroller_museer(museer) + mangler_sprak({"tema": [x["navn"] for x in aviser["tema"]], "sok": aviser["sok"]}, "aviser") + kontroller_aviser(aviser)
    feil += kontroller_egne(d)
    if feil:
        raise Feil("Data har feil:\n  " + "\n  ".join(feil))


# ---------- bygging ----------
def bare_godkjent(d):
    """Returnerer en kopi der alt uten godkjent kilde er fjernet."""
    d = copy.deepcopy(d)
    merk_avslaatte(d)
    i_listen = {k["id"] for k in d["kilder"] if k["status"] == "approved"}
    god = i_listen - roede()  # kilder med rødt lys står i kildelisten, men brukes ikke i tekstene

    def silt(b):
        alle = b["kilder"]
        b["kilder"] = [i for i in alle if i in god]
        if not b["kilder"]:
            return False
        if len(b["kilder"]) != len(alle):
            b.pop("merknad", None)  # merknadene kan bygge på en kilde som ikke er godkjent
            b.pop("kildemerknad", None)
        return True

    ut = []
    for m in d["maskiner"]:
        antall = len(m["belegg"])
        m["belegg"] = {k: b for k, b in m["belegg"].items() if silt(b)}
        if not m["belegg"]:
            continue
        for k, tom in FELT.items():
            if k not in m["belegg"]:
                m.update(copy.deepcopy(tom))
        if len(m["belegg"]) != antall:
            m.update(kjennetegn={"no": "", "da": "", "sv": "", "en": "", "de": ""}, undermerker=[], samme_plattform_som=[])
        m["omtale"] = {k: [x for x in v if set(x["kilder"]) <= god] for k, v in m["omtale"].items()}
        if "artikkel" in m:
            uten_valgfrie_i(m["artikkel"], lambda x: set(x["kilder"]) <= god)
            for x in m["artikkel"]["avsnitt"]:
                if "bilde" in x and not set(x["bilde"]["kilder"]) <= god:
                    del x["bilde"]
        # En artikkel er hel eller borte. Bare avsnitt merket «valgfri» kan mangle.
        if "artikkel" in m and not (m["artikkel"]["avsnitt"] and all(set(x["kilder"]) <= god for x in m["artikkel"]["avsnitt"])):
            del m["artikkel"]
        for x in maskinavsnitt(m):
            if "bilde" in x and not set(x["bilde"]["kilder"]) <= god:
                del x["bilde"]
        m["produksjonstall"] = [x for x in m["produksjonstall"] if set(x["kilder"]) & god]
        m["prisutvikling"] = [x for x in m["prisutvikling"] if set(x["kilder"]) & god]
        ut.append(m)
    d["maskiner"] = ut
    igjen = {m["id"] for m in ut}
    if "tegninger" in d:
        d["tegninger"] = {k: {i: x for i, x in v.items() if i in igjen} for k, v in d["tegninger"].items()}
    for m in ut:
        m["samme_plattform_som"] = [i for i in m["samme_plattform_som"] if i in igjen]
        m["konstruksjon_fra"] = m["konstruksjon_fra"] if m["konstruksjon_fra"] in igjen else ""
    for x in d["merker"].values():
        for del_ in ("kort", "om", "fabrikk"):
            x[del_] = [y for y in x[del_] if set(y["kilder"]) <= god]
        if "artikkel" in x and not all(set(y["kilder"]) <= god for y in x["artikkel"]["avsnitt"]):
            del x["artikkel"]
        for y in x["mangler"]:
            y["kilder"] = [i for i in y["kilder"] if i in god]
        x["mangler"] = [y for y in x["mangler"] if y["kilder"]]
    hist = d["historie"]
    hist["tidslinje"] = [x for x in hist["tidslinje"] if set(x["kilder"]) <= god]
    for x in hist["deler"]:
        x["avsnitt"] = [y for y in x["avsnitt"] if set(y["kilder"]) <= god]
    hist["deler"] = [x for x in hist["deler"] if x["avsnitt"]]
    for p in d["steder"]["steder"]:
        p["kilder"] = [i for i in p["kilder"] if i in god]
    # Første avsnitt bærer årstallene. Uten det vises ikke fabrikken.
    d["singer_fabrikker"] = [x for x in d["singer_fabrikker"] if x["avsnitt"] and set(x["avsnitt"][0]["kilder"]) <= god]
    for x in d["singer_fabrikker"]:
        x["avsnitt"] = [y for y in x["avsnitt"] if set(y["kilder"]) <= god]
    # En fabrikk uten godkjent startår vises ikke. Andre år uten godkjent kilde tas ut.
    d["fabrikker"] = [x for x in d["fabrikker"] if set(x["fra"]["kilder"]) <= god]
    for x in d["fabrikker"]:
        x["til"] = x["til"] if x["til"] and set(x["til"]["kilder"]) <= god else None
        for del_ in ("sist", "avsnitt"):
            x[del_] = [y for y in x[del_] if set(y["kilder"]) <= god]
    if "tryggbruk" in d and not trygg_bruk_sjekket():
        d = uten_trygg_bruk(d)
    d = uten_usjekkede(d)
    for side in (s for s in TEMASIDER if s in d):
        for x in d[side]["deler"]:
            x["avsnitt"] = [y for y in x["avsnitt"] if set(y["kilder"]) <= god]
        d[side]["deler"] = [x for x in d[side]["deler"] if x["avsnitt"]]
        for x in [d[side]] + [y for z in d[side]["deler"] for y in z["avsnitt"]]:
            if "bilde" in x and not set(x["bilde"]["kilder"]) <= god:
                del x["bilde"]
        # Et bilde i en artikkel kan mangle uten at artikkelen blir borte.
        for x in d[side].get("fortelling", {}).get("avsnitt", []):
            if "bilde" in x and not set(x["bilde"]["kilder"]) <= god:
                del x["bilde"]
        # Avsnitt merket «valgfri» kan mangle. Resten av fortellingen er hel eller borte.
        f = d[side].get("fortelling")
        if f:
            uten_valgfrie_i(f, lambda x: set(x["kilder"]) <= god)
        if f and not (f["avsnitt"] and all(set(y["kilder"]) <= god for y in artikkeldeler(f))):
            del d[side]["fortelling"]
    if "nettverk" in d:
        n = d["nettverk"]
        n["venter"] = sum(not set(p["kilder"]) <= god for p in n["produsenter"])
        n["tidsbilder"] = [b for b in n["tidsbilder"] if set(b["kilder"]) <= god]
        n["produsenter"] = [{k: v for k, v in p.items() if k != "sen" or set(v["kilder"]) <= god} for p in n["produsenter"] if set(p["kilder"]) <= god]
        brukt = {i for x in n["deler"] for y in x["avsnitt"] for p in y.get("par", []) for i in p}
        n["firmaer"] = [f for f in n["firmaer"] if f["id"] in brukt]
    if "personnettverk" in d:
        # Leveår uten godkjent kilde fjernes. En person blir bare med når noe om vedkommende er godkjent.
        n = d["personnettverk"]
        for p in n["personer"]:
            if "liv" in p and not set(p["liv"]["kilder"]) <= god:
                del p["liv"]
        brukt = {i for x in n["deler"] for y in x["avsnitt"] for p in y["par"] for i in p}
        n["personer"] = [p for p in n["personer"] if p["id"] in brukt or "liv" in p]
        for x in n["deler"]:
            for k in ("plass", "smal"):
                if k in x:
                    x[k] = {i: v for i, v in x[k].items() if i in brukt}
    for x in d["tilbehor"]["deler"]:
        x["avsnitt"] = [y for y in x["avsnitt"] if set(y["kilder"]) <= god]
    for side in ("tilbehor", "monstre", "syom"):
        d[side]["litteratur"]["liste"] = [y for y in d[side]["litteratur"]["liste"] if y["kilde"] in god]
    for x in d["sommer"]["grupper"]:
        x["sommer"] = [y for y in x["sommer"] if set(y["kilder"]) <= god]
    s = d["sytips"]
    for x in s["deler"]:
        x["avsnitt"] = [y for y in x["avsnitt"] if set(y["kilder"]) <= god]
    s["deler"] = [x for x in s["deler"] if x["avsnitt"]]
    for x in sytipsliste(s):
        if "bilde" in x and not set(x["bilde"]["kilder"]) <= god:
            del x["bilde"]
    s["ovelser"]["liste"] = [y for y in s["ovelser"]["liste"] if set(y["kilder"]) <= god]
    s["kursboker"]["liste"] = [y for y in s["kursboker"]["liste"] if y["kilde"] in god]
    v = d["virker"]
    if not all(set(x["kilder"]) <= god for x in v["steg"]):
        v["steg"] = []  # stinget vises bare når hele rekken er godkjent
    for x in v["deler"]:
        x["avsnitt"] = [y for y in x["avsnitt"] if set(y["kilder"]) <= god]
        if "typer" in x:
            x["typer"] = [y for y in x["typer"] if set(y["kilder"]) <= god]
    v["deler"] = [x for x in v["deler"] if x["avsnitt"]]
    r = d["raad"]
    r["start"] = [x for x in r["start"] if silt(x)]
    r["feil"] = [x for x in r["feil"] if silt(x)]
    for g in ("olje", "driv"):
        r[g] = {k: [x for x in v if silt(x)] for k, v in r[g].items()}
    d["kilder"] = [k for k in d["kilder"] if k["id"] in i_listen]
    for k in d["kilder"]:
        for felt in ("avvist_grunn", "registrert_av", "registrert_dato"):
            k.pop(felt, None)
    return d


def trygg_bruk_sjekket():
    x = les("data/publisering.json").get("trygg_bruk_sjekket", {})
    return bool(x.get("ok") and x.get("navn") and x.get("dato"))


def uten_usjekkede(d):
    """Returnerer en kopi uten sidene i FAGSJEKK som ingen fagperson har skrevet under på. Kildene deres brukes av andre sider og blir stående."""
    x = les("data/publisering.json").get("fagsjekk", {})
    bort = [s for s in FAGSJEKK if s in d and not all(x.get(s, {}).get(k) for k in ("ok", "navn", "dato"))]
    return {k: v for k, v in d.items() if k not in bort}


def uten_trygg_bruk(d):
    """Returnerer en kopi uten siden om trygg bruk og uten kildene som bare den bruker."""
    d = copy.deepcopy(d)
    side = d.pop("tryggbruk", {"deler": []})
    resten = json.dumps({k: v for k, v in d.items() if k not in ("kilder", "steder")}, ensure_ascii=False)
    bort = {i for x in side["deler"] for y in x["avsnitt"] for i in y["kilder"] if f'"{i}"' not in resten}
    d["kilder"] = [k for k in d["kilder"] if k["id"] not in bort]
    for p in d["steder"]["steder"]:
        p["kilder"] = [i for i in p["kilder"] if i not in bort]
    return d


def uten_stromraad(d):
    """Returnerer en kopi uten rådene om strøm, til en fagperson har godkjent dem. Bare en henvisning til fagperson står igjen."""
    d, u = copy.deepcopy(d), les("web/utkast.json")
    d["sikkerhet"] = {"stoppregel": u["stoppregel"], "ansvar": u["ansvar"], "asbest": d["sikkerhet"]["asbest"]}
    d["sjekkliste"] = {"sporsmal": [], "grader": []}
    for m in d["maskiner"]:
        m["belegg"].pop("spenning", None)
        m.update(copy.deepcopy(FELT["spenning"]))
    # Avsnitt i artiklene med råd om strøm er merket «strom» og «valgfri».
    for f in [m["artikkel"] for m in d["maskiner"] if "artikkel" in m] + [d[s]["fortelling"] for s in TEMASIDER if "fortelling" in d.get(s, {})]:
        uten_valgfrie_i(f, lambda x: not x.get("strom"))
    return d


def maskinavsnitt(m):
    """Alle avsnittene på en symaskinside, både i omtalen og i artikkelen."""
    return [x for v in m["omtale"].values() for x in v] + m.get("artikkel", {}).get("avsnitt", [])


def bildesteder(d):
    """Alt på personsidene og i artiklene som har et bilde."""
    return ([x for m in d["maskiner"] for x in maskinavsnitt(m) if "bilde" in x]
            + [x for v in d["merker"].values() for x in v.get("artikkel", {}).get("avsnitt", []) if "bilde" in x]
            + [x for s in TEMASIDER if d.get(s, {}).get("person") for x in [d[s]] + [y for z in d[s]["deler"] for y in z["avsnitt"]] if "bilde" in x]
            + [x for s in TEMASIDER for x in d.get(s, {}).get("fortelling", {}).get("avsnitt", []) if "bilde" in x]
            + [x for x in sytipsliste(d["sytips"]) if "bilde" in x])


def med_bilder(d, utgave):
    """Legger bildefilene inn i siden. Bilder som ikke er avklart for åpen utgave (aapen: false), vises bare for redaktøren."""
    d = copy.deepcopy(d)
    for x in bildesteder(d):
        b, fil = x["bilde"], ROT / "data/bilder" / x["bilde"]["fil"]
        if utgave != "redaktor" and not b["aapen"] or not fil.exists():
            del x["bilde"]
            continue
        b["data"] = ("data:image/png;base64," if fil.suffix == ".png" else "data:image/jpeg;base64,") + base64.b64encode(fil.read_bytes()).decode()
        del b["fil"], b["aapen"]
    return d


AV_GRUNN = "Slått av"  # kilden er godkjent, men redaktøren har slått den av


def roede():
    """Kildene med rødt lys for faktafeil. De blir stående i kildelisten, men ingen tekst kan bygge på dem."""
    f = ROT / "data/kildeomtaler.json"
    return {i for i, x in les("data/kildeomtaler.json")["vurderinger"].items() if x["lys"] == "rod"} if f.exists() else set()


def merk_avslaatte(d):
    """Avsnitt som bygger på en kilde redaktøren har slått av, eller som har rødt lys, blir valgfrie. Da forsvinner bare de, ikke hele artikkelen."""
    av = {k["id"] for k in d["kilder"] if k["status"] == "on_hold" and k.get("avvist_grunn") == AV_GRUNN} | (roede() & {k["id"] for k in d["kilder"]})
    if not av:
        return
    for f in [m["artikkel"] for m in d["maskiner"] if "artikkel" in m] + [d[s]["fortelling"] for s in TEMASIDER if "fortelling" in d.get(s, {})]:
        for x in f["avsnitt"] + f.get("stripe", []) + f.get("oppsummering", {}).get("avsnitt", []):
            if set(x["kilder"]) & av:
                x["valgfri"] = True
            if "figur" in x and set(x["figur"]["kilder"]) & av:
                del x["figur"]
    for m in d.get("merker", {}).values():
        if "artikkel" in m:
            m["artikkel"]["avsnitt"] = [x for x in m["artikkel"]["avsnitt"] if not set(x["kilder"]) & av]


def kildeomtaler(d):
    """Oppsummeringene og trafikklysene, bare for kildene som er med i utgaven."""
    if not (ROT / "data/kildeomtaler.json").exists():
        return {"resymeer": {}, "vurderinger": {}}
    ids = {k["id"] for k in d["kilder"]}
    return {n: {i: x for i, x in l.items() if i in ids} for n, l in les("data/kildeomtaler.json").items()}


def kontroller_omtaler(o, kilder):
    feil = [f"kildeomtaler {i}: ukjent kilde" for l in o.values() for i in l if i not in kilder]
    for i, x in o["resymeer"].items():
        if any(not x["tekst"].get(s) for s in SPRAAK) or not (x["ord_kilde"] is None or type(x["ord_kilde"]) is int and x["ord_kilde"] > 0):
            feil.append(f"oppsummering {i}: mangler et språk, eller ordtallet er feil")
        elif len(x["tekst"]["no"].split()) > 180:
            feil.append(f"oppsummering {i}: mer enn 180 ord")
    for i, x in o["vurderinger"].items():
        if x["lys"] not in ("gronn", "gul", "rod") or any(not x["kommentar"].get(s) for s in SPRAAK):
            feil.append(f"vurdering {i}: ukjent farge, eller kommentaren mangler et språk")
    return feil


def lesning(d):
    """Hvor mye KI har lest av hver kilde: [prosent eller None, bekreftet, nummeret på kommentaren]. Bare kildene som er med i utgaven."""
    if not (ROT / "data/lesning.json").exists():
        return None
    l = les("data/lesning.json")
    ut, brukt = {k["id"]: l["kilder"][k["id"]] for k in d["kilder"] if k["id"] in l["kilder"]}, {}
    for x in ut.values():
        x[2] = brukt.setdefault(x[2], len(brukt))
    return {"kommentarer": [l["kommentarer"][i] for i in brukt], "kilder": ut}


def kontroller_lesning(l, kilder):
    """Andelen er et helt tall fra 0 til 100, eller mangler når den ikke er kjent. Alle har en kommentar på fem språk."""
    feil = [f"lesning {i}: ukjent kilde, andel eller kommentar" for i, (p, b, n) in l["kilder"].items()
            if i not in kilder or p is not None and not (type(p) is int and 0 <= p <= 100) or b not in (0, 1) or b and p is None or not 0 <= n < len(l["kommentarer"])]
    return feil + [f"lesning: kommentar {n} mangler et språk" for n, x in enumerate(l["kommentarer"]) if any(not x.get(s) for s in SPRAAK)]


def omregning(d):
    """Omregnede priser for tekstene som er med i utgaven. Tekster og kilder som er tatt ut av den, blir ikke med herfra heller."""
    if not (ROT / "data/omregning.json").exists():
        return None
    ids, biter, ko = {k["id"] for k in d["kilder"]}, set(), [v for k, v in d.items() if k != "kilder"]
    while ko:
        x = ko.pop()
        if isinstance(x, str):
            biter.update(re.split(r"\[\[[^\]]+\]\]", x))
        elif isinstance(x, (dict, list)):
            ko.extend(x.values() if isinstance(x, dict) else x)
    ut = {s: {t: [x for x in l if set(x[2]) <= ids] for t, l in tekster.items() if t in biter} for s, tekster in les("data/omregning.json").items()}
    return {s: {t: l for t, l in tekster.items() if l} for s, tekster in ut.items()}


def html(d, utgave, csp=True):
    d = med_bilder(d, utgave)
    # Logoen ligger i den private bildemappen og er bare med i den private utgaven.
    logo = ROT / "data/bilder/privat/urtica-design-logo.png"
    if utgave == "redaktor" and logo.exists():
        d["logo"] = "data:image/png;base64," + base64.b64encode(logo.read_bytes()).decode()
    ikon = {n: f"data:{t};base64," + base64.b64encode((ROT / "web/ikon" / n).read_bytes()).decode() for n, t in (("ikon.svg", "image/svg+xml"), ("ikon-192.png", "image/png"), ("apple-touch-icon.png", "image/png"))}
    d["ikon"] = ikon["ikon.svg"]
    # Nettutgaven har ikonet for hjemskjermen som egen fil ved siden av siden, for ikke alle nettlesere tar det fra selve siden.
    hjem = "apple-touch-icon.png" if utgave == "utkast" else ikon["apple-touch-icon.png"]
    lenker = f'<link rel="icon" type="image/png" sizes="192x192" href="{ikon["ikon-192.png"]}">\n<link rel="icon" type="image/svg+xml" sizes="any" href="{ikon["ikon.svg"]}">\n<link rel="apple-touch-icon" href="{hjem}">'
    mal, css, js = (ROT / "web/mal.html").read_text("utf-8"), (ROT / "web/stil.css").read_text("utf-8"), (ROT / "web/app.js").read_text("utf-8")
    ui = les("web/ui.json")
    if utgave == "redaktor":  # bare redaktøren får blyanten
        d, egne = copy.deepcopy(d), egne_tekster()
        for i, v in egne_steder(d, egne).items():
            v[1]["rid"] = i
        if (ROT / "data/logg.json").exists():  # bare her, så loggen aldri kan komme med i en åpen utgave
            d["logg"] = les("data/logg.json")
        if (ROT / "data/slettet.json").exists():
            d["slettet"] = les("data/slettet.json")
        d["egne"] = [{"rid": e["rid"], "spraak": e["spraak"], "ttid": e["ttid"], "kontroll": e.get("kontroll"), **({"bestilt": e["tekst"]} if e.get("bestilt") else {}), "foer": {f: x[e["spraak"]] for f, x in e.get("foer_alle", {}).items()}} for e in egne]
    else:
        ui = {k: v for k, v in ui.items() if not re.match(r"(bl_(?!egen$)|lg_|slettet$|mine$|mineord$|gf_|kl_|app_privat$|forst$|til_forst$)", k)}
    if utgave == "utkast":
        ui.update(les("web/utkast.json")["ui"])
        ui = {k: v for k, v in ui.items() if not re.match(r"(stopp_|trygg|r_|har_motor|salg_trygg|m_trygg)", k)}
    d = dict(d, ui=ui, ord=les("web/ord.json"), lesning=lesning(d), kildeomtaler=kildeomtaler(d), salg=les("data/salg.json"), grupper=les("data/grupper.json"), begreper=les("data/begreper.json"), museer=les("data/museer.json"), aviser=les("data/aviser.json"), innsending=les("data/innsending.json"), omregning=omregning(d), utgave=utgave, bygd=datetime.date.today().isoformat(), versjon=(ROT / "VERSION").read_text().strip(),
             kontakt=les("data/publisering.json")["kontaktadresse"])
    grupper, per = stikkord(d)
    ref = apa.alle(d["kilder"], les("data/apa.json"))
    d.update(stikkord=grupper, kilder=[dict(k, stikkord=per[k["id"]], apa=apa.kort(k, ref[k["id"]])) for k in d["kilder"]])
    # «<» kodes, så tekst i dataene aldri kan avslutte script-elementet.
    data = json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    sha = lambda s: "'sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode() + "'"
    egen = " 'self'" if utgave == "utkast" else ""
    regel = f"default-src 'none'; script-src {sha(js)}; style-src {sha(css)}; img-src data:{egen}; base-uri 'none'; form-action 'none'"
    meta = f'<meta http-equiv="Content-Security-Policy" content="{regel}">' if csp else ""
    ut = {"IKON": lenker, "CSP": meta, "CSS": css, "JS": js, "DATA": data}
    return re.sub(r"\{\{(IKON|CSP|CSS|JS|DATA)\}\}", lambda m: ut[m.group(1)], mal)


def kontroller_omregning(o, kilder):
    """Parentesene med omregnede priser: plassen må være inne i teksten, og alle kildene må finnes."""
    f = []
    for s, tekster in o.items():
        for tekst, l in tekster.items():
            steder = [x[0] for x in l]
            if steder != sorted(set(steder)) or not all(0 < x <= len(tekst) for x in steder):
                f.append(f"omregning {s}: feil plass i «{tekst[:40]}»")
            if not all(re.fullmatch(r" \(.*\b2025\)", x[1]) and x[2] and set(x[2]) <= kilder for x in l):
                f.append(f"omregning {s}: feil parentes eller ukjent kilde i «{tekst[:40]}»")
    return f


def mangler_i_oversiktene(d):
    """Steder og personer som står i artiklene, men mangler på kartet eller på «Personene over tid».
    Landet står alltid ved stedet første gang det nevnes, så «Randers i Danmark» er nok til å finne et sted som mangler."""
    steder = d["steder"]["steder"]
    kjente = {w.casefold() for p in steder for w in p["ord"]} | {p["navn"]["no"].casefold() for p in steder} | {w.casefold() for w in les("data/ikke-steder.json")}
    # Merker, firmaer og personer er ikke steder.
    kjente |= {x["navn"].casefold() + e for x in [*({"navn": n} for n in d["merker"]), *d.get("personnettverk", {}).get("personer", [])] for e in ("", "s")}
    land = sorted({(p["land"] or p["navn"])["no"] for p in steder if p["land"] or p["type"] == "land"}, key=len, reverse=True)
    ord_ = r"(?:St\. )?[A-ZÆØÅÄÖÜÉ][\w’'-]+"
    monster = re.compile(rf"(?<![\w’-])({ord_}(?: (?:(?:de|la|am|an der|sur|del|do) )?{ord_})*) (?:i|på|sør i|nord i|vest i|øst i) (?:{'|'.join(map(re.escape, land))})(?![\w-])")
    funn = {}

    def les_i(x, side):
        if isinstance(x, dict):
            if isinstance(x.get("tekst"), dict) and isinstance(x["tekst"].get("no"), str):
                tekst = re.sub(r"\[\[[^|\]]+\|([^\]]+)\]\]", r"\1", x["tekst"]["no"])
                for m in monster.finditer(tekst):
                    deler = m[1].split()
                    if not any(" ".join(deler[i:]).casefold() in kjente for i in range(len(deler))):
                        funn.setdefault(m[1], set()).add(side)
            for y in x.values():
                les_i(y, side)
        elif isinstance(x, list):
            for y in x:
                les_i(y, side)
    for side in (*TEMASIDER, "historie", "maskiner", "merker", "fabrikker", "sytips"):
        if side in d:
            les_i(d[side], side)
    ut = [f"stedet {n} mangler i data/steder.json ({', '.join(sorted(s))})" for n, s in sorted(funn.items())]
    if "personnettverk" in d:
        folk = {p["id"] for p in d["personnettverk"]["personer"]}
        ut += [f"personen {s} mangler i data/personnettverk.json" for s in TEMASIDER if s in d and d[s].get("person") and s not in folk]
    return ut


def kontroller_alt():
    d = last()
    krev_gyldig(d)
    if (ROT / "data/kildeomtaler.json").exists():
        feil = kontroller_omtaler(les("data/kildeomtaler.json"), {k["id"] for k in d["kilder"]})
        if feil:
            raise Feil("Data har feil:\n  " + "\n  ".join(feil))
    if (ROT / "data/lesning.json").exists():
        feil = kontroller_lesning(les("data/lesning.json"), {k["id"] for k in d["kilder"]})
        if feil:
            raise Feil("Data har feil:\n  " + "\n  ".join(feil))
    if (ROT / "data/omregning.json").exists():
        feil = kontroller_omregning(les("data/omregning.json"), {k["id"] for k in d["kilder"]})
        if feil:
            raise Feil("\n".join(feil))
    print("Alt er gyldig.")
    for f in apa.feil(les("data/apa.json"), d["kilder"]):
        print("Varsel: " + f)
    for f in mangler_i_oversiktene(d):
        print("Varsel: " + f)
    uten = [k for k in uten_emneord(d) if next(x for x in d["kilder"] if x["id"] == k)["status"] != "rejected"]
    if uten:
        print(f"Varsel: {len(uten)} kilder har ikke noe emneord. Se «Stikkord» i README.\n  " + "\n  ".join(uten))


def redaktor():
    d = last()
    krev_gyldig(d)
    skriv("dist/redaktor.html", html(d, "redaktor"))
    print("Bygde dist/redaktor.html. Filen inneholder kilder som ikke er kontrollert. Ikke publiser den.")


def utkast():
    """Utkast som er åpent for alle. Har med kilder som ikke er sjekket, men aldri avviste, og ingen råd om strøm."""
    d = last()
    krev_gyldig(d)
    if any(k["status"] == "rejected" for k in d["kilder"]):
        raise Feil("Utkastet ble ikke bygd: data/kilder.json har avviste kilder. De skal bare ligge i den private listen.")
    if not trygg_bruk_sjekket():
        d = uten_trygg_bruk(d)
    d = uten_ventende(uten_usjekkede(d))
    for k in d["kilder"]:
        if k["status"] == "on_hold":  # «på vent» er bare for redaktøren
            k.update(status="unchecked", kontrollert_av="", kontrollert_dato="")
    skriv("docs/index.html", html(uten_stromraad(d), "utkast"))
    skriv("docs/.nojekyll", "")
    print(f"Bygde docs/index.html med {len(d['maskiner'])} maskiner.")


def offentlig():
    d = last()
    krev_gyldig(d)
    p, mangler = les("data/publisering.json"), []
    for k, tekst in (("elektrofaglig_godkjent", "sikkerhetstekstene er ikke godkjent av en elektrofaglig person"),
                     ("dsb_avklart", "DSBs krav er ikke avklart"), ("oversettelse_en_kontrollert", "engelsk sikkerhetstekst er ikke kontrollert"),
                     ("oversettelse_da_kontrollert", "dansk sikkerhetstekst er ikke kontrollert"), ("oversettelse_sv_kontrollert", "svensk sikkerhetstekst er ikke kontrollert"),
                     ("oversettelse_de_kontrollert", "tysk sikkerhetstekst er ikke kontrollert")):
        if not (p[k]["ok"] and p[k]["navn"] and p[k]["dato"]):
            mangler.append(tekst)
    if not p["kontaktadresse"]:
        mangler.append("kontaktadresse for retting og fjerning mangler")
    ut = bare_godkjent(uten_ventende(d))
    if not ut["maskiner"]:
        mangler.append("ingen maskiner har godkjente kilder")
    if mangler:
        raise Feil("Offentlig utgave ble ikke bygd:\n  - " + "\n  - ".join(mangler))
    tekst = html(ut, "offentlig")
    skriv("dist/urtica-opensewingmachines.html", tekst)
    sum_ = hashlib.sha256(tekst.encode("utf-8")).hexdigest()
    skriv("dist/SHA256SUMS", f"{sum_}  urtica-opensewingmachines.html\n")
    print(f"Bygde dist/urtica-opensewingmachines.html med {len(ut['maskiner'])} maskiner. SHA-256: {sum_}")


# ---------- redaktørarbeid ----------
def avgjorelser(fil):
    if Path(fil).stat().st_size > 1_000_000:
        raise Feil("Filen er for stor.")
    inn = json.loads(Path(fil).read_text(encoding="utf-8"))
    if inn.get("type") != "usm-avgjorelser" or not isinstance(inn.get("avgjorelser"), list):
        raise Feil("Dette er ikke en fil fra redaktørkøen.")
    d = last()
    kilder = {k["id"]: k for k in d["kilder"]}
    for a in inn["avgjorelser"]:
        k = kilder.get(a.get("id"))
        if not k:
            raise Feil(f"Ukjent kilde «{a.get('id')}».")
        if a.get("status") == "approved" and not all(a.get("sjekket", {}).get(x) is True for x in ("fakta", "sikkerhet", "kobling", "rettigheter", "presisjon")):
            raise Feil(f"{k['id']}: alle fem punktene må være kontrollert.")
        if a.get("status") == "unchecked":  # avgjørelsen er angret
            k.update(status="unchecked", kontrollert_av="", kontrollert_dato="", avvist_grunn="")
        else:
            k.update(status=a["status"], kontrollert_av=str(a.get("navn", ""))[:120], kontrollert_dato=str(a.get("dato", "")), avvist_grunn=str(a.get("grunn", ""))[:500])
    krev_gyldig(d)
    skriv("data/kilder.json", dumps(d["kilder"]))
    print(f"Førte inn {len(inn['avgjorelser'])} avgjørelser i data/kilder.json.")


def notat(m, d):
    q = lambda s: json.dumps(s, ensure_ascii=False)
    kilder = {k["id"]: k for k in d["kilder"]}
    brukt = sorted({i for b in m["belegg"].values() for i in b["kilder"]}, key=lambda i: kilder[i]["nr"])
    l = ["---"]
    for k in ("id", "merke", "modell", "klasse", "aar_fra", "aar_til", "dato_presisjon", "stingtype", "drivverk", "betjening", "gripertype", "spolesystem", "naalesystem"):
        l.append(f"{k}: {q(m[k])}")
    l += ["belegg:"] + [f"  {k}: {q(b['nivaa'])}" for k, b in m["belegg"].items()] + ["sources:"]
    for i in brukt:
        k = kilder[i]
        l += [f"  - nr: {k['nr']}", f"    id: {q(i)}"] + [f"    {f}: {q(k[f])}" for f in ("tittel", "url", "ressurstype", "status", "lenkestatus", "kontrollert_dato", "sosial_kilde")]
        l += [f"    rettigheter: {q(k['rettigheter']['status'])}", f"    hva_kilden_skrev: {q(k['hva_kilden_skrev']['no'])}"]
    l += ["---", "", f"# {m['merke']} {m['modell']}", "", m["kjennetegn"]["no"], "", "## Stoppregel for strøm", ""]
    l += [f"{n}. {t['no']}" for n, t in enumerate(d["sikkerhet"]["stoppregel"], 1)]
    navn = les("web/ui.json")
    for del_, avsnitt in m["omtale"].items():
        god = [x for x in avsnitt if all(kilder[i]["status"] == "approved" and i not in roede() for i in x["kilder"])]
        if god:
            l += ["", f"## {navn['o_' + del_][0]}", ""] + [f"{x['tekst']['no']} ({', '.join(str(kilder[i]['nr']) for i in x['kilder'])})\n" for x in god]
    a = copy.deepcopy(m.get("artikkel"))
    if a:
        for x in a["avsnitt"]:
            if set(x["kilder"]) & roede():
                x["valgfri"] = True
        uten_valgfrie_i(a, lambda x: all(kilder[i]["status"] == "approved" and i not in roede() for i in x["kilder"]))
    if a and a["avsnitt"] and all(kilder[i]["status"] == "approved" for x in a["avsnitt"] for i in x["kilder"]):
        ren = lambda s: re.sub(r"\[\[(?:maskin-)?([^|\]]+)\|([^\]]+)\]\]", r"\2", s)
        l += ["", f"## {a['tittel']['no']}", "", a["sporsmal"]["no"], ""]
        for x in a["avsnitt"]:
            if "mellomtittel" in x:
                l += [f"### {x['mellomtittel']['no']}", ""]
            nr = ", ".join(str(kilder[i]["nr"]) for i in x["kilder"])
            l += [("- " if x.get("punkt") else "1. " if x.get("steg") else "") + ren(x["tekst"]["no"]) + (f" ({nr})" if nr else ""), ""]
    l += ["", "## Opplysninger", ""]
    for k, b in m["belegg"].items():
        l.append(f"- **{navn['f_' + k][0]}:** {b['tekst']['no']} ({', '.join(str(n) for n in sorted(kilder[i]['nr'] for i in b['kilder'])) or 'mangler kilde'})" + (f". {b['merknad']['no']}" if b.get("merknad") else ""))
    koblet = m["samme_plattform_som"] + ([m["konstruksjon_fra"]] if m["konstruksjon_fra"] else [])
    if koblet:
        l += ["", "## Beslektede maskiner", ""] + [f"- [[{i}]]" for i in koblet]
    l += ["", "## Ansvar", "", d["sikkerhet"]["ansvar"]["no"], ""]
    return "\n".join(l)


def notater():
    d = last()
    krev_gyldig(d)
    for m in d["maskiner"]:
        skriv(f"40-modeller/{m['id']}.md", notat(m, d))
    print(f"Skrev {len(d['maskiner'])} notater til 40-modeller/.")


def neste_nummer(gruppe, brukt):
    nr = max((n for n in brukt if n // 100 % 10 == gruppe), default=gruppe * 100) + 1
    return nr if nr // 100 % 10 == gruppe else nr + 900


def nummer():
    kilder = les("data/kilder.json")
    for i, k in enumerate(kilder):
        if "nr" not in k:
            if k.get("tilgang", "ikke_notert") == "ikke_notert":
                raise Feil(f"{k['id']}: nye kilder må si hvor mye som er lest (tilgang)")
            g = GRUPPE[k["ressurstype"]]
            nr = neste_nummer(g, [x["nr"] for x in kilder if "nr" in x])
            kilder[i] = {"id": k["id"], "nr": nr, **k}
            print(f"{nr}  {k['id']}")
    skriv("data/kilder.json", dumps(kilder))


def referanser():
    """Lister kildene der referansen i APA 7-stil mangler forfatter, år eller tittel."""
    kilder = [k for k in les("data/kilder.json") if k["status"] != "rejected"]
    ref = apa.alle(kilder, les("data/apa.json"))
    for k in kilder:
        m = apa.mangler(ref[k["id"]])
        if m:
            print(f"{k['nr']}\t{', '.join(m)}\t{k['tittel']}")


def lenker():
    kilder, rapport = les("data/kilder.json"), []
    for k in kilder:
        if not k["url"]:
            k["lenkestatus"] = "offline"
            continue
        if not re.match(r"https?://", k["url"]):
            raise Feil(f"{k['id']}: bare http og https er tillatt")
        try:
            with urllib.request.urlopen(urllib.request.Request(k["url"], headers={"User-Agent": "Mozilla/5.0 (lenkesjekk)"}), timeout=20) as r:
                ny, svar = ("virker" if r.url.rstrip("/") == k["url"].rstrip("/") else "flyttet"), str(r.status)
        except urllib.error.HTTPError as e:
            # 403 og 429 betyr ofte at roboter stenges ute, ikke at siden er borte.
            ny, svar = ("dod" if e.code in (404, 410) else "ikke_testet"), str(e.code)
        except Exception as e:
            ny, svar = "ikke_testet", type(e).__name__
        k["lenkestatus"], k["lenke_testet"] = ny, datetime.date.today().isoformat()
        rapport.append(f"{ny:12} {svar:8} {k['id']}  {k['url']}")
    skriv("data/kilder.json", dumps(kilder))
    print("\n".join(rapport))


def main(arg):
    kommandoer = {"kontroller": kontroller_alt, "redaktor": redaktor, "utkast": utkast, "offentlig": offentlig, "notater": notater, "nummer": nummer, "referanser": referanser, "lenker": lenker}
    try:
        if len(arg) == 2 and arg[0] in ("avgjorelser", "rettelser", "svar", "bestilt"):
            {"avgjorelser": avgjorelser, "rettelser": rettelser, "svar": svar, "bestilt": bestilt}[arg[0]](arg[1])
        elif len(arg) == 1 and arg[0] in kommandoer:
            kommandoer[arg[0]]()
        else:
            print(__doc__)
            return 2
    except (Feil, OSError, ValueError, KeyError) as e:
        print(e if isinstance(e, Feil) else f"{type(e).__name__}: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
