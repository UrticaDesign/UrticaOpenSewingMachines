# UrticaOpenSewingMachines

Oppslagsverk for gamle symaskiner som kjører i nettleseren uten nett. Det hjelper deg å finne ut hvilken maskin du har, og hvilken nål og spole den trenger.

> [!WARNING]
> **Dette er et utkast.** Rådene om strøm er ikke med i generatoren, fordi ingen fagperson har godkjent dem ennå. Ikke alle kilder og oversettelser er kontrollert. Har maskinen motor, lys eller ledning, ikke koble den til strøm før en fagperson har kontrollert den.

> [!WARNING]
> **This is a draft.** The advice on electricity is left out of the generator, because no qualified person has approved it yet. Not all sources and translations have been checked. If the machine has a motor, light or cord, do not connect it to power until a qualified person has checked it.

<p align="center"><a href="https://urticadesign.github.io/UrticaOpenSewingMachines/"><img src="docs/knapp.svg" alt="Til generatoren / To the generator" width="640"></a></p>

*A reference work for old sewing machines that runs in the browser, offline. It helps you find out which machine you have, and which needle and bobbin it needs. More in [English](docs/wiki/Home-English.md).*

## Etikk

- **Menneskene bak maskinene.** En symaskin ble laget av mange mennesker på en fabrikk. Tekstene skiller mellom gründer, konstruktør, firma og fabrikk. Tvangsarbeid nevnes der vi har funnet kilder til det, for eksempel hos Pfaff og Gritzner. Oversikten er ikke fullstendig.
- **Opphavsrett.** Vi lenker til kildene og gjengir innholdet med egne ord. Bilder og bruksanvisninger kopieres ikke. Tegningene av maskinene er våre egne.
- **Personvern.** Generatoren sporer ingen og fører ingen statistikk. Skjemaet for bidrag er ikke åpnet. Når det åpner, skal bidragsyternes personopplysninger ikke publiseres.
- **Åpenhet om KI.** Tekst, data, tegninger og kode er laget med støtte fra KI. Oversettelsene er laget med KI og er ikke kontrollert av et menneske.
- **Mennesker avgjør.** Et menneske godkjenner eller avviser kildene. KI godkjenner aldri en kilde. Mange kilder venter fortsatt på kontroll.
- **Ingen markedsplass.** Prosjektet selger ingenting og henter ikke inn annonser. Det er ikke tilknyttet produsentene.
- **Dette mangler.** En fagperson må godkjenne sikkerhetstekstene, og prosjektet må få en kontaktadresse for retting og fjerning.

[Ethics in English](docs/wiki/Ethics.md)

## Åpne verktøyet

