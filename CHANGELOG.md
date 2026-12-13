# Wijzigingen in Henk Basis

Wat er per versie bij is gekomen. Een app die op een oudere versie is gebouwd, kan hiermee gericht bijgewerkt worden:
"neem uit de basis over wat er sinds versie X bij is". Nieuwste versie bovenaan. Datums als JJJJ-MM-DD.

Elke regel zegt wat er is en waar het staat, zodat je het in een app kunt terugvinden en overnemen.

## 0.39.0 — 2026-12-13

- **Inloggen met plaatjes** (vinkje `PLAATJESCODE`, standaard uit; `app/plaatjescode.py`, `app/routes_plaatjes.py`,
  templates `plaatjes_*.html` en `_plaatjes.html`, migratie `007_plaatjescode`, `tests/test_plaatjescode.py`, stijlgids
  `#plaatjes`, CSS `.plaatjes__*`, `.qr`, `.gegevens`, `.vinkjes`; nieuw pakket `segno` voor de QR-code). Per account
  een inlogsoort: wachtwoord of plaatjescode (4 plaatjes in volgorde uit 12, elke keer gehusseld). 5 keer fout = op
  slot tot een ouder (beheerder) hem openmaakt. Elk half jaar een nieuwe code. Een ouder keurt goed (QR scannen of
  Goedkeuren in de app, `/goedkeuren`): elke dag, alleen op een nieuw apparaat, of uit; wie goedkeurt staat per kind
  in `toezicht` (leeg = elke beheerder). Een sessie met plaatjes geldt één dag (`rechten.laad_gebruiker`). Met het
  vinkje aan is inloggen twee stappen: eerst je naam, dan plaatjes of wachtwoord; het apparaat onthoudt wie er met
  plaatjes inlogde. Beheer, gebruiker: blok "Inloggen met"; nieuw account: keuze inlogsoort. `taken_melding()` meldt
  ook kinderen die op je wachten; Meer heeft Goedkeuren. Overnemen: ook `_plaatjes.html` vervangen door een eigen set.

## 0.38.0 — 2026-12-01

- **Weergavebalk** (besluit 28 stap 3; `_onderdelen.html` `weergavebalk(keuzes, gekozen)`, CSS `.weergavebalk`,
  stijlgids `#periodebalk`, `tests/test_periodebalk.py`): de weergaven van één geheel als tabbladen onder de drie
  balken, met de ?-knop van Hoe werkt dit? rechts op de lijn. De pagina heeft dan geen paginakop; zet zelf een
  `<h1 class="onzichtbaar">` bovenaan.
- **Periodebalk altijd even hoog** (`periodebalk(p, sinds=…)`): ook bij Alles ("Alles · sinds 2005-05-25") en bij een
  vast stuk of eigen bereik staat de regel met de naam, met uitgeschakelde pijlen. `.periodebalk__vast` en
  `.periodebalk__naam` zijn weg.

## 0.37.0 — 2026-12-01

- **Periodebalk** (besluit 28; `_onderdelen.html` `periodebalk`, stijlgids `#periodebalk`, `tests/test_periodebalk.py`):
  Dag · Week · Maand · Jaar · Alles met ← naam → en "Vandaag/Deze week/…" eronder; bij een vast stuk of eigen bereik
  is niets gekozen en zijn er geen pijlen. In `app/kalender.py`: `balk(p, anker, alles)`, `vorige_volgende(p)`,
  `BALK`, `NU_LABEL`, `ALLES`.
- **Periode kent de kalender** (`app/periode.py`): `periode_uit` leest ook `?periode=2026-11`, `2026-W48`,
  `2026-11-30`, `2026-lente` (een jaar kon al) en `?periode=naar&naar_jaar=2024&naar_maand=03` (Ga naar). De standaard
  mag een kalendersoort zijn (`"maand"` = deze maand). Nieuw op `Periode`: `kalender` (de KalenderPeriode of None),
  `is_kalender`, `omschrijving` ("laatste 30 dagen", "november 2026"), `balk()`, `url()` (om de periode mee te nemen
  naar een andere pagina) en `Periode.naar(sleutel)` (url-args voor `url_met`). Oude url's werken zoals ze werkten.
- **Veld Periode** in het filterpaneel (`periodeveld`): de kalenderperiode, de vaste stukken ("Laatste 30 dagen"),
  Eigen bereik van–tot en Ga naar jaar/maand; van–tot en Ga naar verschijnen alleen als ze gekozen zijn (CSS `:has`).
  Lege velden met `data-weg-als-leeg` gaan niet mee in de url (`app.js`, formdata).
- **Veld uit** (`veld_uit(namen)`, klasse `veld--uit` in `stijl.css`): een veld dat op een pagina niets doet, in een
  uitgeschakelde fieldset; grijs maar leesbaar, voor een schermlezer "Geldt hier niet", de waarden blijven als
  verborgen velden in de url.
- **Filterkop met periode** (`filterbalk(..., periode=p)`): een vast stuk of eigen bereik staat in de kop
  ("Filters · laatste 30 dagen").
- Stijlgids `#volgorde`: kop → wie-rij → periodebalk → filters → keuzes van de pagina → telregel → inhoud.
- Overnemen: vervang `periodekeuze` + `bladeren` door `periodebalk` en zet `periodeveld` vooraan in het paneel; geef
  per pagina aan welke velden uit staan in plaats van welke er zijn. `periodekeuze` blijft bestaan voor wie hem nog
  gebruikt.

## 0.36.0 — 2026-12-01

