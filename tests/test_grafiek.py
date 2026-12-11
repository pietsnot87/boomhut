"""Grafiek (0.10.0): schaal, staven, lijnen, de macro en het voorbeeld in de stijlgids."""
from flask import render_template_string

from app import grafiek


def test_schaal_mooie_stappen():
    assert grafiek.schaal(0) == [0, 1]
    assert grafiek.schaal(168) == [0, 50, 100, 150, 200]
    assert grafiek.schaal(7) == [0, 2, 4, 6, 8]
    assert grafiek.schaal(1000) == [0, 250, 500, 750, 1000] or grafiek.schaal(1000)[-1] >= 1000
    assert grafiek.schaal(0.3)[-1] >= 0.3 and len(grafiek.schaal(43000)) <= 6


def test_staven():
    g = grafiek.staven([("a", 50), ("b", 100), ("c", 0)], titel="Test", eenheid="stuks")
    assert [s["h"] for s in g["staven"]] == [50.0, 100.0, 0.0] and g["staven"][1]["y"] == 0
    assert g["staven"][0]["title"] == "a: 50 stuks" and "hoogste b met 100 stuks" in g["samenvatting"]
    assert g["tabel"][1] == ("b", ["100"]) and [t["tekst"] for t in g["y"]] == ["0", "50", "100"]


def test_x_labels_dunnen_uit_vanaf_het_einde():
    g = grafiek.staven([(str(i), i) for i in range(24)], titel="T")
    breed = [x["tekst"] for x in g["x"] if x["breed"]]
    smal = [x["tekst"] for x in g["x"] if x["smal"]]
    assert len(breed) == 12 and breed[-1] == "23" and len(smal) == 6 and set(smal) <= set(breed)
    g = grafiek.staven([(f"2026-{i:02d}", i) for i in range(1, 13)], titel="T")       # lange labels: minder op de telefoon
    smal = [x["tekst"] for x in g["x"] if x["smal"]]
    assert len(smal) <= 3 and smal[-1] == "2026-12"


def test_lijnen_met_gaten():
    g = grafiek.lijnen(["1", "2", "3", "4"], [{"naam": "A", "waarden": [1, None, 3, 4]}, {"naam": "B", "waarden": [2, 2, 2, 2]}],
                       titel="T")
    a, b = g["reeksen"]
    assert len(a["stukken"]) == 2 and a["stukken"][0].count(",") == 2              # los punt: twee keer hetzelfde
    assert a["klasse"] == "grafiek__reeks--1" and b["klasse"] == "grafiek__reeks--2"
    assert g["vakken"][1]["title"] == "2: B 2" and g["tabel"][1] == ("2", ["–", "2"])


def test_macro(app):
    with app.test_request_context("/"):
        h = render_template_string('{% from "_onderdelen.html" import grafiek with context %}{{ grafiek(g) }}',
                                   g=grafiek.lijnen(["x", "y"], [{"naam": "A", "waarden": [1, 2]}, {"naam": "B", "waarden": [2, 1]}],
                                                    titel="Twee lijnen"))
    assert 'role="img" aria-label="Twee lijnen: 2 lijnen over 2 punten"' in h and "<summary>Als tabel</summary>" in h
    assert 'class="grafiek__legenda"' in h and h.count('class="grafiek__lijn') == 2 and "style=" not in h


def test_stijlgids_grafiek(client):
    tekst = client.get("/beheer/stijlgids").get_data(as_text=True)
    assert 'id="grafiek"' in tekst and tekst.count('<figure class="grafiek') == 2


def test_lijnen_aan_uit(app):
    g = grafiek.lijnen(["1", "2"], [{"naam": "A", "waarden": [1, 2], "url": "?a"},
                                    {"naam": "B", "waarden": [900, 900], "uit": True, "url": "?b"}], titel="T")
    assert [r["naam"] for r in g["reeksen"]] == ["A"] and g["y"][-1]["tekst"] == "2"        # B telt niet mee
    assert g["kolommen"] == ["A"] and [x["uit"] for x in g["legenda"]] == [False, True]
    with app.test_request_context("/"):
        h = render_template_string('{% from "_onderdelen.html" import grafiek with context %}{{ grafiek(g) }}', g=g)
    assert 'class="grafiek__legenda--uit"' in h and 'href="?b"' in h and "uit, tik om te tonen" in h


def test_klikbare_grafiek_links_in_svg_en_tabel(app):
    """0.31.0: urls per staaf of vak; SVG-link buiten de tabvolgorde, in Als tabel is het label de link."""
    import pytest
    g = grafiek.staven([("a", 1), ("b", 2)], titel="T", urls=["/x/a", None])
    l = grafiek.lijnen(["a", "b"], [{"naam": "R", "waarden": [1, 2]}], titel="L", urls=[None, "/x/b"])
    with pytest.raises(ValueError):
        grafiek.staven([("a", 1)], titel="T", urls=[])
    with app.test_request_context():
        html = render_template_string('{% from "_onderdelen.html" import grafiek with context %}'
                                      '{{ grafiek(g) }}{{ grafiek(l) }}', g=g, l=l)
    assert html.count('class="grafiek__link" href="/x/a" tabindex="-1"') == 1
    assert '<th scope="row"><a href="/x/a">a</a></th>' in html
    assert '<th scope="row">b</th>' in html                      # staaf b zonder url
    assert html.count('class="grafiek__link"') == 2              # één staaf, één vak
    assert '<th scope="row"><a href="/x/b">b</a></th>' in html