Utkastet er åpent for alle på [urticadesign.github.io/UrticaOpenSewingMachines](https://urticadesign.github.io/UrticaOpenSewingMachines/). Du kan også [bygge det selv](docs/generator.md). Les mer i [wikien](https://github.com/UrticaDesign/UrticaOpenSewingMachines/wiki). Sidene rettes i `docs/wiki` og kopieres til wikien automatisk.

`data/` og `40-modeller/` viser også kilder som ikke er kontrollert. Feltet `status` på hver kilde sier om den er godkjent (`approved`) eller ikke sjekket (`unchecked`). Avviste kilder ligger i en privat liste, ikke her. Rådene om strøm i `data/` og `40-modeller/` er ikke godkjent av en fagperson. Ikke bruk dem som veiledning.

## Fra utkast til offentlig utgave

1. Åpne `dist/redaktor.html` og velg «Vis kilder» og Kilder. Les hver kilde, og godkjenn eller avvis den. KI kan ikke gjøre dette.
2. På nettsiden lagres avgjørelsene automatisk i samlingen `avgjorelser` i sidens database. Hent dem derfra før hver ny bygging. I den frittstående filen lastes de ned. Før dem inn: `python3 tools/usm.py avgjorelser avgjorelser.json`
3. Fyll ut `data/publisering.json`: elektrofaglig godkjenning, avklaring med DSB, kontroll av engelsk, dansk, svensk og tysk tekst og kontaktadresse.
4. Bygg: `python3 tools/usm.py offentlig`. Byggingen stopper og forteller hva som mangler. Alt uten godkjent kilde utelates fra filen.

## Endre innhold

Dataene ligger i `data/`. Hver maskin har én fil i `data/maskiner/`, og hver opplysning under `belegg` peker til sine kilder. Skjemaene ligger i `schema/`.

### Redaktørens egne tekster

Redaktøren kan endre tekst rett på siden med blyanten. Den teksten går alltid foran, og ingen andre skal endre den, heller ikke KI.

- `rettelser FIL.json` fører tekstene inn i dataene og skriver dem i `data/egne_tekster.json`. Den filen er låsen.
- Kontrollen stopper bygget når en låst tekst er endret eller borte. Sett da tilbake redaktørens tekst. Rediger aldri låsefilen for å komme videre.
- Mener du at en låst tekst er feil, legg det inn som forslag med `svar FIL.json`. Redaktøren velger.
- Åpne utgaver viser den forrige teksten til den nye er kontrollert mot kildene, eller redaktøren har valgt å beholde den eller begrunnet den, og til den er oversatt.
- Ber redaktøren selv om en endring i en låst tekst, gjør `bestilt FIL.json` bare det byttet og oppdaterer låsen.
- Redaktøren kan begrunne en tekst. Begrunnelsen er skjult til redaktøren velger å vise den, og `rettelser` tar bare med dem som skal vises.

### Lenker til symaskinene

Modellnavn i artiklene og på historie- og temasidene blir lenker når siden vises. Navnene står i `MODELLNAVN` i `web/app.js`. En ny symaskin må stå der, og testene stopper hvis den mangler. Teksten i dataene skal være uten slike lenker.

### Kreditering av innsendte bilder

Bidragsyteren velger om det skal stå et navn ved bildet. Kreditlinjen er alltid «Foto: navnet, CC BY 4.0» eller «Foto: anonym bidragsyter, CC BY 4.0». Er ingenting valgt, gjelder anonym. Ta aldri navnet fra e-postadressen.

### Kildenumre

Hver kilde har et fast nummer i feltet `nr`. Hundretallet viser typen:

| Nummer | Type |
|---|---|
| 101–199 | Bruksanvisninger |
| 201–299 | Service og deler |
| 301–399 | Patenter, kataloger og annonser |
| 401–499 | Museer og oppslagsverk |
| 501–599 | Nettsider, blogger, forum og video |
| 601–699 | Offentlig veiledning |
| 701–799 | Forskning, avhandlinger og studentoppgaver (krever feltet `tilgang`: hele, deler eller sammendrag) |

Legg inn en ny kilde uten `nr`, og kjør `python3 tools/usm.py nummer`. Når 199 er brukt, fortsetter bruksanvisningene på 1100. Slett aldri en kilde som har fått nummer. Avvis den i stedet, så nummeret ikke brukes om igjen.

### Referanser

Referansen til hver kilde vises i APA 7-stil og lages av dataene når siden bygges. Skriv aldri en referanse for hånd. `tools/apa.py` henter delene, og `web/app.js` setter dem sammen på det valgte språket.

- Nytt personnavn i `utgiver` føres opp under `personer` i `data/apa.json`. Ellers regnes navnet som en organisasjon. Har personen flere etternavn, skrives formen under `navneform`.
- Nye aviser og tidsskrifter føres under `tidsskrifter`, leksika under `leksika`. Ord i `utgiver` som ikke hører hjemme i referansen, føres under `utelates`.
- Er tittelen en egen beskrivelse, føres kilden under `beskrivelser`. Da står tittelen i hakeparenteser.
- Passer ikke reglene, rettes enkeltdeler under `poster`.
- Finn aldri på forfatter eller år. Mangler de, følger referansen reglene for det (`u.å.`, eller tittelen først). `python3 tools/usm.py referanser` lister kildene det gjelder.

### Når noe nytt skrives

Nye steder skal i `data/steder.json`, personer med egen side i `data/personnettverk.json`, hendelser i tidslinjen i `data/historie.json` og nye begreper i `data/begreper.json`. `usm.py kontroller` sier fra når et sted eller en person mangler. Ord som ligner stedsnavn, men ikke er det, står i `data/ikke-steder.json`.

### Stikkord

Kildene får stikkord av seg selv hver gang siden bygges. Merker, land, steder, tid, type og språk hentes fra dataene, og emnene fra reglene i `data/stikkord.json`, som leser tittelen og den norske omtalen. `kontroller` varsler når en kilde ikke har noe emneord. Legg da til en regel i `finn`, eller skriv kilden inn under `legg_til`. Et feil stikkord tas bort under `fjern`. Ordskyene teller bare godkjente kilder.

`merknad` vises alltid. Det som handler om kildene, skrives i `kildemerknad` og vises bare når kildene er slått på. Krever en lisens at opphavspersonen navngis der innholdet står, må navnet også vises når kildene er skjult.

```
python3 tools/usm.py kontroller     kontrollerer data
python3 tools/usm.py redaktor       bygger redaktørutgaven
python3 tools/usm.py utkast         bygger det åpne utkastet i docs/index.html
python3 tools/usm.py notater        lager Obsidian-notater i 40-modeller/
python3 tools/usm.py nummer         gir nye kilder nummer
python3 tools/usm.py referanser     lister referanser som mangler forfatter, år eller tittel
python3 tools/usm.py lenker         tester lenkene, krever nett
python3 -m unittest discover -s tests
```

Verktøyet trenger bare Python 3.9 eller nyere.

## Lisens

Kode: BSD 3-Clause. Egne tekster: CC BY 4.0. Egne strukturerte fakta: CC0. Se `LICENSE`, `LICENSE-CONTENT` og `THIRD_PARTY.md`.

Tekst, data og kode er laget med støtte fra KI.

## Godkjenn disse først

Siden `#forst` finnes bare i redaktørutgaven. `gfTekster` i `web/app.js` samler hver tekst med alle kildene den trenger, og `gfRegn` regner ut hvilke kilder som får fram flest ord per godkjenning. Kilder som er avvist eller på vent, foreslås aldri. Forslag der KI har lest alle kildene helt eller delvis, står først, resten under «Les disse ekstra nøye». Trygg bruk er ikke med før en fagperson har sjekket siden. En ny type side med tekst som venter på kilder, må legges til i `gfTekster`.
