"""Zoeken (0.4.0): kiezer met zoekbron en de zoekbalk in de kop. Zonder script gewone formulieren en links."""
from flask import render_template_string

MACRO = '{% from "_onderdelen.html" import kiezer, zoekbalk with context %}'


def _render(app, tekst, **ctx):
    with app.test_request_context():
        return render_template_string(MACRO + tekst, **ctx)


def test_kiezer_met_zoekbron(app):
    html = _render(app, "{{ kiezer('plaats', 'Plaatsen', [('Sneek', 'Sneek · Friesland')], ['Sneek'], zoekbron='/zoek.json', zoek_met=['provincie', 'land']) }}")
    assert 'data-zoekbron="/zoek.json"' in html and 'data-zoek-met="provincie land"' in html
    assert 'value="Sneek" checked' in html and 'Sneek · Friesland' in html        # gekozen waarde met eigen tekst
    assert 'class="invoer kiezer__invoer"' in html                               # zonder script: tekstveld


def test_kiezer_zonder_zoekbron_onveranderd(app):
    html = _render(app, "{{ kiezer('k', 'K', [('a', 'A')]) }}")
    assert 'data-zoekbron' not in html and 'data-zoek-met' not in html and 'kiezer__invoer' not in html


def test_zoekbalk(app):
    html = _render(app, "{{ zoekbalk('/zoeken', bron='/suggesties.json', naam='q', label='Zoek een artiest', waarde='abba') }}")
    assert 'data-zoekbalk' in html and 'data-bron="/suggesties.json"' in html
    assert '<a class="zoekbalk__open" href="/zoeken"' in html                    # smal zonder script: link
    assert 'method="get" action="/zoeken" role="search"' in html                # breed zonder script: formulier
    assert 'name="q" type="search"' in html and 'value="abba"' in html
    assert '<label class="onzichtbaar" for="zoekbalk-q">Zoek een artiest</label>' in html


def test_stijlgids_zoekbalk_in_de_kop(client):
    html = client.get("/beheer/stijlgids?provincie=Zeeland&plaats=Goes").get_data(as_text=True)
    kop = html.split('<header class="kop">')[1].split("</header>")[0]
    assert "data-zoekbalk" in kop
    assert 'id="zoeken"' in html and 'value="Goes" checked' in html and 'value="Zeeland" checked' in html


def test_stijlgids_zoekbron(client):
    r = client.get("/beheer/stijlgids/zoek.json?q=ee").get_json()
    assert {x["tekst"] for x in r} >= {"Heerenveen", "Veendam", "Veenendaal"}
    r = client.get("/beheer/stijlgids/zoek.json?q=ee&provincie=Friesland").get_json()
    assert {x["tekst"] for x in r} == {"Heerenveen", "Leeuwarden", "Sneek"} and {x["meta"] for x in r} == {"Friesland"}
    r = client.get("/beheer/stijlgids/zoek.json?q=g").get_json()
    assert r[0]["tekst"] == "Goes"                                                  # begint ermee: eerst
    kop = client.get("/beheer/stijlgids/zoek.json?q=gron&voor=kop").get_json()
    assert kop[0] == {"tekst": "Groningen", "url": "/beheer/stijlgids?provincie=Groningen#zoeken", "meta": "5 plaatsen",
                      "soort": "Provincies"}
    assert kop[1]["soort"] == "Plaatsen" and kop[1]["url"].startswith("/beheer/stijlgids?plaats=Groningen")
    assert client.get("/beheer/stijlgids/zoek.json").get_json() == []


def test_stijlgids_zoekbron_alleen_beheerder(anoniem, lid):
    assert anoniem.get("/beheer/stijlgids/zoek.json?q=a").status_code in (302, 404)
    assert lid.get("/beheer/stijlgids/zoek.json?q=a").status_code == 404
