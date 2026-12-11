# Werkafspraken voor Claude in deze repo

Dit is de startapp van Henk (skill **henk-apps**). Lees de README voor wat erin zit. De besluiten erachter staan in
`docs/besluiten.md` (enige bron; werk hem bij als Henk iets besluit).

## Altijd

- Alles in het Nederlands: modules, routes, templates, tabellen, klassennamen (blok__element), meldingen.
- Eén stylesheet (`app/static/stijl.css`), één basistemplate. Geen `<style>` of `style=""` in templates (een test
  controleert dat). Iets nieuws wordt een component in `stijl.css` en krijgt een voorbeeld in de stijlgids.
- Kleuren alleen via tokens; elk nieuw onderdeel moet in licht en donker werken. Tekst minstens 4,5:1, randen van
  velden en bedieningselementen minstens 3:1 (`--rand-veld`); `tests/test_toegankelijkheid.py` bewaakt de tokens.
- Toetsenbord: alles moet met Tab, Enter, spatie en Esc te bedienen zijn, met zichtbare focus. Tikvlak minstens 44 px.
- Tijd via `app/tijd.py`, nooit `datetime.now()`. Datums als JJJJ-MM-DD.
- Gebruikersfouten: `raise Fout("tekst voor mensen")`. Gelukt: `gelukt("...")`. Na een POST altijd een redirect.
- Elk formulier krijgt `{{ csrf() }}`. Nieuwe pagina's vragen om inloggen, tenzij ze in `rechten.OPEN` staan.
- Rechten: `heeft_rol(ik, 'beheerder')` of `@rol_vereist("beheerder")`; geen rechten = 404.
- Database: een nieuwe migratie onderaan `app/migraties.py`; een bestaande nooit aanpassen.
- Verwijderen = prullenbak (`prullenbak.verwijder`). Belangrijke acties in het activiteitenlog (`log(...)`).
- Pagina's krijgen een blok `{% block uitleg %}` met "Hoe werkt dit?" in gewone taal.
- Elke oplevering: bovenaan `app/nieuws.md` een bericht voor de gebruikers (`## JJJJ-MM-DD · Titel` + uitleg in gewone
  taal), in dezelfde commit. Ook bij iets onder de motorkap: zeg waarom of wat het oplevert. Besluit 18.

## Iets naar de basis brengen (besluit 16)

Gebouwd in een app, maar nuttig voor alle apps? Henk kan altijd zeggen "dit moet in de basis". Claude stelt ook
zelf onderdelen voor die breder bruikbaar zijn, ook als nog maar één app ze gebruikt (versoepeld 2026-11-14); Henk
beslist. **Basis eerst** (besluit 16, 2026-11-17): eerst hier bouwen en proberen, daarna in de app overnemen. Dan:
1. Deze repo erbij halen (add_repo) en het onderdeel hier algemeen maken: zonder app-specifieke stukken, met een
   voorbeeld in de stijlgids en een test.
2. Versie ophogen in `app/config.py` (`BASIS_VERSIE`) en een regel in `CHANGELOG.md` (wat, en in welk bestand).
3. Is het ook een afspraak of regel: in `docs/besluiten.md` en een kaartje om de skill henk-apps bij te werken.
4. Andere apps krijgen het alleen als Henk erom vraagt ("neem over wat er sinds versie X bij is").

## Werkwijze

- Eerst een voorstel, dan bouwen. Keuzes als letters met een advies. Regels worden pas regels als Henk ze besluit.
- Niets verwijderen of hernoemen zonder toestemming. Zeg bij elke wijziging welke omgeving je raakt.
- Voor het opleveren: `pytest` groen en schermafbeeldingen op 390 en 1100 px, licht en donker.
- Ontwerpregels: schakelaar = aan/uit, knop = actie, één hoofdknop per pagina, zo min mogelijk overbodige knopjes.
- Let op Henks usage: werk in delen, lees alleen de stukken code die je nodig hebt.
