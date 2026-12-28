#!/usr/bin/env python3
"""Verktøy for UrticaOpenSewingMachines. Bruker bare Python 3.9+ sitt standardbibliotek.

  python3 tools/usm.py kontroller            kontrollerer data mot skjema og prosjektregler
  python3 tools/usm.py redaktor              bygger dist/redaktor.html (privat, med redaktørkø)
  python3 tools/usm.py utkast                bygger docs/index.html (åpent utkast uten avviste kilder og strømråd)
  python3 tools/usm.py offentlig             bygger dist/urtica-opensewingmachines.html (bare godkjent)
  python3 tools/usm.py avgjorelser FIL.json  fører avgjørelser fra redaktørkøen inn i data/kilder.json
  python3 tools/usm.py notater               skriver ett Markdown-notat per maskin til 40-modeller/
  python3 tools/usm.py nummer                gir nye kilder et fast nummer
  python3 tools/usm.py lenker                tester lenkene (krever nett) og oppdaterer bare lenkestatus
"""
import base64, copy, datetime, hashlib, json, os, re, sys, urllib.error, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROT = Path(os.environ.get("USM_ROT", Path(__file__).resolve().parent.parent))
# Hvilke felt som faller bort når opplysningen mangler godkjent kilde.
FELT = {
    "aar": {"aar_fra": None, "aar_til": None, "datering_type": "ukjent", "dato_presisjon": "ukjent", "usikkerhetsintervall": ""},
    "sted": {"lokaliteter": []}, "sting": {"stingtype": []}, "drivverk": {"drivverk": []}, "betjening": {"betjening": []},
    "arm": {"arm": "ukjent"}, "materiale": {"materiale": []}, "griper": {"gripertype": ""},
    "spole": {"spoleplassering": "ukjent", "spolesystem": ""}, "naal": {"naalesystem": ""}, "naalretning": {"naal_flat_side": "ukjent"},
    "tilbehor": {"tilbehor": []}, "plattform": {"klon_av": ""},
    "spenning": {"spenning": {"volt": None, "stromtype": "ukjent", "merkeplate": ""}},
}


# Hundretallet i kildenummeret viser typen. Når 100–199 er fullt, fortsetter bruksanvisninger på 1100–1199.
GRUPPE = {"user_manual": 1, "service_manual": 2, "parts_list": 2, "patent": 3, "catalog": 3, "museum": 4, "database": 4,
          "nettside": 5, "blogg": 5, "forum_post": 5, "video": 5, "offentlig_veiledning": 6, "forskning": 7}


class Feil(Exception):
    pass

SPRAAK = ("no", "da", "sv", "en")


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
        "raad": les("data/raad.json"), "ordliste": les("data/ordliste.json"), "merker": les("data/merker.json"),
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
        for i in m.get("samme_plattform_som", []) + ([m["klon_av"]] if m.get("klon_av") else []):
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
        for y in x["fabrikk"]:
            belegg(y, f"merke {merke}.fabrikk")
        if merke not in {m.get("merke") for m in d["maskiner"]}:
            feil.append(f"merke {merke}: har ingen maskiner")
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
    for i, r in enumerate(raadliste(d["raad"])):
        belegg(r, f"råd {i + 1}")
    return feil


def mangler_sprak(x, sti=""):
    """Finner tekster som ikke står på alle fire språk."""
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


def krev_gyldig(d):
    salg = les("data/salg.json")
    feil = kontroller(d) + mangler_sprak(d) + mangler_sprak(salg, "salg") + kontroller_salg(salg, d["maskiner"]) + kontroller_innsending(les("data/innsending.json"))
    if feil:
        raise Feil("Data har feil:\n  " + "\n  ".join(feil))


# ---------- bygging ----------
def bare_godkjent(d):
    """Returnerer en kopi der alt uten godkjent kilde er fjernet."""
    d = copy.deepcopy(d)
    god = {k["id"] for k in d["kilder"] if k["status"] == "approved"}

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
            m.update(kjennetegn={"no": "", "da": "", "sv": "", "en": ""}, undermerker=[], samme_plattform_som=[])
        m["omtale"] = {k: [x for x in v if set(x["kilder"]) <= god] for k, v in m["omtale"].items()}
        m["produksjonstall"] = [x for x in m["produksjonstall"] if set(x["kilder"]) & god]
        m["prisutvikling"] = [x for x in m["prisutvikling"] if set(x["kilder"]) & god]
        ut.append(m)
    d["maskiner"] = ut
    igjen = {m["id"] for m in ut}
    if "tegninger" in d:
        d["tegninger"] = {k: {i: x for i, x in v.items() if i in igjen} for k, v in d["tegninger"].items()}
    for m in ut:
        m["samme_plattform_som"] = [i for i in m["samme_plattform_som"] if i in igjen]
        m["klon_av"] = m["klon_av"] if m["klon_av"] in igjen else ""
    for x in d["merker"].values():
        x["fabrikk"] = [y for y in x["fabrikk"] if set(y["kilder"]) <= god]
        for y in x["mangler"]:
            y["kilder"] = [i for i in y["kilder"] if i in god]
        x["mangler"] = [y for y in x["mangler"] if y["kilder"]]
    r = d["raad"]
    r["start"] = [x for x in r["start"] if silt(x)]
    r["feil"] = [x for x in r["feil"] if silt(x)]
    for g in ("olje", "driv"):
        r[g] = {k: [x for x in v if silt(x)] for k, v in r[g].items()}
    d["kilder"] = [k for k in d["kilder"] if k["id"] in god]
    for k in d["kilder"]:
        for felt in ("avvist_grunn", "registrert_av", "registrert_dato"):
            k.pop(felt, None)
    return d


