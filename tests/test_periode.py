"""Periodekeuze (0.6.0): periode_uit, url_velden, de macro periodekeuze en het voorbeeld in de stijlgids."""
from datetime import datetime

import pytest
from flask import render_template_string
from werkzeug.datastructures import MultiDict

from app import periode as periode_mod, tijd
from app.periode import periode_uit

V = {"7": ("7 dagen", 7, "7 d"), "30": ("30 dagen", 30), "alles": ("Alles", None)}
NU = datetime(2026, 11, 17, 21, 30, tzinfo=tijd.ZONE)


@pytest.fixture(autouse=True)
def vaste_tijd(monkeypatch):
    monkeypatch.setattr(periode_mod.tijd, "nu", lambda: NU)


def P(**a):
    return periode_uit(MultiDict(a), V, "30", eerste_jaar=2005)


def test_vaste_periodes():
    p = P()
    assert (p.sleutel, p.soort, p.label, p.is_vast, p.fout) == ("30", "vast", "30 dagen", True, None)
    assert p.begin == datetime(2026, 10, 18, 21, 30, tzinfo=tijd.ZONE) and p.eind is None
    a = P(periode="alles")
    assert a.is_alles and a.begin_ts is None and a.eind_ts is None
    assert P(periode="onzin").sleutel == "30" and P(periode="1999").sleutel == "30" and P(periode="2027").sleutel == "30"
    assert [k[:2] for k in p.keuzes()] == [("7", "7 dagen"), ("30", "30 dagen"), ("alles", "Alles")]
    assert p.keuzes()[0][2] == {"periode": "7", "van": None, "tot": None, "pagina": None}
    assert p.jaren[0] == 2026 and p.jaren[-1] == 2005


def test_kalenderjaar():
    p = P(periode="2024")
    assert (p.soort, p.label, p.is_vast) == ("jaar", "2024", False)
    assert p.begin == datetime(2024, 1, 1, tzinfo=tijd.ZONE) and p.eind == datetime(2025, 1, 1, tzinfo=tijd.ZONE)
    assert p.eind_ts - p.begin_ts == 366 * 86400                                        # schrikkeljaar, in Amsterdamse tijd
    assert P(periode="2005").soort == "jaar" and P(periode="2026").soort == "jaar"


def test_eigen_bereik():
    p = P(periode="eigen", van="2024-03-01", tot="2024-06-30")
    assert (p.soort, p.label, p.van, p.tot) == ("eigen", "2024-03-01 t/m 2024-06-30", "2024-03-01", "2024-06-30")
    assert p.begin == datetime(2024, 3, 1, tzinfo=tijd.ZONE) and p.eind == datetime(2024, 7, 1, tzinfo=tijd.ZONE)   # tot telt mee
    assert P(periode="eigen", van="2024-03-01", tot="2024-03-01").eind == datetime(2024, 3, 2, tzinfo=tijd.ZONE)  # één dag
    v = P(periode="eigen", van="2020-01-01")
    assert v.label == "vanaf 2020-01-01" and v.eind is None
    t = P(periode="eigen", tot="2010-12-31")
    assert t.label == "t/m 2010-12-31" and t.begin is None


@pytest.mark.parametrize("args, fout", [
    ({"van": "2024-02-30"}, "bestaat niet"), ({"van": "morgen"}, "bestaat niet"), ({}, "begin- of einddatum"),
    ({"van": "2024-05-01", "tot": "2024-04-30"}, "na de einddatum")])
def test_onmogelijk_bereik(args, fout):
    p = P(periode="eigen", **args)
    assert p.sleutel == "30" and p.is_vast and fout in p.fout


def test_url_velden_en_macro(app):
    with app.test_request_context("/beheer/stijlgids?periode=2024&tag=a&tag=b&pagina=3&sorteer=naam"):
        from app.url import url_velden
        assert url_velden("periode", "van", "tot") == [("tag", "a"), ("tag", "b"), ("sorteer", "naam")]
        html = render_template_string('{% from "_onderdelen.html" import periodekeuze with context %}{{ periodekeuze(p) }}',
                                      p=P(periode="2024"))
    assert '<summary class="periodekeuze__knop" aria-current="true">' in html and "<span>2024</span>" in html
    assert '<option selected>2024</option>' in html and html.count('<input type="hidden" name="tag"') == 4   # twee formulieren
    assert 'name="sorteer" value="naam"' in html and 'name="pagina"' not in html
    assert 'href="/beheer/stijlgids?periode=7&amp;tag=a&amp;tag=b&amp;sorteer=naam"' in html                # pagina valt weg
    assert '<span class="segment__lang">7 dagen</span><span class="segment__kort" aria-hidden="true">7 d</span>' in html
    assert 'min="2005-01-01" max="2026-12-31"' in html


def test_stijlgids_periode(client):
    tekst = client.get("/beheer/stijlgids?periode=eigen&van=2020-01-01&tot=2020-01-31").get_data(as_text=True)
    assert 'id="periode"' in tekst and "Gekozen: <strong>2020-01-01 t/m 2020-01-31</strong>" in tekst
    assert 'value="2020-01-01"' in tekst
    tekst = client.get("/beheer/stijlgids?periode=eigen&van=2020-02-01&tot=2020-01-01").get_data(as_text=True)
    assert "De begindatum ligt na de einddatum." in tekst and "Gekozen: <strong>30 dagen</strong>" in tekst
    assert "data-periodekeuze open" in tekst
    assert 'value="2020-02-01"' in tekst and 'value="2020-01-01"' in tekst                # ingevuld blijft staan