- **Wie-rij, nieuw gedrag** (besluit 28; `_onderdelen.html` `wierij`, stijlgids `#wierij`, `tests/test_wierij.py`):
  zonder keuze staan alle chips aan en zet een tik die ene persoon uit; alles weer aan of de laatste uit = iedereen.
  "Iedereen" wisselt tussen iedereen en alleen `ik` (zonder `ik`: niemand, `?naam=-`). De Ik-chip is weg; `ik` staat
  vooraan, gekozen mensen blijven op hun plek. Nieuw in `app/url.py`: `wie_keuze(naam, alle)` → None (iedereen),
  [] (niemand) of de lijst, en `NIEMAND = "-"`. Overnemen: de app moet [] afvangen met een melding "Kies wie je wilt
  zien" en `?naam=` nu lezen als "deze mensen" (niet meer "alleen deze erbij").

## 0.35.1 — 2026-11-24

- **Volgorde binnen één dag** (`app/nieuws.py`, `bij_opstarten`): berichten van dezelfde dag kwamen omgekeerd op de
  pagina (het bovenste in `nieuws.md` kreeg het laagste id). Nu eerst omgekeerd, dan op datum. Test
  `test_volgorde_binnen_een_dag`. Wie 0.35.0 overnam: deze regel meenemen.

## 0.35.0 — 2026-11-24

- **Wat is er nieuw vanzelf** (besluit 18 aangepast): berichten staan in `app/nieuws.md` (`## JJJJ-MM-DD · Titel`
  + uitleg in gewone taal); bij het opstarten zet `app/nieuws.py` (`bij_opstarten`, aangeroepen in `create_app`)
  nieuwe berichten in de tabel `nieuws`, zodat iedereen het stipje ziet. Sleutel = datum + titel (migratie
  `006_nieuws_uit_bestand`, kolom `sleutel`, uniek); tekst aangepast = bijgewerkt, weg uit het bestand = weg van de
  pagina; zelfgeschreven berichten (zonder sleutel) blijven ongemoeid. Veilig bij twee workers; een fout in het
  bestand laat de app niet vastlopen. Alinea's in `main_nieuws.html`. Werkafspraak in `CLAUDE.md`, test in
  `tests/test_nieuws_bestand.py` (controleert ook dat `app/nieuws.md` geldig is).
  Overnemen in een app: `app/nieuws.py`, de migratie, de regel in `create_app`, `app/nieuws.md` met een eerste
  bericht, de alinea's in het template en de regel in `CLAUDE.md`.

## 0.34.0 — 2026-11-24

Drie onderdelen voor bewerkpagina's (uit Slang, opdracht 11; voorbeelden in de stijlgids onder Meerkeuze, Bewerkveld en
Tabblokken, test `tests/test_bewerken.py`):
- **meerkeuze** (macro in `app/templates/_onderdelen.html`, `.meerkeuze*` in `stijl.css`, script in `app.js`): dropdown
  met vinkjes. Dicht één regel ("Drama, Rouw +1"), open een zoekveld, gekozen bovenaan, kopjes per groep, kleine tekst
  achter een optie, markering met een stip, `vrij` voor "+ Nieuw". Zonder script een fieldset met vinkjes; verstuurt
  `naam=a&naam=b` zoals de kiezer; `bron`, `zoekbron` en `zoek_met` werken hetzelfde.
- **bewerkveld** (macro, `.bewerkveld*`, script; hulpjes in het nieuwe `app/bewerken.py`): veld met potlood in drie
  standen (rust, bewerken, aangepast met "Terug naar voorstel"). Soorten tekst, tekstvak, getal, datum, keuze, of een
  eigen invoer (`invoer=` of `{% call %}`). Opslaan zonder herladen: de route antwoordt met `bewerkt(html, anker,
  bijwerken)`; met de kop `X-Snel: 1` JSON, anders een redirect naar `#id`. `Fout` geeft bij `X-Snel` JSON
  `{"ok": false, "melding"}` met status 400 (`app/meldingen.py`). Global `bewerk_url(id)` (`app/__init__.py`).
- **tabblokken** (macro, `.tabblokken*`, script): tabs vanaf 720 px (pijltjes, Home/End, tab in de url als `#id`),
  smaller uitklapblokken met een samenvatting, zonder script alles open. Naast `tabbladen` (0.15.0, links met `?deel=`).
- `henk.start(el)`, `henk.onderdeel(sel, f)` en `henk.zeg(tekst)` in `app.js`: onderdelen opnieuw starten na het
  vervangen van HTML, en een korte melding voor schermlezers.

## 0.33.1 — 2026-11-23

- **Doelregel mag twee regels** (`.statkaart__doel` in `app/static/stijl.css`): in een halve kaart op 390 px paste
  "nog 1.690 · 242 per dag" niet op één regel en werd afgekapt.

## 0.33.0 — 2026-11-23

- **Doelregel op de statistiekkaart** (uit Scrobble Road, H15 deel 2): `statkaart(..., doel=, doel_gehaald=,
  doel_uitleg=)` zet onder het verschil een regel als "nog 381 · 43 per dag", met ✓ als het doel gehaald is
  (schermlezers: "doel gehaald:") en de uitleg in de title. Neutraal, één regel. Macro in
  `app/templates/_onderdelen.html`, `.statkaart__doel` in `app/static/stijl.css`, voorbeeld in de stijlgids
  (Statistiekkaarten), test in `tests/test_statkaart.py`.

## 0.32.0 — 2026-11-21

- **Foutpagina** (gevonden bij de telefoontest van Scrobble Road): 404 en 500 in de stijl van de app en in gewone
  taal, in plaats van de Engelse pagina van Flask (die had geen viewport). 404 zegt niet of een pagina bestaat (geen
  rechten = 404); 500 valt terug op kale tekst als ook het template faalt. Handlers in `app/__init__.py`, template
  `app/templates/systeem_fout.html`, uitleg en link in de stijlgids (Lege staat), test `tests/test_foutpagina.py`.

