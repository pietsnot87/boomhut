"""Bekijk ook (0.16.0): hooguit twee links onderaan een blok."""
from flask import render_template_string


def test_bekijk_ook_hooguit_twee(app):
    with app.test_request_context("/"):
        html = render_template_string('{% from "_onderdelen.html" import bekijk_ook with context %}'
                                      "{{ bekijk_ook([('A', '/a'), ('B', '/b'), ('C', '/c')]) }}|{{ bekijk_ook([]) }}|")
    assert '<p class="bekijk-ook"><span class="bekijk-ook__label">Bekijk ook</span>' in html
    assert 'href="/a"' in html and 'href="/b"' in html and 'href="/c"' not in html and html.endswith("||")


def test_bekijk_ook_tikvlak_en_stijlgids(client):
    css = open("app/static/stijl.css", encoding="utf-8").read()
    assert "min-height: var(--tikvlak)" in css.split(".bekijk-ook__link {")[1].split("}")[0]
    assert 'id="bekijk-ook"' in client.get("/beheer/stijlgids").get_data(as_text=True)
