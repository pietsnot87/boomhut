"""Periodebalk, veld Periode en veld uit (0.37.0, besluit 28)."""
from datetime import datetime

import pytest
from flask import render_template_string
from werkzeug.datastructures import MultiDict

from app import kalender, periode as periode_mod, tijd
from app.periode import periode_uit

V = {"7": ("7 dagen", 7), "30": ("30 dagen", 30), "alles": ("Alles", None)}
NU = datetime(2026, 11, 17, 21, 30, tzinfo=tijd.ZONE)


@pytest.fixture(autouse=True)
def vaste_tijd(monkeypatch):
    monkeypatch.setattr(periode_mod.tijd, "nu", lambda: NU)


def P(standaard="maand", **a):
    return periode_uit(MultiDict(a), V, standaard, eerste_jaar=2005)


def gekozen(p):
    return [t for _, t, g in p.balk()["keuzes"] if g]


def test_kalendersleutels_en_standaard():
    p = P()
    assert (p.sleutel, p.soort, p.omschrijving, p.kalender.sleutel) == ("2026-11", "maand", "november 2026", "2026-11")
    assert P("dag").sleutel == "2026-11-17" and P("30").sleutel == "30"
    for sleutel, soort in (("2026-W47", "week"), ("2026-11-03", "dag"), ("2024", "jaar"), ("2025-lente", "seizoen")):
        q = P(periode=sleutel)
        assert (q.sleutel, q.soort, q.is_kalender) == (sleutel, soort, True)
        assert q.begin == q.kalender.begin and q.eind == q.kalender.eind
    assert P(periode="2026-12").sleutel == "2026-11"          # toekomst: standaard
    assert P(periode="2004").sleutel == "2026-11"             # vóór het eerste jaar
    assert P(periode="30").omschrijving == "laatste 30 dagen" and P(periode="alles").omschrijving == "alles"


def test_ga_naar():
    assert P(periode="naar", naar_jaar="2023", naar_maand="03").sleutel == "2023-03"
    assert P(periode="naar", naar_jaar="2023").sleutel == "2023"
    fout = P(periode="naar", naar_jaar="")
    assert fout.fout and fout.sleutel == "2026-11"


def test_oude_urls_blijven_werken():
    assert P(periode="30").is_vast and P(periode="2024").soort == "jaar"
    e = P(periode="eigen", van="2024-03-01", tot="2024-06-30")
    assert e.soort == "eigen" and e.url() == {"periode": "eigen", "van": "2024-03-01", "tot": "2024-06-30"}
    assert P(periode="eigen", van="2024-02-30").fout and P(periode="eigen", van="2024-02-30").sleutel == "2026-11"


def test_balk():
    p = P(periode="2026-11-03")
    b = p.balk()
    assert [k[:2] for k in b["keuzes"]] == [("2026-11-03", "Dag"), ("2026-W45", "Week"), ("2026-11", "Maand"),
                                           ("2026", "Jaar"), ("alles", "Alles")]
    assert gekozen(p) == ["Dag"] and b["vorige"].sleutel == "2026-11-02" and b["volgende"].sleutel == "2026-11-04"
    assert b["nu"][0].sleutel == "2026-11-17" and b["nu"][1] == "Vandaag"
    nu = P().balk()                                           # deze maand: geen volgende, geen "Deze maand"
    assert nu["volgende"] is None and nu["nu"] is None
    assert gekozen(P(periode="alles")) == ["Alles"] and P(periode="alles").balk()["vorige"] is None
    vast = P(periode="30").balk()                             # vast stuk: niets gekozen, geen pijlen, wissel = nu
    assert not gekozen(P(periode="30")) and vast["vorige"] is None and vast["keuzes"][0][0] == "2026-11-17"
    eigen = P(periode="eigen", van="2024-03-01", tot="2024-06-30").balk()   # wissel blijft bij het eind van het bereik
    assert eigen["keuzes"][2][0] == "2024-06" and eigen["vorige"] is None
    assert kalender.vorige_volgende(kalender.uit_sleutel("2005", nu=NU), 2005, NU)[0] is None