## 0.31.0 — 2026-11-21

- **Klikbare grafiek** (uit Scrobble Road H13, besluit 24): `grafiek.staven(..., urls=[...])` en
  `grafiek.lijnen(..., urls=[...])`, per staaf of vak een url of `None`. In de SVG een `<a class="grafiek__link">`
  om het hele vak (buiten de tabvolgorde); in "Als tabel" wordt het label de link (toetsenbord, schermlezer).
  `app/grafiek.py` (`_urls`, `tabel_urls`), macro `grafiek` in `_onderdelen.html`, `.grafiek__link` in `stijl.css`;
  voorbeeld in de stijlgids (staven), test in `tests/test_grafiek.py`.

## 0.30.0 — 2026-11-21

- **Verversen** (uit Scrobble Road H14): een lijst of blok dat vanzelf bijwerkt, elke minuut (`data-vers-elke` in
  seconden, minstens 15). Element met `data-vers="url"` en `data-vers-modus="vervang"` (standaard) of `"aanvul"`
  (nieuwe regels bovenaan, `?na=<hoogste data-ts>`); regels met `data-sleutel`, bij aanvullen `data-ts`; regels met
  `data-vers-tijdelijk` worden elke keer vervangen. Niet als het tabblad verborgen is, scrollcorrectie, geen
  aria-live, focus blijft. Eigen modus: `HenkVers.modus("naam", fn)`. Script in `app/static/app.js` (blok
  "Verversen"), `.vers--nieuw` in `stijl.css` (alleen achtergrondkleur), `app/vers.py` (`fragment()` met no-store,
  `na()`), `sw.js` slaat paden op `/vers` over. Voorbeeld in de stijlgids (`#verversen`, `beheer.stijlgids_vers`,
  `_sg_vers.html`); test `tests/test_verversen.py`.

## 0.29.2 — 2026-11-21

- `Cache-Control`: een route die zelf `no-store` zet, houdt dat; anders blijft het `private, no-cache` (`app/__init__.py`).

## 0.29.1 — 2026-11-21

- Niet zijwaarts schuiven, bij de bron (`stijl.css`): `.stapel > *` en `.grafiek > *` krijgen `min-width: 0` (een brede
  "Als tabel" rekte de pagina op), het dichte paneel van "Anders…" in de periodekeuze krijgt geen plek, en lange
  woorden of url's breken af (`body { overflow-wrap: break-word }`).

## 0.29.0 — 2026-11-21

- Besluit 25, vast op de telefoon: viewport zonder zoomen (`base.html`), `touch-action: manipulation`, velden minstens
  16 px (ook zoekbalk en linkkaart), vangnet `html, body { overflow-x: clip }` (`stijl.css`, `docs/besluiten.md`).
  Kaartje: skill henk-apps bijwerken met besluit 25.
- Wie-rij: `position: relative`, zodat de verborgen namen van foto-chips de pagina op de telefoon niet breder maken
  (`stijl.css`).

## 0.28.0 — 2026-11-21

- Twee kolommen: `tweekolom` (vanaf 900 px links 3 delen, rechts 2; `tweekolom--gelijk` even breed), uit Scrobble Road
  naar de basis, met voorbeeld in de stijlgids en een test (`stijl.css`, `beheer_stijlgids.html`, `tests/test_tweekolom.py`).

## 0.27.3 — 2026-11-21

- Besluit 24: een getal dat iets telt linkt naar de lijst van die dingen, met de filters van de plek; een berekening
  linkt niet (`docs/besluiten.md`). Alleen een afspraak, geen code. Kaartje: skill henk-apps bijwerken met besluit 24.

## 0.27.2 — 2026-11-21

- Filterbalk: `extra=…` staat links op dezelfde regel als Wis filters en de knop (`filters__voet`); de knop staat
  buiten het formulier en hoort er via `form=` bij, zodat er geen extra regel bij komt (`_onderdelen.html`, `stijl.css`).

## 0.27.1 — 2026-11-21

- Filterpaneel: keuzeknoppen met drie of meer knoppen direct in het rooster beslaan breed twee kolommen, zodat ze niet
  over twee regels breken (`stijl.css`).

## 0.27.0 — 2026-11-21

- Filterpaneel compact: labels 13 px dicht op het veld, velden 40 px (aanraken 44 px), minder lucht; kleine velden naast
  elkaar met `<div class="filterbalk__rij">` (`stijl.css`; voorbeeld in de stijlgids bij Filters).
- Kiezer blijft open tot Esc, **Klaar** of een tik ernaast. Hersteld: met de muis of een tik klapte de lijst na elke
  keuze dicht (`app.js`: `kiezer__uitklap`, `kiezer__klaar`; `stijl.css`).
- Besluit 23: vaste volgorde bovenaan een pagina, met `paginavolgorde` als voorbeeld in de stijlgids (Volgorde)
  (`docs/besluiten.md`, `beheer_stijlgids.html`, `stijl.css`). Kaartje: skill henk-apps bijwerken met besluit 23.

## 0.26.2 — 2026-11-21

- Wiekaart: `wiekaart(..., knop=False)` geeft alleen het kaartje, `wiekaart_knop(id, label)` een losse knop
  (`_onderdelen.html`).

## 0.26.1 — 2026-11-21

- Wiekaart: werkt ook voor rijen die later bijladen en voor meer knoppen bij één kaartje (het kaartje komt bij de
  zichtbare knop); de knop ligt boven een rij-link (`app.js`, `stijl.css`).

