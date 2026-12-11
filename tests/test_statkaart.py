"""Statistiekkaart (0.7.0): macro statkaart en het voorbeeld in de stijlgids."""
from flask import render_template_string

M = '{% from "_onderdelen.html" import statkaart, staaf_delen with context %}'


def _html(app, aanroep):
    with app.test_request_context("/"):
        return render_template_string(M + "{{ " + aanroep + " }}")


def test_statkaart_eenvoudig(app):
    h = _html(app, "statkaart('Totaal', '48.120', 'sinds 2015')")
    assert h.startswith('<div class="statkaart">') and h.rstrip().endswith("</div>")
    assert '<span class="statkaart__waarde">48.120</span>' in h and "statkaart__verschil" not in h


def test_statkaart_verschil_en_link(app):
    h = _html(app, "statkaart('Deze maand', '1.284', verschil=12, ten_opzichte='1–17 oktober', url='/x', breed=True)")
    assert h.startswith('<a class="statkaart statkaart--link statkaart--breed" href="/x">')
    assert '<span aria-hidden="true">▲ 12 %</span><span class="onzichtbaar">12 % meer dan</span>' in h and "1–17 oktober" in h
    h = _html(app, "statkaart('X', '1', verschil=-4)")
    assert "▼ 4 %" in h and "4 % minder dan" in h
    h = _html(app, "statkaart('X', '1', verschil=0, ten_opzichte='vorige week')")
    assert "= 0 %" in h and "evenveel als" in h


def test_stijlgids_statistiek(client):
    tekst = client.get("/beheer/stijlgids").get_data(as_text=True)
    assert 'id="statistiek"' in tekst and tekst.count('class="statkaart') >= 3


def test_statkaart_kort_en_keer(app):
    """0.20.0: korte vorm "vs vorige maand", de precieze vergelijking in title; boven 999 % "×20"."""
    h = _html(app, "statkaart('X', '1', verschil=25, ten_opzichte='1–20 oktober', vs='vorige maand')")
    assert 'title="t.o.v. 1–20 oktober"' in h and '<span aria-hidden="true">vs</span> vorige maand' in h
    assert "t.o.v.</span>" not in h
    h = _html(app, "statkaart('X', '1', verschil=1900, vs='vorig jaar')")
    assert "▲ ×20" in h and "20 keer zoveel als" in h and "1900 %" not in h


def test_getal_link(client):
    """0.25.0: een getal dat iets telt als link: component in stijl.css, voorbeeld in de stijlgids, tikvlak 44 px."""
    tekst = client.get("/beheer/stijlgids").get_data(as_text=True)
    assert tekst.count('class="getal-link"') >= 2 and "Getal als link" in tekst
    css = open("app/static/stijl.css").read()
    assert ".getal-link {" in css and "underline dotted" in css and "height: var(--tikvlak)" in css
    assert ".statkaart--link .statkaart__waarde" in css


def test_staaf_delen_en_wiekaart(app, client):
    """0.26.0: staaf in delen (SVG, geen style) en wiekaart (popover met per persoon een aantal)."""
    h = _html(app, "staaf_delen([{'breedte': 40, 'klasse': 'a', 'naam': 'A 4'}, {'breedte': 0, 'klasse': '', 'naam': 'leeg'}, {'breedte': 20, 'klasse': '', 'naam': 'B 2'}])")
    assert h.count("<rect") == 2 and 'x="0.00"' in h and 'x="40.00"' in h and "style=" not in h and "<title>A 4</title>" in h
    tekst = client.get("/beheer/stijlgids").get_data(as_text=True)
    assert 'popovertarget="sg-wiekaart"' in tekst and 'id="sg-wiekaart" popover' in tekst and tekst.count('class="wiekaart__rij"') == 3


def test_wiekaart_losse_knop(app):
    with app.test_request_context("/"):
        h = render_template_string('{% from "_onderdelen.html" import wiekaart, wiekaart_knop with context %}'
                                   '{% call wiekaart_knop("w1", "Wie") %}x{% endcall %}'
                                   '{% call wiekaart("w1", "T", [{"naam": "A", "aantal": "3", "url": none, "klasse": ""}], knop=False) %}{% endcall %}')
    assert h.count("<button") == 1 and 'popovertarget="w1"' in h and 'id="w1" popover' in h


def test_statkaart_doel(app, client):
    """0.33.0: doelregel onder het verschil; gehaald = ✓ met tekst voor schermlezers; uitleg in de title."""
    h = _html(app, "statkaart('X', '1', verschil=5, doel='nog 381 · 43 per dag', doel_uitleg='doel: 1.241')")
    assert '<span class="statkaart__doel" title="doel: 1.241">nog 381 · 43 per dag</span>' in h
    assert h.index("statkaart__verschil") < h.index("statkaart__doel") and "✓" not in h
    h = _html(app, "statkaart('X', '1', doel='gemiddeld 39 per dag', doel_gehaald=True)")
    assert '<span aria-hidden="true">✓</span><span class="onzichtbaar">doel gehaald:</span> gemiddeld 39 per dag' in h
    assert "title=" not in h
    assert "statkaart__doel" not in _html(app, "statkaart('X', '1')")
    assert ".statkaart__doel {" in open("app/static/stijl.css").read()
    assert "statkaart__doel" in client.get("/beheer/stijlgids").get_data(as_text=True)
