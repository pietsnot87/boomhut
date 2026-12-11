"""Filters (0.3.0): filterbalk, kiezer en keuzeknoppen. Zonder script moeten ze gewoon werken (vinkjes, url)."""
from flask import render_template_string

MACRO = '{% from "_onderdelen.html" import filterbalk, kiezer, keuzeknoppen with context %}'


def _render(app, tekst, **ctx):
    with app.test_request_context():
        return render_template_string(MACRO + tekst, **ctx)


def test_kiezer_zonder_script_vinkjes(app):
    html = _render(app, "{{ kiezer('kleur', 'Kleuren', [('rood', 'Rood'), ('groen', 'Groen', 'stip-groen')], ['groen']) }}")
    assert 'data-kiezer' in html and '<legend class="veld__label"' in html
    assert 'name="kleur" value="rood">' in html                     # niet gekozen
    assert 'name="kleur" value="groen" checked>' in html            # gekozen
    assert 'kiezer__vinkje stip-groen' in html and 'kiezer__stip' in html
    assert 'kiezer__invoer' not in html                              # vaste lijst: geen tekstveld


def test_kiezer_vrij_houdt_onbekende_waarden_vast(app):
    html = _render(app, "{{ kiezer('tag', 'Tags', gekozen=['shoegaze', 'post-rock'], vrij=True, bron='/tags.json') }}")
    assert 'value="shoegaze" checked' in html and 'value="post-rock" checked' in html
    assert 'data-vrij' in html and 'data-bron="/tags.json"' in html
    assert 'class="invoer kiezer__invoer"' in html and 'name="tag"' in html


def test_kiezer_getallen_als_waarde(app):
    html = _render(app, "{{ kiezer('wie', 'Wie', [(1, 'Een'), (2, 'Twee')], ['2']) }}")
    assert 'value="2" checked' in html and 'value="1" checked' not in html


def test_kiezer_met_extra(app):
    html = _render(app, "{% call kiezer('k', 'K', [('a', 'A')]) %}<span>extra</span>{% endcall %}")
    assert 'kiezer__extra' in html and '<span>extra</span>' in html


def test_keuzeknoppen(app):
    html = _render(app, "{{ keuzeknoppen('hoe', 'Combinatie', [('een', 'Minstens één'), ('alle', 'Allemaal')], 'alle') }}")
    assert 'type="radio" name="hoe" value="alle" checked' in html
    assert 'value="een" checked' not in html
    standaard = _render(app, "{{ keuzeknoppen('hoe', 'C', [('een', 'E'), ('alle', 'A')]) }}")
    assert 'value="een" checked' in standaard                         # niets gekozen: de eerste


def test_filterbalk(app):
    html = _render(app, "{% call filterbalk('/lijst', actief=2, wis_url='/lijst') %}<i>veld</i>{% endcall %}")
    assert '<details class="filters" data-filters>' in html and "· 2 actief" in html     # 0.14.0: altijd ingeklapt
    assert 'method="get" action="/lijst"' in html and '<i>veld</i>' in html
    assert 'Wis filters' in html
    # 0.27.2: knop buiten het formulier, er via form= aan gekoppeld; extra op dezelfde regel
    assert 'id="filterbalk-/lijst"' in html and 'type="submit" form="filterbalk-/lijst"' in html
    assert html.index('</form>') < html.index('class="filters__voet"') < html.index('type="submit"')
    zonder = _render(app, "{% call filterbalk('/lijst') %}{% endcall %}")
    assert 'Wis filters' not in zonder and 'actief' not in zonder


def test_filterbalk_sortering_en_extra(app):
    """0.14.0: sorteerkeuze in het paneel (op de telefoon) en extra html onder het formulier."""
    from werkzeug.datastructures import MultiDict
    from app.sortering import Kolom, sortering_uit
    s = sortering_uit(MultiDict(), {"naam": Kolom("Naam", "op", "A–Z", "Z–A")}, "naam")
    html = _render(app, "{% call filterbalk('/lijst', sortering=s, extra='<b>x</b>' | safe) %}{% endcall %}", s=s)
    assert 'class="filters__sorteren"' in html and "sorteerkeuze" in html and "· Naam" in html
    assert '<div class="filters__extra"><b>x</b></div>' in html and html.index("filters__extra") > html.index("</form>")


def test_stijlgids_leest_meerdere_waarden_uit_de_url(client):
    html = client.get("/beheer/stijlgids?sg-kleur=rood&sg-kleur=blauw&sg-woord=jazz").get_data(as_text=True)
    assert 'value="rood" checked' in html and 'value="blauw" checked' in html and 'value="groen" checked' not in html
    assert 'value="jazz" checked' in html
    assert 'Gekozen: rood, blauw, jazz' in html


def test_compacte_lijst_en_periode_css():
    """0.14.0: ranglijstrij 56 px (geen tussenruimte, smalle padding), tikvlak op de naamlink bij aanraken,
    Anders… in de periodebalk."""
    css = open("app/static/stijl.css", encoding="utf-8").read()
    rij = css[css.index(".ranglijst__rij {"):css.index("}", css.index(".ranglijst__rij {"))]
    assert "min-height: 56px" in rij and "gap: 0 var(--ruimte-3)" in rij and "padding: var(--ruimte-1)" in rij
    assert ".ranglijst__titel a::after { content: \"\"; position: absolute; inset: -11px -6px; }" in css
    assert ".periodekeuze__anders-tekst" in css and "@media (min-width: 40rem) { .filters > .filters__kop { display: none; } }" not in css


def test_periodekeuze_anders_in_de_balk(client):
    html = client.get("/beheer/stijlgids").get_data(as_text=True)
    balk = html.split('<div class="periodekeuze">')[1]
    assert balk.index("periodekeuze__vast") < balk.index("periodekeuze__anders") and "periodekeuze__anders-tekst" in balk


def test_filterkop_op_een_regel(app):
    """0.20.0: de kop van het filterpaneel breekt niet af; de sortering valt weg met "…"."""
    css = open(app.static_folder + "/stijl.css").read()
    assert ".filters > .filters__kop { white-space: nowrap; }" in css and "text-overflow: ellipsis" in css


def test_compact_paneel_en_rij_in_stylesheet(app):
    """0.27.0 (H12 4.1): velden in het paneel 40 px, aanraken 44 px; kleine velden naast elkaar."""
    css = open(app.static_folder + "/stijl.css", encoding="utf-8").read()
    assert ".filters__paneel { --veld-hoogte: 40px;" in css
    assert "@media (pointer: coarse) { .filters__paneel { --veld-hoogte: var(--tikvlak); } }" in css
    assert ".filterbalk__rij {" in css
    assert ".filterbalk > .keuzeknoppen:has(.keuzeknoppen__knop:nth-child(3)) { grid-column: span 2; }" in css   # 0.27.1


def test_kiezer_blijft_open(app):
    """0.27.0 (H12 4.2): Klaar sluit; een klik op een optie die opnieuw getekend is, telt niet als 'ernaast'."""
    js = open(app.static_folder + "/app.js", encoding="utf-8").read()
    assert '"kiezer__uitklap"' in js and '"Klaar"' in js
    assert "e.target.isConnected && !veld.contains(e.target)" in js


def test_stijlgids_volgorde_bovenaan(client):
    html = client.get("/beheer/stijlgids").get_data(as_text=True)
    assert 'id="volgorde"' in html and html.count('class="paginavolgorde__stap"') == 7
    assert 'class="filterbalk__rij"' in html
