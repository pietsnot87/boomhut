"""0.18.0: Hoe werkt dit? bij de titel, kop op de telefoon, Uitloggen onderaan Meer."""
from flask import render_template_string


def test_uitleg_direct_onder_de_kop(client):
    html = client.get("/beheer/stijlgids").get_data(as_text=True)
    knop, blok = html.index("data-uitlegknop"), html.index('id="uitleg"')
    h1 = html.index("<h1")
    assert h1 < knop < blok < html.index('class="sectie"')   # ? naast de titel, uitleg vóór de rest van de pagina
    assert html.count('id="uitleg"') == 1 and 'class="uitleg uitleg--los"' not in html
    assert "Elk nieuw onderdeel krijgt hier een voorbeeld" in html[blok:]


def test_uitleg_zonder_kop_bovenaan(app):
    sjabloon = ('{% extends "base.html" %}{% block inhoud %}<p id="inhoud-zelf">x</p>{% endblock %}'
                '{% block uitleg %}<p>Zo werkt het.</p>{% endblock %}')
    with app.test_request_context("/"):
        html = render_template_string(sjabloon)
    assert html.index('class="uitleg uitleg--los"') < html.index("Zo werkt het.") < html.index('id="inhoud-zelf"')
    assert "data-uitlegknop" not in html


def test_geen_uitleg_geen_knop(app):
    with app.test_request_context("/"):
        html = render_template_string('{% extends "base.html" %}{% from "_onderdelen.html" import paginakop with context %}'
                                      "{% block inhoud %}{{ paginakop('Titel') }}{% endblock %}")
    assert "data-uitlegknop" not in html and 'class="uitleg' not in html


def test_kop_telefoon_en_meer(client):
    assert client.get("/beheer/").get_data(as_text=True).count('class="kopmenu kopmenu--breed"') == 2   # Boomhut: alleen in het beheer
    html = client.get("/meer").get_data(as_text=True)           # Over en Beheer: niet op de telefoon
    assert html.index(">Uitloggen<", html.index("<main")) > html.index(">Stijlgids<", html.index("<main"))
    css = open("app/static/stijl.css", encoding="utf-8").read()
    assert ".kopmenu--breed { display: none; }" in css.split("@media (max-width: 759px) {")[1].split("}")[0] + "}"
