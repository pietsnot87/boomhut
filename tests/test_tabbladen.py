"""Tabbladen (0.15.0): delen van een pagina als links met een eigen url."""
from flask import render_template_string

MACRO = '{% from "_onderdelen.html" import tabbladen with context %}'


def _render(app, url, tekst, **ctx):
    with app.test_request_context(url):
        return render_template_string(MACRO + tekst, **ctx)


def test_tabbladen_urls_en_gekozen(app):
    t = "{{ tabbladen('Delen', 'deel', [('a', 'Alfa'), ('b', 'Beta')], gekozen, standaard='a') }}"
    html = _render(app, "/beheer/stijlgids?deel=b&periode=30", t, gekozen="b")
    assert '<nav class="tabbladen" aria-label="Delen">' in html
    assert 'aria-current="page">Beta</a>' in html and 'aria-current="page">Alfa' not in html
    alfa = html.split(">Alfa<")[0].rsplit('href="', 1)[1]
    assert "deel=" not in alfa and "periode=30" in alfa                   # standaard zonder parameter, rest blijft
    assert "deel=b" in html.split(">Beta<")[0].rsplit('href="', 1)[1]


def test_tabbladen_in_stijlgids_en_css(client):
    html = client.get("/beheer/stijlgids?sg-deel=ritme").get_data(as_text=True)
    assert 'id="tabbladen"' in html and 'aria-current="page">Ritme</a>' in html
    css = open("app/static/stijl.css", encoding="utf-8").read()
    assert ".tabbladen__tab[aria-current=\"page\"]" in css and "min-height: var(--tikvlak)" in css.split(".tabbladen__tab {")[1].split("}")[0]