## 0.26.0 — 2026-11-21

- Staaf in delen: macro `staaf_delen(delen)` (SVG; lengte = totaal, elk deel een kleur via een klasse) en
  `.staaf-delen__deel--accent` / `--zacht` (`_onderdelen.html`, `stijl.css`).
- Wiekaart: macro `wiekaart(id, titel, rijen)`, een knop met een kaartje (Popover-API) met per persoon een aantal;
  app.js zet het kaartje bij de knop en opent het met een muis ook bij hover na 150 ms (`_onderdelen.html`,
  `stijl.css`, `app.js`). Voorbeelden in de stijlgids bij Ranglijst.

## 0.25.0 — 2026-11-21

- Getal als link: `.getal-link` (gestippeld onderstreept, boven een rij-link, tikvlak 44 px) en dezelfde stippellijn
  onder de waarde van een statkaart met `url` (`stijl.css`; voorbeeld in de stijlgids bij Ranglijst). Voorstel voor
  een besluit: een getal dat iets telt, is een link naar de lijst van die dingen; een berekening niet.

## 0.24.2 — 2026-11-21

- Tabbladen die niet in de breedte passen, schuiven het gekozen tabblad in beeld, net als de keuzebalk (`app.js`).

## 0.24.1 — 2026-11-20

- Herstel: `tabbladen` en `segment` gebruikten per ongeluk `url_met(endpoint, …)` (meegekomen met 0.24.0); weer `url_met(…)`
  (`_onderdelen.html`).

## 0.24.0 — 2026-11-20

- `url_met(_endpoint, ...)`: dezelfde parameters naar een andere pagina (`app/url.py`). `wierij(..., endpoint=)`: de
  chips gaan naar die pagina, bijv. van een persoonspagina naar het overzicht met de keuze in de url
  (`_onderdelen.html`, `tests/test_wierij.py`).

## 0.23.0 — 2026-11-20

- Wie-rij met foto's: een persoon in `wierij` kan `foto` (url) hebben. Niet gekozen: alleen de foto in een rond knopje
  (naam in `title` en voor de schermlezer), gekozen: foto en naam. De rand van de foto is `--wie-kleur`; stillen grijs.
  Zonder foto blijft de stip. (`_onderdelen.html`, `stijl.css`, stijlgids `#wierij`, `tests/test_wierij.py`)

## 0.22.0 — 2026-11-20

- Wie-rij (`_onderdelen.html` `wierij`, `stijl.css` `.wierij__*`, `app.js` spatie): chips om te kiezen voor wie een
  pagina is; elke chip zet iemand aan of uit in de url, "Iedereen" wist, "Ik" kiest jezelf; gekozen vooraan, stillen
  gedempt achteraan; telefoon schuiven, breed meer regels. Stijlgids: sectie Wie-rij. Test: `tests/test_wierij.py`.

## 0.21.0 — 2026-11-20

- Typografie (`stijl.css` tokens): basis 16 px (`--maat-basis: 1rem`, was 17), regelhoogte 1,45 (was 1,55), bijtekst
  14 px (`--maat-compact`). Public Sans blijft. Statistiekkaart: het getal in de bedieningsletter (600, tabulair,
  1,5 rem) in plaats van Source Serif; iets minder binnenruimte.
- Keuzebalk (`stijl.css`, token `--keuze-hoogte`, `app.js`): segment, periodekeuze en keuzeknoppen even hoog (36 px,
  aanraken 44 px) en dezelfde letter (14 px), ook de keuzeknoppen in een filterpaneel. Onder 760 px volle breedte
  met even brede vakjes en nooit afgebroken tekst; meer dan vijf vakjes = schuiven, met het gekozen vakje in beeld.
  Stijlgids: voorbeeld van drie balken onder elkaar.

## 0.20.0 — 2026-11-20

- Statistiekkaart (`_onderdelen.html` `statkaart`, `stijl.css` `.statkaart__verschil`): parameter `vs` voor de korte
  vorm "▲ 25 % vs vorige maand", de precieze vergelijking (`ten_opzichte`) in de title; boven 999 % "×20"; de
  verschilregel altijd op één regel (ellips). Stijlgids: voorbeeld met `vs` en met ×.
- Bladeren als paginatitel (`bladeren`, niveau 1): de ?-knop van Hoe werkt dit? naast de naam en het uitlegblok eronder,
  zoals bij `paginakop` (`.bladeren__titelrij`).
- Filterpaneel (`filterbalk`, `stijl.css` `.filters__label/__actief/__sortering`): de kop blijft op één regel; "· 2
  actief" blijft staan, de sortering valt weg met "…".

## 0.19.0 — 2026-11-20

- Rood alleen voor actie (`stijl.css`): nieuw token `--balk` (neutrale inkttint, licht #808279, donker #7E8078,
  minstens 3:1, bewaakt in `tests/test_toegankelijkheid.py`) voor `.staaf__vul` en `.grafiek__staaf`; stijlgids-staal.
- Keuzeknoppen (`stijl.css` `.keuzeknoppen__*`): zelfde stijl als `segment` (grijze rij, wit actief vakje), niet
  meer rood gevuld.
- Ranglijst (`stijl.css` `.ranglijst__titel a`): geen onderstreping, wel bij hover en focus.
- Grafiek-legenda (`_onderdelen.html` macro `grafiek`, `_legenda_item`; `.grafiek__anderen`): reeksen die uit staan
  en aan te zetten zijn, staan achter "+N anderen" in plaats van doorgestreept in de legenda.
- Test `tests/test_rood_en_consistentie.py`. Uit H10 deel 2 van Scrobble Road.

