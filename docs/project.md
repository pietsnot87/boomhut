# Boomhut — project

Stand: 2026-12-13. Werknaam; definitieve naam en icoon volgen zodra de app staat (N1a, N2a).
Gestart vanaf **Henk Basis 0.38.0** (commit 7ff0e8a); bijgewerkt naar **0.39.0** (inloggen met plaatjes, commit 96674e9). Wat er sindsdien in de basis bij kwam: `CHANGELOG.md` van henk-basis.

## Doel
Een klein, besloten sociaal netwerk waarin Gijs (8) en andere kinderen uit een vaste kring oefenen met de digitale
wereld: berichten, delen, reageren, en leren wat wel en niet veilig is. Het gaat om de kring, niet alleen om Gijs:
ook opa/oma en andere gezinnen moeten er iets aan hebben.

## Gebruikers
- Nu (besloten 2026-12-11): **alleen ons gezin**, Henk (ouder) en Gijs (kind). Andere gezinnen komen later.
- Later: een paar bevriende gezinnen, kinderen, ouders, opa's en oma's; rond de 20 mensen.
- Ouders zijn altijd betrokken. Niemand komt erin zonder uitnodiging van een ouder (beheerder maakt het account, de
  link zet alleen het wachtwoord, G2).
- Een volwassene mag geen gesprekje beginnen met andermans kind.
- Elk lid heeft een gebruikersnaam en een plaatje: nu een blaadje in een kleur met de eerste letter; later een eigen
  foto of tekening. Een foto keurt een ouder goed.
- Rollen: **Kind < Volwassene < Ouder**. Technisch `kind`, `lid`, `beheerder`: de basis controleert op `beheerder`.
  Een kind kan niet in het beheer.
- Achtergrond: Friendica is geprobeerd en paste niet; WhatsApp loopt nu via de telefoons van de ouders.

## Functies
Staat er (stap 1, versie 0.1.0):
- **De boom** als startscherm, met de seizoenen van de kalender (maart–mei lente, juni–aug zomer, sep–nov herfst,
  dec–feb winter; `?seizoen=` om een ander te bekijken). Klikbare plekken: hut, brievenbus, schommel, vogelhuisje of
  voerplank, uil, en je eigen blaadje rechtsboven.
- **Wie woont er?** (de uil): dialoog met alle bewoners als blaadjes, elke keer gehusseld; ook als pagina `/bewoners`.
- **Mijn blaadje**: gebruikersnaam (3–20 tekens, a–z, 0–9, _; uniek) en kleur van het blaadje.
- Hut, brievenbus, schommel en vogelhuisje openen nu een pagina "Hier wordt nog aan gebouwd".

Komt nog (eerste versie):
- **Prikbord** (in de hut): een wand met kaartjes. Geen tijdlijn, geen likes tellen.
- **Gesprekjes** (de brievenbus): doorlopende chats; ouders lezen zichtbaar mee. Enveloppen uit de brievenbus bij post.
- **Weekopdracht** (vogelhuisje/voerplank): elke week een opdracht.
- **Spelen** (de schommel): het rekenspel uit het dinodashboard (rekenen-api op bob).
- **Nieuw-badges**: rode bolletjes met het aantal nieuwe dingen sinds de vorige keer inloggen. De plekken in de boom
  hebben er al een plek voor (`nieuw.<plek>` in de template). Geen begroetingsbanner.

## Inloggen
- **Sinds 0.2.0 (2026-12-13)**: inloggen met plaatjes uit Henk Basis 0.39.0 staat aan (vinkje `PLAATJESCODE`,
  standaard aan in Boomhut). Eigen set van 12 plaatjes in `app/templates/_plaatjes.html` (uil, eikel, brievenbus,
  blad, appel, paddenstoel, egel, vogelhuisje, zon, sneeuwvlok, schommel, vlieger). Inlogschermen in de stijl van de
  boom (plankje met de naam, Gochi Hand). Schets: canvas, rij "Inloggen met plaatjes".
- Henk 2026-12-13, 1A 2A 3A: de **ouders van het kind** keuren goed (per kind in Beheer, "Wie keurt goed"); het kind
  typt **één keer zijn naam** en het apparaat onthoudt hem (geen rij met alle kinderen); standaard **elke dag**
  goedkeuren.
- Een ouder ziet een wachtend kind aan het rode stipje op zijn blaadje, een melding boven de boom en Goedkeuren op
  zijn plekje (`/goedkeuren`); of scant de QR-code op het scherm van het kind.
- Ontwerp (besloten 2026-11-20): inlogsoort per account, wachtwoord of plaatjescode. Kinderen beginnen met
  een plaatjescode; een ouder zet de inlogsoort om naar wachtwoord als het kind eraan toe is (richting 10–11 jaar).
  Geen leeftijd of geboortedatum opslaan.
  - Plaatjescode: 4 plaatjes in de goede volgorde uit een raster van 9–12, elke keer op een andere plek. Set plaatjes
    per app (Boomhut: uil, eikel, brievenbus enz.). Na 5 keer fout dicht tot een ouder het weer opent; de ouder ziet dat.
  - Elk half jaar een nieuwe code: de app vraagt erom, een ouder bevestigt (zonder de code te zien).
  - Ouderbevestiging met QR (ouder scant met eigen telefoon) en/of een knop Goedkeuren op afstand. Drie standen:
    *elke dag* (standaard voor kinderen), *alleen op een nieuw apparaat*, *uit*.
  - Sessie voor een kind: een dag. Elke nieuwe dag en op elk nieuw apparaat: plaatjescode + ouderbevestiging.