def uten_stromraad(d):
    """Returnerer en kopi uten rådene om strøm, til en fagperson har godkjent dem. Bare en henvisning til fagperson står igjen."""
    d, u = copy.deepcopy(d), les("web/utkast.json")
    d["sikkerhet"] = {"stoppregel": u["stoppregel"], "ansvar": u["ansvar"], "asbest": d["sikkerhet"]["asbest"]}
    d["sjekkliste"] = {"sporsmal": [], "grader": []}
    for m in d["maskiner"]:
        m["belegg"].pop("spenning", None)
        m.update(copy.deepcopy(FELT["spenning"]))
    return d


def html(d, utgave, csp=True):
    mal, css, js = (ROT / "web/mal.html").read_text("utf-8"), (ROT / "web/stil.css").read_text("utf-8"), (ROT / "web/app.js").read_text("utf-8")
    ui = les("web/ui.json")
    if utgave == "utkast":
        ui.update(les("web/utkast.json")["ui"])
        ui = {k: v for k, v in ui.items() if not re.match(r"(stopp_|trygg|r_|har_motor|salg_trygg|m_trygg)", k)}
    d = dict(d, ui=ui, ord=les("web/ord.json"), salg=les("data/salg.json"), innsending=les("data/innsending.json"), utgave=utgave, bygd=datetime.date.today().isoformat(), versjon=(ROT / "VERSION").read_text().strip(),
             kontakt=les("data/publisering.json")["kontaktadresse"])
    # «<» kodes, så tekst i dataene aldri kan avslutte script-elementet.
    data = json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    sha = lambda s: "'sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode() + "'"
    regel = f"default-src 'none'; script-src {sha(js)}; style-src {sha(css)}; img-src data:; base-uri 'none'; form-action 'none'"
    meta = f'<meta http-equiv="Content-Security-Policy" content="{regel}">' if csp else ""
    ut = {"CSP": meta, "CSS": css, "JS": js, "DATA": data}
    return re.sub(r"\{\{(CSP|CSS|JS|DATA)\}\}", lambda m: ut[m.group(1)], mal)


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
    skriv("docs/index.html", html(uten_stromraad(d), "utkast"))
    skriv("docs/.nojekyll", "")
    print(f"Bygde docs/index.html med {len(d['maskiner'])} maskiner.")


def offentlig():
    d = last()
    krev_gyldig(d)
    p, mangler = les("data/publisering.json"), []
    for k, tekst in (("elektrofaglig_godkjent", "sikkerhetstekstene er ikke godkjent av en elektrofaglig person"),
                     ("dsb_avklart", "DSBs krav er ikke avklart"), ("oversettelse_en_kontrollert", "engelsk sikkerhetstekst er ikke kontrollert"),
                     ("oversettelse_da_kontrollert", "dansk sikkerhetstekst er ikke kontrollert"), ("oversettelse_sv_kontrollert", "svensk sikkerhetstekst er ikke kontrollert")):
        if not (p[k]["ok"] and p[k]["navn"] and p[k]["dato"]):
            mangler.append(tekst)
    if not p["kontaktadresse"]:
        mangler.append("kontaktadresse for retting og fjerning mangler")
    ut = bare_godkjent(d)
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
        god = [x for x in avsnitt if all(kilder[i]["status"] == "approved" for i in x["kilder"])]
        if god:
            l += ["", f"## {navn['o_' + del_][0]}", ""] + [f"{x['tekst']['no']} ({', '.join(str(kilder[i]['nr']) for i in x['kilder'])})\n" for x in god]
    l += ["", "## Opplysninger", ""]
    for k, b in m["belegg"].items():
        l.append(f"- **{navn['f_' + k][0]}:** {b['tekst']['no']} ({', '.join(str(n) for n in sorted(kilder[i]['nr'] for i in b['kilder'])) or 'mangler kilde'})" + (f". {b['merknad']['no']}" if b.get("merknad") else ""))
    koblet = m["samme_plattform_som"] + ([m["klon_av"]] if m["klon_av"] else [])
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
            g = GRUPPE[k["ressurstype"]]
            nr = neste_nummer(g, [x["nr"] for x in kilder if "nr" in x])
            kilder[i] = {"id": k["id"], "nr": nr, **k}
            print(f"{nr}  {k['id']}")
    skriv("data/kilder.json", dumps(kilder))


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
    kommandoer = {"kontroller": lambda: (krev_gyldig(last()), print("Alt er gyldig.")), "redaktor": redaktor, "utkast": utkast, "offentlig": offentlig, "notater": notater, "nummer": nummer, "lenker": lenker}
    try:
        if len(arg) == 2 and arg[0] == "avgjorelser":
            avgjorelser(arg[1])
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
