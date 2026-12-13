# Boomhut — log

Nieuwste bovenaan. De sessies van vóór de repo staan in het claude.ai-project Boomhut (archief).

## 2026-12-13 — stap 2: inloggen met plaatjes (0.2.0)
- Schets "Inloggen met plaatjes" (7 schermen) in het canvas; scriptfout daarin hersteld. Henk koos 1A 2A 3A.
- Eerst in henk-basis gebouwd: **0.39.0**, vinkje `PLAATJESCODE` (besluit 29: alles wat kan naar de basis; de keuzes
  voor inloggen met plaatjes). 24 tests, schermafbeeldingen 390/1100 licht/donker, ook het wachten tot een ouder
  goedkeurt (vernieuwt vanzelf).
- Overgenomen in Boomhut (`BASIS_VERSIE` 0.39.0, `VERSIE` 0.2.0) met een eigen set plaatjes uit de boom, het plankje
  ook vóór het inloggen, en een rood stipje op je blaadje als een kind op je wacht. 277 tests groen.
- Gijs omgezet naar plaatjescode en heeft zijn plaatjes gekozen (Henk, 2026-12-13).
- Op bob bijgewerkt naar 0.2.0 (opnieuw gebouwd voor segno, healthy). `PLAATJESCODE` staat niet in `.env` op bob;
  hij staat standaard aan in Boomhut.

## 2026-12-12 — op bob gezet
- Claude Code op bob heeft `op-bob-zetten.md` uitgevoerd: Boomhut 0.1.0 draait op http://192.168.2.8:8087 (healthy,
  `/gezond` ok). Eigen alleen-lezen token in `~/.config/git/boomhut-token`, zoals bij heerd; nieuwe `SECRET_KEY`.
- Accounts Henk (ouder) en Gijs (kind) gemaakt, links aan Henk gegeven. Op 2026-12-13 hebben ze allebei ingelogd.
- Backup: `/usr/local/bin/backup-server-bob.sh` rsynct heel `/home/henk/docker/` naar de NAS (slaat alleen `*/db/`
  over), dus `boomhut/data/` gaat mee.
- Schets "Inloggen met plaatjes" (7 schermen) in het canvas gezet; wacht op Henks keuzes.
- Let op: de token stond even in de chat; hij kan alleen boomhut lezen. Henk kan hem vervangen.

## 2026-12-11 — repo en stap 1: de boom draait
- Besloten: alle basis-kandidaten gaan naar henk-basis (basis eerst); eerst alleen ons gezin (Henk ouder, Gijs kind);
  direct op server-bob, niet eerst op de NAS; Gijs logt voorlopig in met een wachtwoord dat Henk één keer intypt (1A);
  voorlopig alleen thuis bereikbaar via http://192.168.2.8:8087 (2A).
- Repo `boomhut` gestart vanaf Henk Basis 0.38.0. Voorbeeldonderdeel weg (migratie 007 gooit de tabel weg), rollen
  Kind < Volwassene < Ouder, accentkleur schorsbruin.
- Startscherm: de schets omgezet met `scripts/maak_boom.py` (158 klassen, 8 templates: breed/smal × 4 seizoenen).
  Seizoen volgt de kalender. Houten menu uit de schets weggelaten (de basis heeft al een menu).
- Wie woont er? als dialoog (uil) en pagina; Mijn blaadje (gebruikersnaam + kleur).
- Henk: geen menu, alles in de tekening (het is voor kinderen). Kop en onderbalk weg voor bewoners; eigen blaadje
  rechtsboven in de boom als ingang naar Mijn blaadje, nieuws en uitloggen; houten plankje "Naar de boom" op de andere
  pagina's; beheer houdt het gewone menu.
- Beheerscript: `account-maken`. Opdrachten `op-bob-zetten.md` en `bijwerken.md`.
- Tests: 251 groen (tests van het voorbeeldonderdeel, de prullenbak en versies vervangen of weg; er is nog niets om
  te verwijderen of te versioneren). Schermafbeeldingen 390/1100, licht/donker, alle seizoenen en de dialoog: geen
  zijwaarts schuiven, geen scriptfouten.
