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

    def test_alle_tekster_finnes_paa_fire_sprak(self):
        self.assertEqual(usm.mangler_sprak(self.d), [])
        self.assertEqual(usm.mangler_sprak(usm.les("data/innsending.json")), [])
        self.assertEqual(usm.mangler_sprak({k: v for k, v in usm.les("web/utkast.json").items() if k != "ui"}), [])
        self.assertTrue(set(usm.les("web/utkast.json")["ui"]) <= set(usm.les("web/ui.json")))
        for k, rad in {**usm.les("web/ui.json"), **{"utkast " + k: v for k, v in usm.les("web/utkast.json")["ui"].items()}}.items():
            self.assertTrue(len(rad) == 4 and all(rad), k)
            felt = [sorted(re.findall(r"\{\w+\}", x)) for x in rad]
            self.assertTrue(all(f == felt[0] for f in felt), k)

    def test_maskinene_er_med(self):
        ider = {m["id"] for m in self.d["maskiner"]}
        self.assertEqual(len(ider), 52)
        self.assertLessEqual({"elna-1-grasshopper", "singer-201k", "japansk-ha-1", "pfaff-31", "necchi-bu"}, ider)

    def test_utkastet_stopper_ved_avviste_kilder(self):
        for status, kode in (("rejected", 1), ("unchecked", 0)):
            with tempfile.TemporaryDirectory() as mappe:
                for navn in ("data", "schema", "web"):
                    shutil.copytree(ROT / navn, Path(mappe) / navn)
                shutil.copy(ROT / "VERSION", mappe)
                kilder = [k for k in usm.les("data/kilder.json") if k["status"] != "rejected"]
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
        self.assertEqual(len(elna("needlebar-elna")["historie"]), 3)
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

    def test_offentlig_sperres_til_alt_er_klart(self):
        r = self.kjor("offentlig")
        self.assertEqual(r.returncode, 1)
        self.assertIn("elektrofaglig", r.stderr)
        self.assertFalse((self.mappe / "dist/urtica-opensewingmachines.html").exists())

    def test_hele_veien_til_offentlig(self):
        self.assertEqual(self.avgjorelse().returncode, 0)
        ok = dict(ok=True, navn="Test Person", dato="2026-12-28")
        (self.mappe / "data/publisering.json").write_text(json.dumps(dict(elektrofaglig_godkjent=ok, dsb_avklart=ok, oversettelse_en_kontrollert=ok, oversettelse_da_kontrollert=ok, oversettelse_sv_kontrollert=ok, kontaktadresse="test@example.org")), encoding="utf-8")
        r = self.kjor("offentlig")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.mappe / "dist/SHA256SUMS").exists())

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