## 0.18.0 — 2026-11-20

- Hoe werkt dit? bovenaan (`app/uitleg.py`, `_onderdelen.html` macro's `uitleg_knop` en `uitleg_blok`, in
  `paginakop` en `detailkop`; `base.html` zet de uitleg klaar vóór de inhoud; `stijl.css` `.uitlegknop`,
  `.paginakop__titelrij`, `.uitleg`; `app.js`): een ?-knop naast de titel klapt de uitleg direct onder de kop open,
  Esc sluit, zonder script via `#uitleg`. Pagina's hoeven niets te veranderen. Zonder kop: inklapbaar bovenaan
  (`.uitleg--los`). Stijlgids `#hoe-werkt-dit`, test `tests/test_uitleg.py`. Besluit 21.
- Kop op de telefoon (`base.html` `.kopmenu--breed`, `stijl.css`): onder 760 px alleen zoeken en de avatar; Over en
  Beheer via Meer. Stip "iets nieuws" op de onderbalk (`.onderbalk__stip`) en teller op Meer bij Wat is er nieuw.
- Meer (`main_meer.html`): Uitloggen los helemaal onderaan.

## 0.17.0 — 2026-11-20

- Taken (`app/taken.py`, `_onderdelen.html` macro's `taken_melding` en `taak_regel`): lopen de vaste klussen van de
  app nog? `taken.registreer(app, sleutel, naam, rood_na_uur, laatst, uitleg, fout)`; Beheer krijgt een blok Taken,
  beheerders zien bovenaan de startpagina een melding als een taak te laat is, fout ging of nooit liep. De dagkopie
  is de eerste taak (`backup.laatste`, in `app/__init__.py`). Stijlgids `#taken`, test `tests/test_taken.py`.

## 0.16.0 — 2026-11-20

- Bekijk ook (`_onderdelen.html` macro `bekijk_ook`, `stijl.css` `.bekijk-ook`): één regel onderaan een blok met
  hooguit twee verwijzingen naar elders (een derde wordt niet getoond), elk met een tikvlak van 44 px, in plaats van
  een zin met losse tekstlinks. Stijlgids `#bekijk-ook`, test `tests/test_bekijk_ook.py`. Uit H10 4.4 van
  Scrobble Road.

## 0.15.0 — 2026-11-20

- Tabbladen (`_onderdelen.html` macro `tabbladen`, `stijl.css` `.tabbladen`): een lange pagina in delen, elk deel een
  eigen url (`?deel=…`, het standaarddeel zonder parameter). Gewoon links, geen script; gekozen tab
  `aria-current="page"` met een streep in de accentkleur; op de telefoon scrollt de rij opzij. Voorbeeld in de
  stijlgids (`#tabbladen`), test `tests/test_tabbladen.py`. Uit H10 4.1b van Scrobble Road (luisteraarpagina).

## 0.14.0 — 2026-11-20

Uit H10 deel 1 van Scrobble Road (ontwerpkritiek): minder bediening boven een lijst, compactere rijen.
- Filterbalk (`_onderdelen.html`, `stijl.css`, `app.js`): **altijd ingeklapt**, ook breed; kop "Filters · 2 actief"
  (was een rood tellertje). Uitgeklapt een vast rooster (1 kolom, vanaf 40rem 2, vanaf 60rem 4) in
  `.filters__paneel`, de knop rechtsonder (Wis filters ervoor). Nieuwe parameters: `sortering=` (sorteerkeuze in het
  paneel, alleen op de telefoon; laat hem dan weg uit de ranglijst) en `extra=` (html onder het formulier, bijv. een
  schakelaar_direct). Het script dat de filters breed openzette is weg.
- Periodekeuze: **"Anders…" is het laatste vakje** in de balk (`.periodekeuze__vast` + `.periodekeuze__anders`); onder
  30rem alleen het kalendertje (tekst voor schermlezers). Scheelt op elke pagina met een periodekeuze een regel.
- Ranglijst: rij met naam en één regel eronder **56 px** (was 65): padding 4 px, geen rij-tussenruimte, line-height
  1,35. Op aanraakschermen een onzichtbaar groter vlak om de naamlink (± 44 px).
- Tests: `tests/test_filters.py` (sortering/extra, css, periodebalk).

## 0.13.0 — 2026-11-20

- Datums in lijsten (besluit 20, gevraagd door Scrobble Road): `tijd.kort(waarde, met_tijd=True)` geeft
  "vandaag 10:15", "gisteren 22:10", anders JJJJ-MM-DD met tijd; filter `|moment` (`tijd.moment`, geregistreerd in
  `app/__init__.py`) zet dat in `<span class="datum">`. `.datum { white-space: nowrap; }` in `app/static/stijl.css`:
  een datum met tijd of getal breekt nooit af. Voorbeeld in de stijlgids (`#datums`), test `tests/test_datum.py`.
- Statistiekkaart: toelichting (`.statkaart__sub`) hooguit twee regels (`line-clamp`, vangnet); de uitleg van een
  getal hoort in "Hoe werkt dit?". Kaarten in één rij waren al even hoog (grid).

## 0.12.4 — 2026-11-20

- Grafiek: eigen palet van acht lijnkleuren `--grafiek-1` … `--grafiek-8` (licht en donker) in `app/static/stijl.css`,
  los van accent en signaalkleuren. Was: reeks 1 = accent, 4 = gevaar; met een rood app-accent (Scrobble Road) leken
  die twee op elkaar. `.grafiek__reeks--1` … `--8` en `REEKS_KLEUREN = 8` in `app/grafiek.py`. Naar Okabe–Ito.
- `tests/test_toegankelijkheid.py`: `test_grafiekkleuren` (elk ≥ 3:1 op vlak en achtergrond, onderling ΔE ≥ 25);
  de tokenlezer leest nu ook namen met cijfers.

## 0.12.3 — 2026-11-19

- `pytest.ini` (nieuw): `pythonpath = .` en `testpaths = tests`, zodat gewoon `pytest -q` werkt en niet alleen
  `python -m pytest`. Gevonden bij Slang.

## 0.12.2 — 2026-11-19

- `app.js` (blok "Terug"): **blijf op je plek**. Kies je op dezelfde pagina iets anders (periode, filter, sortering,
  segment, bladeren, schakelaar_direct, een formulier dat terugkomt op dezelfde pagina), dan komt de pagina terug op
  dezelfde hoogte in plaats van bovenaan. Links naar een andere pagina, links met #anker en de kop en onderbalk
  beginnen bovenaan. Een link binnen `[data-blijf]` houdt de hoogte ook naar een ander adres vast; de macro
  `bladeren` heeft dat nu. sessionStorage `app-blijf`, 30 seconden geldig. Test: `tests/test_schakelaar.py`.

## 0.12.1 — 2026-11-19

- `_onderdelen.html` macro `schakelaar_direct(actie, naam, label, aan, methode, verborgen)`: schakelaar in een eigen
  formulier die meteen opslaat (voor "Varianten samen" bij de tags van Scrobble Road). `app.js`: `data-auto-verstuur`
  verstuurt nu ook bij een schakelaar. `stijl.css`: `.schakelaar-direct`. Stijlgids: onder Formulieren.
  Test: `tests/test_schakelaar.py`.

## 0.12.0 — 2026-11-19

Kalender (uit Scrobble Road epic 2, op voorstel van Claude; Henk koos "d").

- `app/kalender.py` (nieuw): dag, ISO-week, maand, meteorologisch seizoen en jaar als `KalenderPeriode` met een
  sleutel voor de url (`2024-03-12`, `2024-W11`, `2024-03`, `2024-lente`, `2024`), `vorige()`/`volgende()`,
  `delen()`, `begin_ts`/`eind_ts`, `lopend()`/`toekomst()`; `uit_sleutel(tekst, eerste_jaar)` en `rond(soort, moment)`.
  Een app zet `kalender.EERSTE_JAAR` op het eerste jaar met gegevens. Samen met `bladeren` (0.11.0).
- `app/tijd.py`: `WEEKDAGEN`.
- Stijlgids: het voorbeeld bij Bladeren is nu echt (segment Dag/Week/Maand/Seizoen/Jaar + bladeren, `?sg_kalender=`;
  `_sg_kalender()` in `routes_beheer.py`). Test: `tests/test_kalender.py` (jaargrens, week 53, zomertijd, 29 feb).

## 0.11.1 — 2026-11-18

- `stijl.css`: `ranglijst--zonder-rang`, ranglijst zonder rangnummer (voor periodes op volgorde van tijd; Scrobble
  Road, Wanneer). Voorbeeld in de stijlgids onder Ranglijst. Test: `tests/test_bladeren.py`.

## 0.11.0 — 2026-11-18

Bladeren (voor de periodepagina's van Scrobble Road, epic 2; basis eerst, keuze 7a).

- `_onderdelen.html` macro `bladeren(naam, sub, vorige, volgende, nu, niveau)`: ← naam → met server-links,
  uitgeschakelde pijl als er geen vorige/volgende is, link terug naar nu ("Vandaag"). Geen JavaScript.
- `stijl.css`: `.bladeren`, `__pijl` (44 px), `__pijl--uit`, `__midden`, `__naam`, `__sub`.
- Stijlgids: sectie Bladeren. Test: `tests/test_bladeren.py`.

## 0.10.4 — 2026-11-18

- `app/beheer.py` (uitleg): `docker compose exec app …` in plaats van `exec <app>`; `app` is de dienst in
  docker-compose.yml. Met de appnaam krijg je "service … is not running".

## 0.10.3 — 2026-11-18

- `app/grafiek.py` `_x_labels`: één label minder dan wat precies past, op een smaller telefoonvlak (260 px); anders
  botste het laatste label (tegen de rand, 0.10.2) met het label ervoor. Test aangepast.

## 0.10.2 — 2026-11-18

- `stijl.css` grafiek: het eerste x-label staat links in zijn vak, het laatste rechts, zodat een lang label (bijv.
  "2026-11") op de telefoon niet buiten het vlak valt.

## 0.10.1 — 2026-11-18

Lijnen aan/uit in de lijngrafiek (voor de tijdlijn op de artiestpagina van Scrobble Road; basis eerst).

- `app/grafiek.py` `lijnen`: een reeks mag `url` (legenda-item wordt een link) en `uit: True` hebben (niet getekend,
  niet in schaal en tabel, wel doorgestreept in de legenda). Nieuw veld `legenda` naast `reeksen`.
- `_onderdelen.html` macro `grafiek`: legenda uit `g.legenda`, links met verborgen "(aan, tik om te verbergen)".
- `stijl.css`: `grafiek__aanuit` (44 px hoog), `grafiek__legenda--uit`.
- Stijlgids: vierde lijn "Bakkerij Ter Borg" staat uit. Test: `test_lijnen_aan_uit` in `tests/test_grafiek.py`.

## 0.10.0 — 2026-11-18

Grafiek: staven en lijnen als SVG zonder JavaScript (besluit 19; voor 7.12 van Scrobble Road, basis eerst).

- `app/grafiek.py` (nieuw): `staven(punten, titel, eenheid, klasse)`, `lijnen(labels, reeksen, titel, eenheid, klasse)`,
  `schaal` (mooie y-stappen 1/2/5 × 10ⁿ). Rekent posities in een vlak van 100 × 100, dunt x-labels uit naar hun lengte
  (breed en telefoon apart, het laatste label staat er altijd), maakt een samenvatting (aria-label) en de tabel.
- `_onderdelen.html`: macro `grafiek(g)`: SVG-vlak dat meerekt, y- en x-as in HTML, title per vak, legenda bij meer
  lijnen, "Als tabel".
- `stijl.css`: component `grafiek` (`grafiek__vlak`, `__y`, `__x`, `__svg`, `__staaf`, `__lijn`, `__legenda`, `__tabel`),
  kleur via `--grafiek-kleur`, reekskleuren `grafiek__reeks--1` … `--5` (accent, info, let-op, gevaar, tekst-zacht).
- Stijlgids: sectie Grafiek met een staaf- en een lijngrafiek (`routes_beheer.py`: `_SG_STAVEN`, `_SG_LIJNEN`).
- Test: `tests/test_grafiek.py`.

## 0.9.0 — 2026-11-18

Appversie naast basisversie (besluit 18).

- `app/config.py`: `VERSIE` is de versie van de app, `BASIS_VERSIE` de versie van Henk Basis waarop hij gebouwd is.
  In henk-basis zijn ze gelijk. Een nieuwe app zet `VERSIE = "0.1.0"`; bij overnemen uit de basis `BASIS_VERSIE` ophogen.
- Over (`main_over.html`) toont in een app "versie 1.2.0 · gebouwd op Henk Basis 0.9.0"; `BASIS_VERSIE` staat in de
  templatecontext (`app/__init__.py`). `/gezond` geeft `VERSIE` terug.
- Test: `test_versie_op_over` in `tests/test_basis.py`

## 0.8.1 — 2026-11-18

Tests werken ook in een nieuwe app zonder aanpassen (gevonden bij Slang).

- `tests/test_basis.py`, `tests/test_deel3.py`: naam, korte naam, technische naam en het vinkje `versies` komen uit
  `app/config.py` in plaats van "Henk Basis"/"basis". `test_weergave_onzin_wordt_genegeerd` werkt ook als het
  standaardthema niet "auto" is. `test_versies_uit_standaard` heet nu `test_versies_standaard_volgens_config`.

## 0.8.0 — 2026-11-18

Detailkop (H5a van Scrobble Road; basis eerst, besluit 16).

- `detailkop(titel, sub, beeld, initialen, chips, link, link_tekst, tekst, kort)`: kop van een detailpagina met beeld
  (extern: lui, zonder referrer) of initialen, h1, ondertitel, chips (tekst of link), externe link, knoppen via
  `{% call %}` en tekst in alinea's waarvan de rest uitklapt met "Meer lezen" (`_onderdelen.html`, `stijl.css`:
  `.detailkop`, `.chip--link` met tikvlak 44 px op touch)
- Initialen staan altijd onder het beeld: laadt een extern beeld niet, dan blijven ze zichtbaar
- Stijlgids: voorbeeld detailkop; tests in `tests/test_detailkop.py`

## 0.7.0 — 2026-11-17

Statistiekkaarten (H4c van Scrobble Road; basis eerst, besluit 16).

- `statkaart(label, waarde, sub, verschil, ten_opzichte, url, breed)`: label, groot getal, toelichting, optioneel
  een verschil in procenten (▲/▼, neutraal van kleur, voor schermlezers "12 % meer dan …") en een link (de hele
  kaart). In `div.statkaarten`: op breed naast elkaar, op de telefoon twee per rij; `breed=True` vult daar de hele
  rij (`_onderdelen.html`, `stijl.css`: `.statkaart`)
- Stijlgids: voorbeeld statistiekkaarten; tests in `tests/test_statkaart.py`

## 0.6.0 — 2026-11-17

Periodekeuze met kalenderjaar en eigen datumbereik (H4b van Scrobble Road; basis eerst, besluit 16).

- `periode_uit(args, vaste, standaard, eerste_jaar)` → `Periode` met `begin`/`eind` (en `begin_ts`/`eind_ts`, eind
  exclusief), `label`, `soort` (vast/jaar/eigen) en `fout`: `?periode=30`, `?periode=2024`,
  `?periode=eigen&van=JJJJ-MM-DD&tot=JJJJ-MM-DD` (tot telt mee; leeg = begin of vandaag). Onmogelijk bereik =
  standaard + melding, de ingevulde datums blijven staan (`app/periode.py`)
- `periodekeuze(p)`: vaste periodes als segment (optioneel kort label voor de telefoon: `("7 dagen", 7, "7 d")`),
  plus "Anders…" met kalenderjaar en van–tot; andere url-parameters blijven staan, Esc sluit
  (`_onderdelen.html`, `stijl.css`: `.periodekeuze`, `app.js`)
- `segment(label, naam, keuzes, gekozen)`: een paar vaste keuzes als links (`_onderdelen.html`, `stijl.css`: `.segment`)
- `url_velden(*zonder)` in elke template: huidige parameters als verborgen velden voor een GET-formulier (`app/url.py`)
- Stijlgids: voorbeeld periode en segment; tests in `tests/test_periode.py`

## 0.5.0 — 2026-11-17

Ranglijst met sorteren op kolom (H4a van Scrobble Road; basis eerst, besluit 16).

- Ranglijst: tabel op breed (container ≥ 640 px), lijst op de telefoon, één markup; kolommen rang · naam (titel +
  sub) · extra · staaf · getal; de kop staat buiten de `<ol>` (`stijl.css`: `.ranglijst`, voorbeeld in de stijlgids)
- `sortering_uit(args, kolommen, standaard)` + `Kolom(label, eerst, op, neer)`: sortering veilig uit de url
  (`?sorteer=…&richting=op|neer`), standaard blijft uit de url; getallen beginnen hoog, namen A–Z, nog een keer
  draait om (`app/sortering.py`)
- `sorteerkop(kolom, s)`: kolomkop als link met pijltje en verborgen "gesorteerd: …"; `sorteerkeuze(s)`: op de
  telefoon een uitklapper "Sorteren: …" met links, Esc klapt dicht (`_onderdelen.html`, `stijl.css`, `app.js`)
- `staaf(stap)`: liggend staafje in stappen van 5 % (`_onderdelen.html`, `stijl.css`)
- `url_met(**wijzig)` in elke template: huidige url met andere parameters, meervoudige blijven staan, pagina valt
  weg (`app/url.py`, `app/__init__.py`)
- Tests in `tests/test_sortering.py`

## 0.4.0 — 2026-11-17

Zoeken met suggesties (eerst voor Scrobble Road, meteen algemeen gemaakt; basis eerst, op verzoek van Henk).

- `kiezer(..., zoekbron=url, zoek_met=[velden])`: suggesties bij het typen ophalen (`?q=…`, na 200 ms pauze) voor
  lijsten die te lang zijn om in één keer te laden; de huidige waarden van de velden in `zoek_met` gaan mee
  (filtervolgorde). Antwoord `[[waarde, tekst]]` of `[{waarde, tekst, meta}]`; `meta` staat grijs achter de naam en
  in de chip (`_onderdelen.html`, `app.js`, `stijl.css`: `.kiezer__meta`)
- `zoekbalk(actie, bron, ...)`: zoekveld met suggesties voor de kop. Breed een veld, smal een loepknop die het veld
  onder de kop opent; ↓/↑, Enter, Esc; suggesties `[{tekst, url, meta, soort}]`, een nieuwe soort krijgt een kopje.
  Zonder script een GET-formulier of link (`_onderdelen.html`, `app.js`, `stijl.css`: `.zoekbalk`)
- `base.html`: `{% block kopzoeken %}` vooraan in `kop__acties`
- Stijlgids: sectie Zoeken (kiezer met zoekbron, zoekbalk in de kop van de stijlgids), voorbeeldbron
  `/beheer/stijlgids/zoek.json` (`routes_beheer.py`); tests in `tests/test_zoeken.py`

## 0.3.0 — 2026-11-16

Filters voor lijsten (eerst gebouwd voor Scrobble Road, meteen algemeen gemaakt).

- `kiezer(...)`: meer dan één waarde kiezen met zoeken en chips (V3); zonder script vinkjes, in de url als
  `?naam=a&naam=b`. Opties met een klasse krijgen een stip (`--kiezer-stip`); `bron` = JSON-suggesties voor lange
  lijsten, `vrij` = elke getypte waarde mag; met `{% call %}` iets eronder (`_onderdelen.html`, `stijl.css`, `app.js`)
- `keuzeknoppen(...)`: één keuze uit een paar als rij knoppen (radio's) (`_onderdelen.html`, `stijl.css`)
- `filterbalk(...)`: GET-formulier voor filters met teller en "Wis filters"; op de telefoon ingeklapt tot één regel
  (`_onderdelen.html`, `stijl.css`, `app.js`)
- `form[data-auto-verstuur]`: een keuzelijst verstuurt meteen (`app.js`)
- Stijlgids: sectie Filters; tests in `tests/test_filters.py`

## 0.2.0 — 2026-11-06

Toegankelijkheid (WCAG 2.1 AA, axe-core: 0 meldingen) en tokens.

- `--rand-veld`: randen van invoervelden en schakelaars met minstens 3:1 contrast (`stijl.css`)
- `--tekst-zacht` donkerder in licht thema (4,7:1 in plaats van 4,26:1)
- Accent afgeleid met `color-mix`: per app alleen `--accent` en `--accent-tekst` aanpassen (`stijl.css`)
- Nieuwe tokens: `--hoek-klein`, `--hoek-rond`, `--maat-mini`, `--maat-compact`, `--duur-snel`, `--duur-rustig`, `--laag-*`
- Link "Naar de inhoud" (`.overslaan`, `base.html`)
- Kopmenu's: rol knop, spatiebalk opent, menu sluit bij wegtabben (`app.js`)
- Tikvlakken 44 px op aanraakschermen voor kleine knoppen (`@media (pointer: coarse)`)
- Toasts 6 seconden, blijven staan met de muis erop (`app.js`)
- Foutstijl voor velden: `aria-invalid="true"` (`.invoer[aria-invalid]`)
- Stijlgids: veld met fout, uitklapper, nieuwe kleurstalen
- `tests/test_toegankelijkheid.py`: bewaakt het contrast van de tokens

## 0.1.0 — 2026-11-06

Eerste versie, in drie delen.

- Kern: naam op één plek (`config.py`), kop en menu's, onderbalk, weergave (tekstgrootte, thema), stijlsysteem en
  stijlgids, terug-spoor, meldingen (toast/vaste melding, `Fout`), migraties, `tijd.py`, cachebusting
- Gebruikers en beheer: uitnodigingslinks (hash), sessieversie, rem op inloggen, CSRF, rollen, activiteitenlog,
  prullenbak, beheerscript
- Draaien: Docker, `/gezond`, dagkopie in `data/backups/`, manifest en `scripts/maak_iconen.py`, Wat is er nieuw
- Vinkjes: `TOEVOEGEN`, `GEDEELDE_LOGIN`, `VERSIES`, `OFFLINE`