def test_macros(app):
    with app.test_request_context("/beheer/stijlgids?periode=2026-11-03&sg_pb_soort=b"):
        p = P(periode="2026-11-03")
        h = render_template_string('{% from "_onderdelen.html" import periodebalk, periodeveld, veld_uit, veld with context %}'
                                   "{{ periodebalk(p) }}{{ periodeveld(p) }}"
                                   "{% call veld_uit(['sg_pb_soort']) %}{{ veld('sg_pb_soort', 'Soort') }}{% endcall %}", p=p)
    assert 'aria-label="Periode"' in h and 'aria-current="true">Dag</a>' in h
    assert 'href="/beheer/stijlgids?periode=2026-W45&amp;sg_pb_soort=b"' in h             # wissel houdt de rest vast
    assert "rel=\"prev\"" in h and ">Vandaag</a>" in h and "dinsdag 3 november 2026" in h
    assert '<option value="2026-11-03" selected>' in h and ">Laatste 7 dagen</option>" in h
    assert '<option value="eigen">Eigen bereik…</option>' in h and 'name="naar_jaar" data-weg-als-leeg' in h
    assert '<input type="hidden" name="sg_pb_soort" value="b">' in h
    assert '<fieldset class="veld--uit" disabled>' in h and "Geldt hier niet" in h
    with app.test_request_context("/?periode=30"):
        h = render_template_string('{% from "_onderdelen.html" import periodebalk, periodeveld with context %}'
                                   "{{ periodebalk(p) }}{{ periodeveld(p) }}", p=P(periode="30"))
    assert 'aria-current' not in h and 'rel="prev"' not in h and '<h2 class="bladeren__naam">Laatste 30 dagen</h2>' in h
    assert "bladeren__pijl--uit" in h                                     # 0.38.0: zelfde hoogte, pijlen uit
    assert '<option value="30" selected>Laatste 30 dagen</option>' in h


def test_stijlgids(client):
    h = client.get("/beheer/stijlgids?periode=2026-W40").get_data(as_text=True)
    assert 'id="periodebalk"' in h and "week 40 van 2026" in h and 'class="periodeveld"' in h and "veld--uit" in h


def test_filterkop_met_periode(app):
    with app.test_request_context("/"):
        t = '{% from "_onderdelen.html" import filterbalk with context %}{% call filterbalk("/", periode=p) %}{% endcall %}'
        vast = render_template_string(t, p=P(periode="30"))
        kal = render_template_string(t, p=P(periode="2026-11"))
    assert '<span class="filters__actief">· laatste 30 dagen</span>' in vast and "filters__actief" not in kal


def test_alles_heeft_ook_een_naamregel(app):
    """0.38.0: bij Alles staat de regel er ook, zodat de balk overal even hoog is."""
    with app.test_request_context("/?periode=alles"):
        h = render_template_string('{% from "_onderdelen.html" import periodebalk with context %}{{ periodebalk(p, sinds="2005-05-25") }}',
                                   p=P(periode="alles"))
    assert '<h2 class="bladeren__naam">Alles</h2>' in h and "sinds 2005-05-25" in h and 'rel="prev"' not in h


def test_weergavebalk(app):
    with app.test_request_context("/"):
        h = render_template_string('{% from "_onderdelen.html" import weergavebalk with context %}'
                                   "{{ weergavebalk([('a', 'Brood', '/a'), ('b', 'Gebak', '/b?x=1')], 'b') }}")
    assert '<nav class="tabbladen weergavebalk__tabs" aria-label="Weergave">' in h
    assert '<a class="tabbladen__tab" href="/a">Brood</a>' in h and 'href="/b?x=1" aria-current="page">Gebak</a>' in h
