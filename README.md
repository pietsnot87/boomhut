# Boomhut

Besloten boomhut voor een kring van gezinnen: kinderen oefenen er met berichten, delen en reageren, met ouders
erbij. Gebouwd op **Henk Basis 0.38.0** (skill henk-apps). Wat de app is en wat er nog komt: `docs/project.md` en
`docs/todo.md`. Op server-bob neerzetten en bijwerken: `docs/opdrachten/`.

Eigen in Boomhut: de boom als startscherm (`scripts/maak_boom.py`, zie docs/project.md, Ontwerp), Wie woont er?,
Mijn blaadje, rollen Kind < Volwassene < Ouder, `account-maken` in het beheerscript.

Hieronder de README van Henk Basis: wat de basis meebrengt en hoe het werkt.

---

## Henk Basis

Stand: 2026-11-06, versie 0.2.0, 77 tests. Toegankelijkheid gecontroleerd volgens WCAG 2.1 AA (axe-core: 0 meldingen).

## Wat zit erin

**Kern (deel 1)**
- Naam op één plek: `app/config.py` (volle naam, korte naam, technische naam, ondertitel)
- Kop met hoofdmenu (laptop) en drie rondjes: ⓘ, tandwiel, account. Onderbalk op de telefoon met + en Meer
- Weergave: tekstgrootte (3 standen) en licht/donker/auto, meteen toegepast en per gebruiker bewaard
- Eén stylesheet met tokens en Nederlandse componenten, zelf gehoste letters, stijlgids onder Beheer, SVG-iconen
- Terug-link met spoor per tabblad en herstel van de scrollpositie
- Meldingen: toast bij gelukt, vaste melding bij een `Fout`, ingevulde velden blijven bewaard
- Filters voor lijsten: `filterbalk` (op de telefoon inklapbaar), `kiezer` (meer dan één waarde, zoeken en chips) en
  `keuzeknoppen`; alles in de url, werkt ook zonder script
- Zoeken met suggesties: `zoekbalk` in de kop (telefoon: loepknop) en `kiezer` met `zoekbron` voor lange lijsten
- Ranglijst met sorteren op kolom (`sortering_uit`, `sorteerkop`, `sorteerkeuze`), `staaf`, `url_met`
- Periodekeuze met kalenderjaar en eigen bereik (`periode_uit`, `periodekeuze`), `segment`, `url_velden`
- Statistiekkaarten (`statkaart`) met verschil en link
- Detailkop (`detailkop`) voor detailpagina's: beeld, chips, link, uitklaptekst
- SQLite (WAL) met genummerde migraties (`app/migraties.py`), tabel instellingen, `tijd.py`, cachebusting

**Gebruikers en beheer (deel 2)**
- Accounts met uitnodigings- en herstellinks (alleen een hash in de database, 7 dagen, eenmalig)
- Sessieversie: nieuw wachtwoord, blokkade of "overal uitloggen" logt alle andere apparaten uit
- Rem op inloggen (10 per naam, 30 per adres, per 15 minuten), CSRF op elk formulier, rollen als rangorde
- Beheer: gebruikers, activiteitenlog, prullenbak (zacht verwijderen), stijlgids, beheerscript als noodingang

**Draaien en vinkjes (deel 3)**
- Docker: `Dockerfile`, `docker-compose.yml` (code als alleen-lezen volume), `env.voorbeeld`, gezondheidscheck `/gezond`
- Dagkopie van de database in `data/backups/` (30 dagen), manifest uit de config, `scripts/maak_iconen.py`
- "Wat is er nieuw": berichten uit `app/nieuws.md` komen er bij het opstarten vanzelf bij; beheerders kunnen ook
  zelf schrijven. Iedereen ziet een stip bij ⓘ
- Vinkjes in `.env`: `TOEVOEGEN`, `GEDEELDE_LOGIN`, `VERSIES`, `OFFLINE`, `PLAATJESCODE` (inloggen met 4 plaatjes en
  een ouder die goedkeurt; voor apps met jonge kinderen, zie `app/plaatjescode.py`)

## Een nieuwe app maken

1. Kopieer deze repo naar een nieuwe (privé) repo met de technische naam, bijv. `nightbites`. Laat `docs/besluiten.md`
   weg: dat blijft alleen hier. De app krijgt een eigen `docs/` met `project.md`, `todo.md`, `log.md` en `opdrachten/`.
2. `app/config.py`: naam, ondertitel, standaard vinkjes, en `VERSIE = "0.1.0"` (`BASIS_VERSIE` laten staan; besluit 18). Kleur: in `stijl.css` alleen `--accent` en `--accent-tekst` (licht én
   donker) aanpassen; hover, zacht, gelukt en focus worden afgeleid. Houd `KLEUR_ACCENT`/`KLEUR_ACHTERGROND` in de config gelijk.
   Controleer met `pytest tests/test_toegankelijkheid.py` of het contrast nog klopt.
3. Lettertypes: vervang de bestanden in `app/static/fonts/` en de `@font-face`-regels bovenin `stijl.css`.
4. Icoon: zet `app/static/iconen/icoon.svg` neer en draai `python scripts/maak_iconen.py`.
5. Vervang het voorbeeldonderdeel (`routes_voorbeeld.py`, `voorbeeld_*.html`, migratie 002) door het eerste echte
   onderdeel. Nieuwe tabellen = nieuwe migratie onderaan; een bestaande migratie pas je nooit aan.
6. Iets dat je kunt verwijderen: kolommen `verwijderd` + `verwijderd_door` en een regel in `prullenbak.SOORTEN`.
7. Rollen erbij? Pas `ROLLEN` en `ROL_NAAM` in `gebruikers.py` aan (laag naar hoog).

## Verbeteringen aan de basis

Wat er per versie bij kwam, staat in `CHANGELOG.md`. Een app is een kopie, geen afhankelijkheid: verbeteringen
neem je bewust over. Hoe iets uit een app in de basis komt, staat in `CLAUDE.md`.

## Op de server zetten

    mkdir -p data && cp env.voorbeeld .env            # .env invullen: naam, POORT, BASIS_URL, SECRET_KEY
    docker compose up -d --build
    docker compose exec app python -m app.beheer beheerder-maken "Henk Haan" henk.haan
    # of, met GEDEELDE_LOGIN=1:  docker compose exec app python -m app.beheer gedeelde-login

Open de link die het script geeft en kies een wachtwoord. Daarna:
- Code bijgewerkt: `docker compose restart`. `.env` gewijzigd: `docker compose up -d --force-recreate`.
- Extern bereikbaar: DSM-proxy + certificaat (skill malusnas-thuisnetwerk), daarna `COOKIE_SECURE=1`.
- **Backup buiten de host**: de hele map (met `data/`) in Hyper Backup of de nachtelijke rsync. De dagkopie in
  `data/backups/` beschermt tegen fouten, niet tegen een kapotte schijf.
- `data/` hoort op een lokale schijf, nooit op NFS. Op de NAS: de map in `container_manager`.

## Lokaal proberen en testen

    pip install -r requirements-test.txt
    DATA=./data COOKIE_SECURE=0 python -m app.beheer beheerder-maken "Henk Haan" henk.haan
    DATA=./data COOKIE_SECURE=0 flask --app wsgi run
    pytest
