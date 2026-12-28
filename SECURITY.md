# Sikkerhet

- HTML-filen gjør ingen nettverkskall. En Content Security Policy blokkerer dem.
- All tekst settes inn som tekst, aldri som HTML. Lenker må starte med http:// eller https://.
- Avgjørelser som hentes inn, kontrolleres for størrelse, format og lengde.
- CSV-celler som kan tolkes som formler, nøytraliseres.
- Nettleserlagring brukes bare når brukeren krysser av for det.

Feil som gjelder strøm eller brannfare, skal rettes først. Kontaktadressen settes i `data/publisering.json` før første publisering.