## Basis
Besloten 2026-12-11: **alles wat kan, gaat naar henk-basis** (besluit 16, basis eerst), daarna neemt Boomhut het over.
Zie `todo.md`, Basis-onderdelen.

## Ontwerp
- Schets: Design-canvas "Boomhut schets" (https://claude.ai/artifact/N9PAiPaM9sZmzm1nwPv8MR), artboards Main
  (1100×760) en Telefoon (390×1170). Alleen het startscherm is geschetst.
- **Bewuste afwijking van de basis**: het startscherm is een plaatje met vaste maten. `scripts/maak_boom.py` zet de
  schets (kopie in `scripts/boom_bron/`) om naar `app/templates/_boom_<breed|smal>_<seizoen>.html` en een blok
  onderaan `stijl.css` (klassen `.bs1…`, tussen `>>> boom` en `<<< boom`). Niet met de hand aanpassen: schets
  aanpassen, bron opnieuw exporteren en het script draaien. De kleuren van boom en blaadjes zijn die van het plaatje en
  blijven gelijk in licht en donker. Een script schaalt de boom naar de schermbreedte (max. 1,25×); onder 760 px de
  smalle, daarboven de brede.
- **Geen menu** (besloten 2026-12-11, het is voor kinderen): alles zit in de tekening. Op de boom geen kop en geen
  onderbalk, ook niet het houten menu uit de schets. Wat in het menu zat, staat nu in de tekening: Wie woont er? is
  de uil; je **eigen blaadje rechtsboven** (rode stip bij nieuws) opent je plekje (`/meer`) met Mijn blaadje, Wat is
  er nieuw, Over, Uitloggen en voor ouders het beheer. Andere pagina's krijgen een houten **plankje** met "Naar de
  boom" en je blaadje (`hutkop` in `_hut.html`, `hutstijl` in `base.html`). Alleen de beheerpagina's houden de kop en
  de onderbalk van de basis. Geen "Hoe werkt dit?" op de boom.
- In de smalle schets staat de zon (zomer) iets naar links (232 i.p.v. 296 px), zodat je blaadje er niet overheen valt.
- Letters van de boom: Nunito en Gochi Hand, zelf gehost. Accentkleur van de app: schorsbruin `#6E4824` (donker
  `#E3B47E`).
- Stijl: simpele game-look met echte fototexturen uit eigen foto's (schors, beukenblad, maagdenpalm, sneeuw).
  Foto's van internet of met watermerk alleen als voorbeeld, nooit ingevoegd; geen merklogo's.
- Startscherm: boom met hut op een plateau, ladder/klimlatten, schommel, uil in de stam, oranje Nederlandse brievenbus
  op een paal, vogelhuisje (lente/zomer) of voerplank (herfst/winter), hunebed op de achtergrond. Seizoenen met eigen
  lucht, grond, bladkleur en voorgrond (lente: bloesem, fiets, vlieger; zomer: zon, hangmat, badje; herfst:
  bladerhoop met hark, vuurtje, rook; winter: kale takken met sneeuw, stronk met bijl, houtstapel, vuurtje,
  sneeuwvlokken). Schommel beweegt alleen in lente/zomer; rook alleen in herfst/winter.

## Techniek
- Standaard volgens skill henk-apps: Flask, Jinja, SQLite (WAL), blueprint per onderdeel, alles in het Nederlands.
  Eigen onderdelen: `app/boom.py`, `app/routes_hut.py`, templates `hut_*.html` en `_hut.html`, migratie 007.
- Vinkjes: + Toevoegen uit, gedeelde login uit, versiegeschiedenis uit, offline uit (nog te bevestigen, zie todo),
  plaatjescode aan.
- Hosting (besloten 2026-12-11): **direct op server-bob**, niet eerst op de NAS. Poort **8087**,
  map `~/docker/boomhut`. Voorlopig **alleen thuis** via http://192.168.2.8:8087 (`COOKIE_SECURE=0`); extern pas als er
  andere gezinnen bij komen (dan subdomein + DSM-proxy + `COOKIE_SECURE=1`).
- Backup: de nachtelijke rsync van `~/docker` op bob naar de NAS neemt de map vanzelf mee; de app maakt zelf een
  dagkopie in `data/backups/`.
- Neerzetten en bijwerken op bob: `docs/opdrachten/op-bob-zetten.md` en `docs/opdrachten/bijwerken.md`.
- Beheerscript heeft er `account-maken <naam> <inlognaam> <kind|lid|beheerder>` bij.
- Gijs gebruikt een Linux-laptop.

## Aandachtspunten (sessie 4, nog te beslissen)
- Toezicht: hoe zien ouders mee, en hoe ziet het kind dat ouders meelezen?
- Foto's van kinderen: niets vindbaar of deelbaar buiten de app, EXIF/locatie eruit.
- Melden en verbergen van berichten, en wie dat afhandelt.
- AVG: onder de 16 toestemming van ouders; bewaartermijnen; wat er gebeurt als een kind stopt.
- Niets publiek: alles achter login, geen zoekmachines (zichtbaarheidsfilter, 404 bij geen toegang).
- Onbekenden als leerpunt: idee "indringer"-spel met de uil als wachter.
Zolang alleen ons gezin erin zit, wegen deze minder zwaar; ze moeten beslist zijn voordat er andere gezinnen bij komen.

## Mogelijke verbanden
Spelen hergebruikt het rekenspel uit het dinodashboard (rekenen-api op bob, poort 3459). Verband met kids-dashboard
en zakgeld-api verder uitzoeken. Fotoblok, beoordelen en melden zijn ook bruikbaar voor een toekomstig gastenboek op
de bandsite.
