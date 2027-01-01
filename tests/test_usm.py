"""Kjør med: python3 -m unittest discover -s tests"""
import copy, json, os, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROT / "tools"))
import usm


def ukontrollert(kilder):
    """Testene skal ikke avhenge av hvilke kilder som er godkjent i dag."""
    for k in kilder:
        k.update(status="unchecked", kontrollert_av="", kontrollert_dato="", avvist_grunn="")
    return kilder


class Data(unittest.TestCase):
    def setUp(self):
        self.d = usm.last()

    def test_data_er_gyldig(self):
        self.assertEqual(usm.kontroller(self.d), [])

    def test_loggen_er_bare_i_redaktorutgaven(self):
        fil = ROT / "data/logg.json"
        if not fil.exists():
            self.skipTest("loggen er bare hos redaktøren")
        d, logg = usm.last(), json.loads(fil.read_text("utf-8"))
        sider = {s for s in usm.TEMASIDER if d.get(s, {}).get("fortelling")} | {"maskin-" + m["id"] for m in d["maskiner"] if m.get("artikkel")}
        personer = {s for s in usm.TEMASIDER if d.get(s, {}).get("person")}
        self.assertEqual(sider - set(logg), set())
        self.assertTrue(set(logg) - sider - personer <= {*usm.TEMASIDER, "sytips"} | {"merke-" + k.lower() for k, x in d["merker"].items() if "artikkel" in x})
        self.assertNotIn("logg", d)
        self.assertTrue('"logg":' in usm.html(d, "redaktor"))
        for utgave in ("utkast", "offentlig"):
            ut = usm.html(d, utgave)
            self.assertFalse('"logg":' in ut)
            self.assertFalse('"slettet":' in ut)
            self.assertFalse('"lg_logg":' in ut)

    def test_bidragsyteren_velger_kreditering_eller_anonym(self):
        felt = {f["id"]: f for f in usm.les("data/innsending.json")["felt"]}
        self.assertEqual(len(felt["kreditt"]["valg"]), 2)
        self.assertFalse(felt["kreditt"]["maa"] or felt["kreditt_navn"]["maa"])
        self.assertIn("vises offentlig", felt["kreditt_navn"]["hjelp"]["no"])

    def test_utdypning_har_sidetall_og_bygger_paa_lest_kilde(self):
        utdypet = [k for k in self.d["kilder"] if k.get("utdypning")]
        self.assertTrue(utdypet)
        for k in utdypet:
            self.assertIn(k["tilgang"], ("hele", "deler"), k["id"])
            for x in k["utdypning"]["avsnitt"]:
                self.assertRegex(x["sider"], r"^\d", k["id"])
                if "sitat" in x:
                    self.assertLessEqual(len(x["sitat"]["original"].split()), 25, k["id"])

    def test_hver_side_staar_i_en_gruppe_i_menyen(self):
        js, ui = (ROT / "web/app.js").read_text("utf-8"), usm.les("web/ui.json")
        meny = json.loads(re.search(r"var MENY = (\[\[.*?\]\])", js).group(1))
        i_menyen = [k for g in meny for k in g]
        self.assertEqual(len(i_menyen), len(set(i_menyen)))
        sider = set(re.findall(r"(\w+): \w+side\b", re.search(r"var SIDER = \{.*", js).group(0)))
        sider |= set(re.findall(r'"([\w-]+)"', re.search(r"var SYSIDER = \[.*?\]", js).group(0))) | set(re.findall(r"\bSIDER\.(\w+) = ", js))
        # Kildesidene har faner på siden Kilder.
        sider -= set(re.findall(r'"(\w+)"', re.search(r"var KILDESIDER = \[.*?\]", js).group(0))) - {"kilder"}
        self.assertEqual(sider ^ set(i_menyen), set())
        for n in range(1, len(meny) + 1):
            self.assertTrue({"mg_%d" % n, "mg_%d_u" % n} <= set(ui))

    def test_hver_symaskin_har_navn_til_lenkene(self):
        js = (ROT / "web/app.js").read_text("utf-8")
        navn = json.loads(re.search(r"var MODELLNAVN = (\{.*?\n  \});", js, re.S).group(1))
        self.assertEqual(set(navn), {m["id"] for m in usm.last()["maskiner"]})

    def test_alle_tekster_finnes_paa_fire_sprak(self):
        self.assertEqual(usm.mangler_sprak(self.d), [])
        self.assertEqual(usm.mangler_sprak(usm.les("data/innsending.json")), [])
        self.assertEqual(usm.mangler_sprak({k: v for k, v in usm.les("web/utkast.json").items() if k != "ui"}), [])
        self.assertTrue(set(usm.les("web/utkast.json")["ui"]) <= set(usm.les("web/ui.json")))
        for k, rad in {**usm.les("web/ui.json"), **{"utkast " + k: v for k, v in usm.les("web/utkast.json")["ui"].items()}}.items():
            self.assertTrue(len(rad) == 5 and all(rad), k)
            felt = [sorted(re.findall(r"\{\w+\}", x)) for x in rad]
            self.assertTrue(all(f == felt[0] for f in felt), k)

    def test_maskinene_er_med(self):
        ider = {m["id"] for m in self.d["maskiner"]}
        self.assertGreaterEqual(len(ider), 182)
        self.assertLessEqual({"elna-1-grasshopper", "singer-201k", "japansk-ha-1", "pfaff-31", "necchi-bu"}, ider)

    def test_historien_viser_bare_godkjente_kilder(self):
        ukontrollert(self.d["kilder"])
        self.assertEqual([x for _, l in usm.historiedeler(usm.bare_godkjent(self.d)["historie"]) for x in l], [])
        ett = self.d["historie"]["deler"][0]["avsnitt"][0]
        for k in self.d["kilder"]:
            if k["id"] in ett["kilder"]:
                k["status"] = "approved"
        ut = [x for _, l in usm.historiedeler(usm.bare_godkjent(self.d)["historie"]) for x in l]
        self.assertIn(ett["tekst"], [x["tekst"] for x in ut])
        self.assertTrue(all(set(x["kilder"]) <= set(ett["kilder"]) for x in ut))

    def test_sytips_viser_bare_godkjente_kilder(self):
        ukontrollert(self.d["kilder"])
        s = usm.bare_godkjent(self.d)["sytips"]
        self.assertEqual((usm.sytipsliste(s), s["kursboker"]["liste"]), ([], []))
        self.d["sytips"]["deler"][0]["avsnitt"][0]["kilder"] = ["finnes-ikke"]
        self.assertTrue(any("sytips" in x for x in usm.kontroller(self.d)))

    def test_punktene_i_stillbildene_finnes_i_ordlisten(self):
        ord_ = {g["id"] for g in self.d["ordliste"]}
        for x in self.d["virker"]["steg"]:
            self.assertTrue(x["punkter"] and {p["del"] for p in x["punkter"]} <= ord_, x["tittel"]["no"])

    def test_menylinjen_ligger_utenfor_toppen(self):
        """Den må være et eget element rett i body for å følge med når siden rulles."""
        self.assertRegex((ROT / "web/mal.html").read_text("utf-8"), r'</header>\n<div id="linje"></div>\n<main')
        self.assertIn("#linje{position:sticky;top:0", (ROT / "web/stil.css").read_text("utf-8"))

    def test_appsiden_har_like_mange_trinn_paa_alle_spraak(self):
        ui = usm.les("web/ui.json")
        for k in [k for k in ui if re.match(r"app_\w+_l$|hl_(ios|android|mac|win)$", k)]:
            self.assertEqual(len({x.count("|") for x in ui[k]}), 1, k)

    def test_leselisten_er_bare_for_redaktoren(self):
        ut = usm.html(usm.last(), "utkast")
        data = ut[ut.index('id="data"'):]
        for x in ('"kl_be":', '"kl_liste":', '"app_privat":'):
            self.assertNotIn(x, data[:data.index("</script>")])

    def test_virker_viser_bare_godkjente_kilder(self):
        ukontrollert(self.d["kilder"])
        self.assertEqual(usm.virkerliste(usm.bare_godkjent(self.d)["virker"]), [])
        self.d["virker"]["steg"][0]["kilder"] = ["finnes-ikke"]
        self.assertTrue(any("virker" in x for x in usm.kontroller(self.d)))

    def test_stedene_paa_kartet_har_gyldige_kilder(self):
        kilder = {k["id"] for k in self.d["kilder"]}
        self.assertEqual(usm.kontroller_steder(self.d["steder"], kilder), [])
        ukontrollert(self.d["kilder"])
        self.assertTrue(all(not p["kilder"] for p in usm.bare_godkjent(self.d)["steder"]["steder"]))
        self.d["steder"]["steder"][0]["kilder"] = ["finnes-ikke"]
        self.assertEqual(len(usm.kontroller_steder(self.d["steder"], kilder)), 1)

    def test_singer_fabrikkene_har_kilder_og_hele_aar(self):
        kilder = {k["id"] for k in self.d["kilder"]}
        self.assertEqual(usm.kontroller_singer_fabrikker(self.d, kilder), [])
        ukontrollert(self.d["kilder"])
        self.assertEqual(usm.bare_godkjent(self.d)["singer_fabrikker"], [])
        self.d["singer_fabrikker"][0]["avsnitt"][0]["kilder"] = ["finnes-ikke"]
        self.d["singer_fabrikker"][1]["fra"] = 1999
        self.assertEqual(len(usm.kontroller_singer_fabrikker(self.d, kilder)), 2)

    def test_nye_sider_viser_bare_godkjente_kilder(self):
        ukontrollert(self.d["kilder"])
        for side in [s for s in usm.TEMASIDER if s in self.d]:
            self.assertEqual(usm.bare_godkjent(self.d).get(side, {"deler": []})["deler"], [])
            # Siden om Bernina har foreløpig bare en fortelling.
            forste = self.d[side]["deler"][0]["avsnitt"][0] if self.d[side]["deler"] else self.d[side]["fortelling"]["avsnitt"][0]
            forste["kilder"] = ["finnes-ikke"]
            self.assertTrue(any(side in x for x in usm.kontroller(self.d)))

    def test_fortellinger_er_hele_eller_borte(self):
        sider = [s for s in usm.TEMASIDER if "fortelling" in self.d.get(s, {})]
        self.assertLessEqual({"casas", "tavaro", "bernina"}, set(sider))
        for k in self.d["kilder"]:
            k["status"] = "approved"
        self.assertTrue(all("fortelling" in usm.bare_godkjent(self.d)[s] for s in sider if s not in usm.FAGSJEKK))
        ett = self.d["tavaro"]["fortelling"]["avsnitt"][1]["kilder"][0]
        next(k for k in self.d["kilder"] if k["id"] == ett)["status"] = "unchecked"
        ut = usm.bare_godkjent(self.d)
        self.assertNotIn("fortelling", ut["tavaro"])
        self.assertIn("fortelling", ut["bernina"])

    def test_artikler_paa_symaskinsider(self):
        def m(d): return next(x for x in d["maskiner"] if x["id"] == "husqvarna-14")
        kilder = {k["id"]: k for k in self.d["kilder"]}
        for k in self.d["kilder"]:
            k["status"] = "approved"
        self.assertIn("artikkel", m(usm.bare_godkjent(self.d)))
        kilder["eyemaozi-husqvarna-sm14"]["status"] = "unchecked"
        ut = m(usm.bare_godkjent(self.d))
        self.assertNotIn("artikkel", ut)
        self.assertTrue(ut["omtale"]["historie"])
        self.assertEqual(usm.kontroller_fortellinger(self.d, kilder), [])
        a = m(self.d)["artikkel"]
        a["avsnitt"][0]["tekst"]["de"] = a["avsnitt"][0]["tekst"]["de"].replace("[[maskin-husqvarna-12-cbn|", "[[maskin-husqvarna-20|")
        a["avsnitt"][1]["kilder"] = ["finnes-ikke"]
        a["veier"][0]["til"] = "finnes-ikke"
        self.assertEqual(len(usm.kontroller_fortellinger(self.d, kilder)), 3)

    def test_valgfrie_avsnitt_skjules_uten_at_artikkelen_blir_borte(self):
        f = self.d["alfa"]["fortelling"]
        valgfrie = {i for x in f["avsnitt"] if x.get("valgfri") for i in x["kilder"]}
        faste = {i for x in f["avsnitt"] + f["stripe"] + f["oppsummering"]["avsnitt"] if not x.get("valgfri") for i in x["kilder"]}
        nye = valgfrie - faste
        self.assertTrue(nye)
        for k in self.d["kilder"]:
            k["status"] = "unchecked" if k["id"] in nye else "approved"
        ut = usm.bare_godkjent(self.d)["alfa"]["fortelling"]["avsnitt"]
        self.assertFalse(any(set(x["kilder"]) & nye for x in ut))
        self.assertEqual(len(ut), sum(not set(x["kilder"]) & nye for x in f["avsnitt"]))

    def test_overskriften_blir_med_naar_et_valgfritt_avsnitt_mangler(self):
        l = [{"mellomtittel": "A", "valgfri": True}, {"nr": 2}, {"mellomtittel": "B"}]
        self.assertEqual([x.get("mellomtittel") for x in usm.uten_valgfrie(l, lambda x: False)], ["A", "B"])

    def test_stromraad_i_artiklene_er_ikke_i_utkastet(self):
        f = lambda d: [x for m in d["maskiner"] for x in m.get("artikkel", {}).get("avsnitt", []) if x.get("strom")]
        self.assertTrue(f(self.d))
        self.assertEqual(f(usm.uten_stromraad(self.d)), [])

    def test_fortellinger_har_aar_nettverket_kan_lese(self):
        kilder = {k["id"] for k in self.d["kilder"]}
        self.d["casas"]["fortelling"]["stripe"][0]["aar"] = "ca. 1932"
        self.assertEqual(len(usm.kontroller_fortellinger(self.d, kilder)), 1)

    def test_oppsummeringen_maa_leses_paa_nytt_naar_artikkelen_endres(self):
        kilder = {k["id"]: k for k in self.d["kilder"]}
        f = self.d["husqvarna"]["fortelling"]
        f["avsnitt"][0]["tekst"]["no"] += " Nytt innhold."
        self.assertEqual(len(usm.kontroller_fortellinger(self.d, kilder)), 1)
        f["oppsummering"]["sjekksum"] = usm.artikkelsum(f)
        self.assertEqual(usm.kontroller_fortellinger(self.d, kilder), [])
        for k in self.d["kilder"]:
            k["status"] = "approved"
        for sted in (f["oppsummering"]["avsnitt"][0], f["avsnitt"][23]["figur"]):
            ekte, sted["kilder"] = sted["kilder"], ["finnes-ikke"]
            self.assertNotIn("fortelling", usm.bare_godkjent(self.d)["husqvarna"])
            sted["kilder"] = ekte

    def test_fortellinger_har_gyldige_lenker(self):
        kilder = {k["id"]: k for k in self.d["kilder"]}
        self.assertEqual(usm.kontroller_fortellinger(self.d, kilder), [])
        self.d["bernina"]["fortelling"]["veier"][0]["til"] = "finnes-ikke"
        x = self.d["tavaro"]["fortelling"]["avsnitt"][1]["tekst"]
        x["de"] = x["de"].replace("[[avbetaling|", "[[casas|")
        self.assertEqual(len(usm.kontroller_fortellinger(self.d, kilder)), 2)

    def test_sammenligningen_har_kjente_merker_og_kolonner(self):
        s = self.d["sammenlign"]
        for x in [x for x in s["deler"] if "tabell" in x]:
            kol = {k["id"] for k in x["tabell"]}
            for y in x["avsnitt"]:
                self.assertIn(y["merke"], s["merker"])
                self.assertEqual(kol, set(y["celler"])) if "celler" in y else self.assertIn(y["kol"], kol)
        ider = [y["id"] for x in s["deler"] for y in x["avsnitt"]]
        self.assertEqual(len(ider), len(set(ider)))

    def test_tidsbildene_varsles_og_filtreres(self):
        n = self.d["nettverk"]
        n["tidsbilder"][0]["fra"] = n["tidsbilder"][0]["til"] + 1
        self.assertEqual(1, len(usm.kontroller_nettverk(n, {k["id"]: k for k in self.d["kilder"]})))
        god = {k["id"] for k in self.d["kilder"] if k["status"] == "approved"}
        ut = usm.bare_godkjent(self.d)["nettverk"]
        self.assertTrue(all(set(b["kilder"]) <= god for b in ut["tidsbilder"]))
        self.assertEqual(len(n["produsenter"]), len(ut["produsenter"]) + ut["venter"])

    def test_slektskap_gaar_mellom_kjente_maskiner(self):
        self.assertEqual([], usm.kontroller_slekt(self.d))
        self.d["slekt"]["deler"][0]["avsnitt"][0]["par"] = [["singer-66", "finnes-ikke"]]
        self.d["slekt"]["deler"][1]["avsnitt"][0]["type"] = "kopi"
        self.assertEqual(2, len(usm.kontroller_slekt(self.d)))

    def test_nettverket_varsler_om_ukjent_firma_og_feil_aar(self):
        self.assertEqual([], usm.kontroller_nettverk(self.d["nettverk"], {k["id"]: k for k in self.d["kilder"]}))
        next(y for x in self.d["nettverk"]["deler"] for y in x["avsnitt"] if "par" in y)["par"] = [["singer", "finnes-ikke"]]
        self.d["nettverk"]["produsenter"][0]["sy"] = [1900, 1800]
        self.assertEqual(2, len(usm.kontroller_nettverk(self.d["nettverk"], {k["id"]: k for k in self.d["kilder"]})))

    def test_personnettverket_varsler_om_ukjent_person_og_kontakt_etter_doden(self):
        n, kilder = self.d["personnettverk"], {k["id"]: k for k in self.d["kilder"]}
        self.assertEqual([], usm.kontroller_personnettverk(n, kilder))
        a = n["deler"][0]["avsnitt"]
        a[0]["par"] = [["barthelemy-thimonnier", "finnes-ikke"]]
        a[2]["til"] = 1900
        self.assertEqual(2, len(usm.kontroller_personnettverk(n, kilder)))

    def test_aapen_utgave_har_bare_godkjente_leveaar(self):
        god = {k["id"] for k in self.d["kilder"] if k["status"] == "approved"}
        ut = usm.bare_godkjent(self.d)["personnettverk"]
        self.assertTrue(all(set(p["liv"]["kilder"]) <= god for p in ut["personer"] if "liv" in p))
        brukt = {i for x in ut["deler"] for y in x["avsnitt"] for p in y["par"] for i in p}
        self.assertTrue(brukt <= {p["id"] for p in ut["personer"]})

    def test_personsidene_varsler_om_ulike_lenker_og_ukjent_bildekilde(self):
        kilder = {k["id"]: k for k in self.d["kilder"]}
        self.assertEqual([], usm.kontroller_personer(self.d, kilder))
        x = next(y for z in self.d["ramon-casas"]["deler"] for y in z["avsnitt"] if "[[casas|" in y["tekst"]["no"])
        x["tekst"]["de"] = x["tekst"]["de"].replace("[[casas|", "[[finnes-ikke|")
        self.d["barthelemy-thimonnier"]["bilde"]["kilder"] = ["finnes-ikke"]
        self.assertEqual(2, len(usm.kontroller_personer(self.d, kilder)))

    def test_bilder_paa_symaskinsidene_folger_kilden(self):
        self.assertIn("data", usm.maskinavsnitt(next(m for m in usm.med_bilder(self.d, "utkast")["maskiner"] if m["id"] == "husqvarna-freja"))[0]["bilde"])
        d = copy.deepcopy(self.d)
        next(k for k in d["kilder"] if k["id"] == "kb-husqvarna-freja-priskurant")["status"] = "unchecked"
        ut = usm.bare_godkjent(d)
        self.assertFalse(any("bilde" in x for m in ut["maskiner"] if m["id"] == "husqvarna-freja" for x in usm.maskinavsnitt(m)))

    def test_bilder_som_ikke_er_avklart_er_bare_for_redaktoren(self):
        d = copy.deepcopy(self.d)
        for utgave in ("utkast", "offentlig"):
            ut = usm.med_bilder(d, utgave)
            self.assertIn("data", ut["barthelemy-thimonnier"]["bilde"])
            self.assertFalse(any("bilde" in y for z in ut["ramon-casas"]["deler"] for y in z["avsnitt"]))

    def test_arbeidstid_er_pris_delt_paa_lonn(self):
        rad = next(y["maal"]["rader"][0] for x in self.d["arbeidstid"]["deler"] for y in x["avsnitt"] if "maal" in y)
        rad["antall"] += 1
        self.assertTrue(any("pris delt på lønn" in x for x in usm.kontroller(self.d)))

    def test_digitale_utgaver_har_ord_og_bare_en_lenke_hver(self):
        ord_ = json.loads((usm.ROT / "web/ui.json").read_text(encoding="utf-8"))
        for k in self.d["kilder"]:
            b = k.get("bok") or {}
            alle = ([b["digital"]] if "digital" in b else []) + b.get("digital_flere", [])
            self.assertEqual(len({x["url"] for x in alle}), len(alle), k["id"])
            for x in alle:
                self.assertEqual(len(ord_["dig_" + x["tilgang"]]), 5)

    def test_steder_og_personer_i_artiklene_staar_i_oversiktene(self):
        self.assertEqual(usm.mangler_i_oversiktene(self.d), [])

    def test_ordlisten_har_lang_forklaring_paa_fem_sprak(self):
        for x in self.d["ordliste"]:
            self.assertTrue(all(len(x["mer"]["tekst"][k]) > 100 for k in ("no", "da", "sv", "en", "de")), x["id"])

    def test_begreper_har_fem_sprak_og_kjente_sider(self):
        historie = {"historie-" + x["id"] for x in self.d["historie"]["deler"]}
        for b in json.loads((usm.ROT / "data/begreper.json").read_text(encoding="utf-8")):
            self.assertEqual(list(b["ord"]), ["no", "da", "sv", "en", "de"], b["id"])
            self.assertTrue(b["side"] in usm.TEMASIDER or b["side"] in historie, b["side"])

    def test_ingen_tekst_bygger_paa_uleste_papirboker(self):
        bok = next(k["id"] for k in self.d["kilder"] if k.get("bok") and k["tilgang"] == "ikke_lest")
        self.d["krig"]["deler"][0]["avsnitt"][0]["kilder"] = [bok]
        self.assertTrue(any("papirbok" in x for x in usm.kontroller(self.d)))

    def test_trygg_bruk_er_ikke_med_foer_fagperson_har_sjekket(self):
        if "tryggbruk" not in self.d:
            self.skipTest("siden er ikke med i denne kopien")
        for k in self.d["kilder"]:
            k["status"] = "approved"
        for ut in (usm.bare_godkjent(self.d), usm.uten_trygg_bruk(self.d)):
            self.assertNotIn("tryggbruk", ut)
            self.assertNotIn("meti-asbest-2005", json.dumps(ut))

    def test_sider_uten_fagsjekk_er_ikke_med_i_det_aapne(self):
        for s in usm.FAGSJEKK:
            if s not in self.d:
                self.skipTest("siden er ikke med i denne kopien")
            self.assertFalse(usm.les("data/publisering.json")["fagsjekk"][s]["ok"])
            self.assertNotIn(s, usm.bare_godkjent(self.d))
            self.assertNotIn(s, usm.uten_usjekkede(self.d))

    def test_kilde_paa_vent_teller_ikke_som_godkjent(self):
        k = next(k for k in self.d["kilder"] if k["status"] == "approved")
        k["status"] = "on_hold"
        self.assertEqual(usm.kontroller(self.d), [])
        self.assertNotIn(k["id"], [x["id"] for x in usm.bare_godkjent(self.d)["kilder"]])

    def test_sommer_og_tilbehor_viser_bare_godkjente_kilder(self):
        ukontrollert(self.d["kilder"])
        ut = usm.bare_godkjent(self.d)
        self.assertEqual([y for x in ut["sommer"]["grupper"] for y in x["sommer"]] + [y for x in ut["tilbehor"]["deler"] for y in x["avsnitt"]], [])
        self.d["sommer"]["grupper"][0]["sommer"][0]["figur"] = '<svg xmlns="http://www.w3.org/2000/svg"><script/></svg>'
        self.assertTrue(any("ikke er tillatt" in x for x in usm.kontroller(self.d)))

    def test_fabrikkene_har_kilde_for_hvert_aar(self):
        kilder = {k["id"] for k in self.d["kilder"]}
        self.assertEqual(usm.kontroller_fabrikker(self.d, kilder), [])
        ukontrollert(self.d["kilder"])
        self.assertEqual(usm.bare_godkjent(self.d)["fabrikker"], [])
        self.d["fabrikker"][0]["fra"]["kilder"] = ["finnes-ikke"]
        self.d["fabrikker"][1]["fra"]["aar"] = "1845"
        self.assertEqual(len(usm.kontroller_fabrikker(self.d, kilder)), 2)

    def test_tidslinjen_lenker_til_steder_som_finnes(self):
        self.assertEqual(usm.kontroller_tidslinje(self.d), [])
        self.d["historie"]["tidslinje"][0]["til"] = "maskin-finnes-ikke"
        self.assertEqual(len(usm.kontroller_tidslinje(self.d)), 1)

    def test_utkastet_stopper_ved_avviste_kilder(self):
        for status, kode in (("rejected", 1), ("unchecked", 0)):
            with tempfile.TemporaryDirectory() as mappe:
                for navn in ("data", "schema", "web"):
                    shutil.copytree(ROT / navn, Path(mappe) / navn)
                shutil.copy(ROT / "VERSION", mappe)
                kilder = [dict(k, status="unchecked", avvist_grunn="", kontrollert_dato="") if k["status"] == "rejected" else k for k in usm.les("data/kilder.json")]
                if status == "rejected":
                    kilder[0].update(status=status, avvist_grunn="HEMMELIG GRUNN", kontrollert_dato="2026-12-28")
                (Path(mappe) / "data/kilder.json").write_text(usm.dumps(kilder), encoding="utf-8")
                r = subprocess.run([sys.executable, str(ROT / "tools/usm.py"), "utkast"], env={**os.environ, "USM_ROT": mappe}, capture_output=True, text=True)
                self.assertEqual(r.returncode, kode, r.stderr)
                self.assertEqual((Path(mappe) / "docs/index.html").exists(), kode == 0)
                if kode == 0:
                    tekst = (Path(mappe) / "docs/index.html").read_text(encoding="utf-8")
                    raad = [x[s] for x in usm.les("data/sikkerhet.json")["stoppregel"] for s in x] + [x for k in ("stopp_kort", "trygg_i") for x in usm.les("web/ui.json")[k]]
                    self.assertEqual([x for x in raad if x in tekst], [])

    def test_tegningene(self):
        t = self.d["tegninger"]
        self.assertFalse(set(t["modeller"]) & set(t["kortnavn"]))
        for i, x in t["modeller"].items():
            self.assertIn(">" + x["navn"] + "</text>", x["svg"], i)
        for daarlig in ("<script/>", '<path onload="x"/>', '<image href="x"/>', "<path"):
            d = copy.deepcopy(self.d)
            d["tegninger"]["modeller"]["pfaff-90"]["svg"] = '<svg xmlns="http://www.w3.org/2000/svg">' + daarlig + "</svg>"
            self.assertTrue(usm.kontroller(d), daarlig)

    def test_referanser_i_apa7(self):
        regler = usm.les("data/apa.json")
        ref = {k["nr"]: r for k, r in zip(self.d["kilder"], usm.apa.alle(self.d["kilder"], regler).values())}
        self.assertTrue(all(r["t"] for r in ref.values()))
        self.assertEqual(("Casson, M., & Godley, A.", "2007", "44", "7", "1064–1077"), tuple(ref[1756][x] for x in "favhs"))
        self.assertTrue(ref[1756]["l"].startswith("https://doi.org/10."))
        self.assertEqual("de la Cruz-Fernández, P. A.", ref[785]["f"])
        self.assertNotIn("l", ref[803])  # trykte bøker får ingen lenke til en katalog
        self.assertEqual(["forfatter", "år", "tittel"], usm.apa.mangler(ref[201]))

    def test_referanser_finner_ikke_paa_noe(self):
        # Årstallet i referansen skal alltid stå i kildens egne data. Unntakene står under «poster» i data/apa.json.
        poster = usm.les("data/apa.json")["poster"]
        for k, r in zip(self.d["kilder"], usm.apa.alle(self.d["kilder"], usm.les("data/apa.json")).values()):
            if r.get("a") and "a" not in poster.get(k["id"], {}):
                self.assertTrue(set(re.findall(r"\d{4}", r["a"])) <= set(re.findall(r"\d{4}", k["utgitt"] + k["utgiver"] + k["tittel"])) or "–82" in k["utgiver"], k["id"])

    def test_nye_kilder_faar_neste_nummer(self):
        self.assertTrue(all(k["nr"] // 100 % 10 == usm.GRUPPE[k["ressurstype"]] for k in self.d["kilder"]))
        self.assertEqual(usm.neste_nummer(4, [401, 415, 502]), 416)
        self.assertEqual(usm.neste_nummer(1, []), 101)
        self.assertEqual(usm.neste_nummer(1, [101, 199]), 1100)

    def test_feil_oppdages(self):
        def endret(f):
            d = copy.deepcopy(self.d)
            ukontrollert(d["kilder"])
            f(d)
            return " ".join(usm.kontroller(d))
        self.assertIn("KI kan ikke", endret(lambda d: d["kilder"][0].update(status="approved", kontrollert_av="Claude", kontrollert_dato="2026-12-28")))
        self.assertIn("uten navn og dato", endret(lambda d: d["kilder"][0].update(status="approved")))
        self.assertIn("uten årsak", endret(lambda d: d["kilder"][0].update(status="rejected")))
        self.assertIn("feil format", endret(lambda d: d["kilder"][0].update(url="javascript:alert(1)")))
        self.assertIn("ukjent kilde", endret(lambda d: d["maskiner"][0]["belegg"]["aar"].update(kilder=["finnes-ikke"])))
        self.assertIn("bekreftet uten", endret(lambda d: d["maskiner"][0]["belegg"]["aar"].update(nivaa="bekreftet")))
        self.assertIn("er brukt av", endret(lambda d: d["kilder"][1].update(nr=d["kilder"][0]["nr"])))
        self.assertIn("hører ikke til", endret(lambda d: d["kilder"][0].update(nr=199)))
        self.assertIn("ukjent felt", endret(lambda d: d["maskiner"][0].update(eier_adresse="x")))


class Innsending(unittest.TestCase):
    def test_innsending(self):
        i = usm.les("data/innsending.json")
        self.assertEqual(usm.kontroller_innsending(i), [])
        def endret(f):
            x = copy.deepcopy(i)
            f(x)
            return " ".join(usm.kontroller_innsending(x))
        self.assertIn("e-postadresse", endret(lambda x: x["skjema"].update(no="https://example.org/?til=a@example.org")))
        self.assertIn("https", endret(lambda x: x["skjema"].update(no="http://example.org/f")))
        self.assertIn("leverandor", endret(lambda x: x["skjema"].update(no="https://example.org/f")))
        self.assertIn("filtype", endret(lambda x: next(f for f in x["felt"] if f["id"] == "bilder")["filer"]["typer"].append("svg")))


class Offentlig(unittest.TestCase):
    def godkjent(self, *ider):
        d = usm.last()
        for k in ukontrollert(d["kilder"]):
            if k["id"] in ider:
                k.update(status="approved", kontrollert_av="Test Person", kontrollert_dato="2026-12-28")
        return d

    def test_ingenting_uten_godkjenning(self):
        ut = usm.bare_godkjent(self.godkjent())
        self.assertEqual((ut["maskiner"], ut["kilder"], list(usm.raadliste(ut["raad"]))), ([], [], []))

    def test_omtale_krever_godkjente_kilder(self):
        def elna(*ider):
            return next(m for m in usm.bare_godkjent(self.godkjent(*ider))["maskiner"] if m["id"] == "elna-1-grasshopper")["omtale"]
        self.assertEqual(len(elna("needlebar-elna", "fulls-casas-2024")["historie"]), 3)
        self.assertEqual(len(elna("needlebar-elna")["historie"]), 2)
        self.assertEqual(elna("ismacs-elna-1"), {"historie": [], "spesielt": []})
        d = copy.deepcopy(usm.last())
        next(m for m in d["maskiner"] if m["omtale"]["historie"])["omtale"]["historie"][0]["kilder"] = ["ssi-15"]
        self.assertIn("må også stå ved en opplysning", " ".join(usm.kontroller(d)))

    def test_ikke_godkjent_lekker_ikke(self):
        d = self.godkjent("singer-201k-manual-no")
        for k in d["kilder"]:
            if k["id"] == "ssi-201":
                k.update(status="rejected", avvist_grunn="HEMMELIG GRUNN", kontrollert_dato="2026-12-28")
        side = usm.html(usm.bare_godkjent(d), "offentlig")
        self.assertIn("singer-201-user-manual-no", side)
        for k in d["kilder"]:
            if k["status"] != "approved":
                self.assertNotIn('"' + k["id"] + '"', side)
                self.assertNotIn(json.dumps(k["hva_kilden_skrev"]["no"], ensure_ascii=False), side)
        self.assertNotIn("HEMMELIG GRUNN", side)
        m = usm.bare_godkjent(d)["maskiner"][0]
        self.assertEqual(m["id"], "singer-201k")
        self.assertIsNone(m["aar_fra"])
        self.assertEqual(m["spolesystem"], "")
        self.assertEqual(m["naal_flat_side"], "venstre")
        self.assertNotIn("merknad", m["belegg"].get("griper", {}))

    def test_stikkord_regnes_ut_og_bare_godkjente_blir_med_ut(self):
        d = usm.last()
        grupper, per = usm.stikkord(d)
        navn = {o["id"]: o["navn"] for g in grupper for o in g["ord"]}
        self.assertEqual(set(per), {k["id"] for k in d["kilder"]})
        self.assertTrue({i for l in per.values() for i in l} <= set(navn))
        self.assertTrue(all(set(n) == set(usm.SPRAAK) and all(n.values()) for n in navn.values()))
        k = copy.deepcopy(d["kilder"][0])
        k.update(id="ny-kilde", tittel="Singer 28", status="approved")
        k["hva_kilden_skrev"]["no"] = "Laget 1912–1931 med håndsveiv, uten motor. Zigzagsøm er ikke nevnt."
        d["kilder"].append(k)
        ny = usm.stikkord(d)[1]["ny-kilde"]
        self.assertTrue({"merke-singer", "haandsveiv", "tid-1910", "tid-1920", "tid-1930"} <= set(ny))
        self.assertFalse({"motor", "zigzag", "tid-1940"} & set(ny))
        k["status"] = "unchecked"
        self.assertNotIn("ny-kilde", usm.stikkord(usm.bare_godkjent(d))[1])

    def test_stikkord_varsler_og_stopper_feil(self):
        d = usm.last()
        k = copy.deepcopy(d["kilder"][0])
        k.update(id="tom", tittel="Katalog", sammendrag=None)
        k["hva_kilden_skrev"]["no"] = "Innholdet er ikke lest."
        d["kilder"].append(k)
        self.assertIn("tom", usm.uten_emneord(d))
        r = usm.les("data/stikkord.json")
        r["grupper"][0]["ord"][0]["finn"] = "("
        r["legg_til"]["tom"] = ["finnesikke"]
        self.assertEqual(len(usm.kontroller_stikkord(r, {})), 2)


class Kommandoer(unittest.TestCase):
    def setUp(self):
        self.mappe = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.mappe)
        for n in ("data", "schema", "web"):
            shutil.copytree(ROT / n, self.mappe / n)
        shutil.copy(ROT / "VERSION", self.mappe)
        f = self.mappe / "data/kilder.json"
        f.write_text(json.dumps(ukontrollert(json.loads(f.read_text("utf-8")))), encoding="utf-8")

    def kjor(self, *a):
        return subprocess.run([sys.executable, str(ROT / "tools/usm.py"), *a], env={**os.environ, "USM_ROT": str(self.mappe)}, capture_output=True, text=True, encoding="utf-8")

    def avgjorelse(self, **k):
        a = dict(id="singer-201k-manual-no", status="approved", navn="Test Person", dato="2026-12-28", grunn="", sjekket={x: True for x in ("fakta", "sikkerhet", "kobling", "rettigheter", "presisjon")})
        a.update(k)
        f = self.mappe / "a.json"
        f.write_text(json.dumps({"type": "usm-avgjorelser", "avgjorelser": [a]}), encoding="utf-8")
        return self.kjor("avgjorelser", str(f))

    def test_redaktorens_tekst_er_laast(self):
        raa = (self.mappe / "data/historie.json").read_text("utf-8")
        x = json.loads(raa)["deler"][0]["avsnitt"][0]["tekst"]
        rid = usm.hashlib.sha1(("historie|" + x["no"]).encode("utf-8")).hexdigest()[:10]

        def inn(**k):
            a = dict(rid=rid, spraak="no", ttid=5, dato="2026-12-29", tekst={"tekst": "Min egen tekst fra 1901."}, angret=False, valg="", ny_kilde="")
            (self.mappe / "t.json").write_text(json.dumps({"type": "usm-tekster", "tekster": [dict(a, **k)]}), encoding="utf-8")
            return self.kjor("rettelser", str(self.mappe / "t.json"))
        r = inn()
        self.assertEqual(r.returncode, 0, r.stderr)
        ny = (self.mappe / "data/historie.json").read_text("utf-8")
        self.assertEqual(ny, raa.replace(json.dumps(x["no"], ensure_ascii=False), '"Min egen tekst fra 1901."', 1))
        self.assertEqual(inn(valg="begrunnet", begrunnelse="Min private grunn.").returncode, 0)
        laas = (self.mappe / "data/egne_tekster.json").read_text("utf-8")
        self.assertIn('"begrunnet"', laas)
        self.assertNotIn("private grunn", laas)
        self.assertEqual(inn(valg="begrunnet", begrunnelse="Min private grunn.", begrunnelse_vis=False).returncode, 0)
        self.assertNotIn("private grunn", (self.mappe / "data/egne_tekster.json").read_text("utf-8"))
        self.assertEqual(inn(valg="begrunnet", begrunnelse="Min åpne grunn.", begrunnelse_vis=True).returncode, 0)
        self.assertIn("Min åpne grunn.", (self.mappe / "data/egne_tekster.json").read_text("utf-8"))
        self.assertEqual(inn().returncode, 0)
        self.assertNotIn("grunn.", (self.mappe / "data/egne_tekster.json").read_text("utf-8"))
        self.assertTrue(usm.kan_vises(dict(spraak="da", ttid=5, valg="begrunnet")))
        # En senere omskriving stopper bygget.
        (self.mappe / "data/historie.json").write_text(ny.replace("Min egen tekst fra 1901.", "Bedre tekst fra 1901."), encoding="utf-8")
        r = self.kjor("kontroller")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Min egen tekst fra 1901.", r.stderr)
        (self.mappe / "data/historie.json").write_text(ny, encoding="utf-8")
        # Oversettelsene følger, og en oversettelse redaktøren har rettet, røres ikke.
        self.assertEqual(inn(spraak="da", ttid=6, tekst={"tekst": "Min danske tekst."}).returncode, 0)
        sv = [dict(rid=rid, spraak="no", ttid=5, kontroll={"status": "stemmer"}, oversatt={"tekst": {"da": "NEI", "sv": "Min text.", "en": "My text.", "de": "Mein Text."}})]
        (self.mappe / "s.json").write_text(json.dumps(sv), encoding="utf-8")
        r = self.kjor("svar", str(self.mappe / "s.json"))
        self.assertEqual(r.returncode, 0, r.stderr)
        t = json.loads((self.mappe / "data/historie.json").read_text("utf-8"))["deler"][0]["avsnitt"][0]["tekst"]
        self.assertEqual(t, {"no": "Min egen tekst fra 1901.", "da": "Min danske tekst.", "sv": "Min text.", "en": "My text.", "de": "Mein Text."})
        # En endring redaktøren ber om, bytter bare det ene ordet og tåler at den gamle teksten hentes inn igjen.
        be = [dict(rid=rid, spraak="no", ttid=50, bytt={"no": [["1901", "1902"]], "de": [["Mein", "Unser"]]}, kontroll={"status": "stemmer"})]
        (self.mappe / "b.json").write_text(json.dumps(be), encoding="utf-8")
        r = self.kjor("bestilt", str(self.mappe / "b.json"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(inn().returncode, 0)
        t = json.loads((self.mappe / "data/historie.json").read_text("utf-8"))["deler"][0]["avsnitt"][0]["tekst"]
        self.assertEqual((t["no"], t["de"], t["en"]), ("Min egen tekst fra 1902.", "Unser Text.", "My text."))
        self.assertEqual(inn(ttid=60).returncode, 0)
        self.assertIn("Min egen tekst fra 1901.", (self.mappe / "data/historie.json").read_text("utf-8"))
        # Angre setter alt tilbake.
        self.assertEqual(inn(spraak="da", angret=True).returncode, 0)
        self.assertEqual(inn(angret=True).returncode, 0)
        self.assertEqual(json.loads((self.mappe / "data/historie.json").read_text("utf-8")), json.loads(raa))
        self.assertNotEqual(inn(rid="0123456789").returncode, 0)

    def test_numre_og_blyant_staar_ikke_sammen(self):
        # numre() har alt med blyanten, så blyant() i tillegg gir to.
        js = (ROT / "web/app.js").read_text("utf-8")
        self.assertEqual(re.findall(r"numre\((\w+)\)[^\n]{0,60}blyant\(\1\)", js), [])

    def test_blyanten_er_bare_for_redaktoren(self):
        self.assertEqual(self.kjor("redaktor").returncode, 0)
        self.assertIn('"rid":"', (self.mappe / "dist/redaktor.html").read_text("utf-8"))
        ut = usm.html(usm.bare_godkjent(usm.uten_ventende(usm.last())), "offentlig")
        data = ut[ut.index('id="data"'):]
        for x in ('"rid":"', '"bl_endre":', '"mine":', '"egne":'):
            self.assertNotIn(x, data)

    def test_forsiden_har_fast_lenke_til_historien(self):
        """Lenken legges inn utenfor alle forsidevalgene, så ingen av dem kan ta den bort."""
        js, ui = (usm.ROT / "web/app.js").read_text("utf-8"), usm.les("web/ui.json")
        self.assertIn("legg(inh, [erForside() ? fsHistorie() : null,", js)
        self.assertIn('inn("historie", t("hist_t"))', js)
        self.assertEqual(js.count("fsHistorie()"), 2)
        self.assertEqual(ui["hist_t"][0], "Historie om symaskiner")
        self.assertEqual(ui["hist_t"], ui["historie"])

    def test_godkjenn_forst_er_bare_for_redaktoren(self):
        d = usm.last()
        ui = lambda utgave: set(json.loads(re.search(r'<script[^>]*id="data"[^>]*>(.*?)</script>', usm.html(d, utgave), re.S).group(1))["ui"])
        egne = {k for k in usm.les("web/ui.json") if k.startswith("gf_")} | {"forst", "til_forst"}
        self.assertLessEqual(egne, ui("redaktor"))
        self.assertFalse(egne & (ui("utkast") | ui("offentlig")))

    def test_offentlig_sperres_til_alt_er_klart(self):
        r = self.kjor("offentlig")
        self.assertEqual(r.returncode, 1)
        self.assertIn("elektrofaglig", r.stderr)
        self.assertFalse((self.mappe / "dist/urtica-opensewingmachines.html").exists())

    def test_hele_veien_til_offentlig(self):
        self.assertEqual(self.avgjorelse().returncode, 0)
        ok = dict(ok=True, navn="Test Person", dato="2026-12-28")
        (self.mappe / "data/publisering.json").write_text(json.dumps(dict(elektrofaglig_godkjent=ok, dsb_avklart=ok, oversettelse_en_kontrollert=ok, oversettelse_da_kontrollert=ok, oversettelse_sv_kontrollert=ok, oversettelse_de_kontrollert=ok, kontaktadresse="test@example.org")), encoding="utf-8")
        r = self.kjor("offentlig")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.mappe / "dist/SHA256SUMS").exists())

    def test_fargetidslinjen_stopper_feil(self):
        del_ = next(x for x in usm.les("data/design.json")["deler"] if x["id"] == "fargelinje")
        rad = next(y for y in del_["avsnitt"] if "spor" in y)
        self.assertEqual(usm.kontroller_fargerad("rad", rad, del_), [])
        for feil in ({"spor": "ukjent"}, {"farger": ["red"]}, {"monster": "enten", "farger": ["#ffffff"]}, {"perioder": []}, {"perioder": [{"fra": 1960, "til": 1950}]}, {"perioder": [{"fra": 1960, "til": 2020}]}, {"tekst": {"no": "Svart"}}):
            self.assertTrue(usm.kontroller_fargerad("rad", {**rad, **feil}, del_), feil)

    def test_avslaatt_kilde_skjuler_bare_avsnittene_sine(self):
        d = {"kilder": [{"id": "a", "status": "on_hold", "avvist_grunn": usm.AV_GRUNN}, {"id": "b", "status": "approved"}],
             "maskiner": [{"artikkel": {"avsnitt": [{"kilder": ["a", "b"]}, {"kilder": ["b"], "figur": {"kilder": ["a"]}}]}}]}
        usm.merk_avslaatte(d)
        f = d["maskiner"][0]["artikkel"]
        usm.uten_valgfrie_i(f, lambda x: "a" not in x["kilder"])
        self.assertEqual(f["avsnitt"], [{"kilder": ["b"]}])

    def test_roede_kilder_brukes_ikke_i_tekstene(self):
        gammel = usm.roede
        usm.roede = lambda: {"r"}
        try:
            d = {"kilder": [{"id": "r", "status": "approved"}, {"id": "b", "status": "approved"}],
                 "maskiner": [{"artikkel": {"avsnitt": [{"kilder": ["r", "b"]}, {"kilder": ["b"]}]}}]}
            usm.merk_avslaatte(d)
            usm.uten_valgfrie_i(d["maskiner"][0]["artikkel"], lambda x: "r" not in x["kilder"])
            self.assertEqual(d["maskiner"][0]["artikkel"]["avsnitt"], [{"kilder": ["b"]}])
            self.assertEqual(len(d["kilder"]), 2)
        finally:
            usm.roede = gammel
        d = usm.bare_godkjent(usm.last())
        rode = usm.roede()
        self.assertTrue(rode & {k["id"] for k in d["kilder"]}, "røde kilder skal stå i kildelisten")
        self.assertFalse([m["id"] for m in d["maskiner"] for b in m["belegg"].values() if set(b["kilder"]) & rode])

    def test_oppsummering_og_trafikklys(self):
        alle = lambda s: dict.fromkeys(usm.SPRAAK, s)
        ok = {"resymeer": {"a": {"tekst": alle("ord " * 170), "ord_kilde": 900, "hele": False}}, "vurderinger": {"a": {"lys": "gul", "kommentar": alle("Uenige."), "dato": ""}}}
        self.assertEqual(usm.kontroller_omtaler(ok, {"a"}), [])
        self.assertTrue(usm.kontroller_omtaler(ok, {"b"}))
        for d in ({"resymeer": {"a": {"tekst": alle("ord " * 181), "ord_kilde": None, "hele": False}}, "vurderinger": {}}, {"resymeer": {}, "vurderinger": {"a": {"lys": "lilla", "kommentar": alle("x")}}}):
            self.assertTrue(usm.kontroller_omtaler(d, {"a"}))

    def test_lesning_av_kilder(self):
        k = dict.fromkeys(usm.SPRAAK, "Bare deler er lest.")
        self.assertEqual(usm.kontroller_lesning({"kommentarer": [k], "kilder": {"a": [None, 0, 0], "b": [83, 1, 0]}}, {"a", "b"}), [])
        for x in ([101, 0, 0], [None, 1, 0], [50, 0, 1], ["50", 0, 0]):
            self.assertTrue(usm.kontroller_lesning({"kommentarer": [k], "kilder": {"a": x}}, {"a"}))
        self.assertTrue(usm.kontroller_lesning({"kommentarer": [k], "kilder": {"b": [None, 0, 0]}}, {"a"}))
        self.assertTrue(usm.kontroller_lesning({"kommentarer": [{"no": "Bare norsk."}], "kilder": {}}, {"a"}))

    def test_omregning_av_priser(self):
        ok = {"no": {"Den kostet 313 mark.": [[19, " (ca. 530 kr i 1949, ca. 14 000 kr i 2025)", ["a"]]]}}
        self.assertEqual(usm.kontroller_omregning(ok, {"a"}), [])
        self.assertTrue(usm.kontroller_omregning(ok, {"b"}))
        self.assertTrue(usm.kontroller_omregning({"no": {"Kort.": [[19, " (ca. 1 kr i 2025)", ["a"]]]}}, {"a"}))

    def test_angret_avgjorelse(self):
        self.assertEqual(self.avgjorelse().returncode, 0)
        self.assertEqual(self.avgjorelse(status="unchecked", sjekket={}).returncode, 0)
        k = next(k for k in json.loads((self.mappe / "data/kilder.json").read_text("utf-8")) if k["id"] == "singer-201k-manual-no")
        self.assertEqual((k["status"], k["kontrollert_av"], k["kontrollert_dato"]), ("unchecked", "", ""))

    def test_avgjorelser_avvises(self):
        self.assertEqual(self.avgjorelse(navn="ChatGPT").returncode, 1)
        self.assertEqual(self.avgjorelse(sjekket={"fakta": True}).returncode, 1)
        self.assertEqual(self.avgjorelse(id="ukjent").returncode, 1)
        self.assertEqual(self.avgjorelse(status="rejected").returncode, 1)
        self.assertTrue(all(k["status"] == "unchecked" for k in json.loads((self.mappe / "data/kilder.json").read_text("utf-8"))))


if __name__ == "__main__":
    unittest.main()
