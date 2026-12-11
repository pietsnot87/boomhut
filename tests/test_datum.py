"""Datums in lijsten (0.13.0, besluit 20): tijd.kort en het filter |moment."""
from datetime import date, datetime

from flask import render_template_string

from app import tijd

NU = datetime(2026, 11, 20, 14, 30, tzinfo=tijd.ZONE)


def test_kort(monkeypatch):
    monkeypatch.setattr(tijd, "nu", lambda: NU)
    assert tijd.kort("2026-11-20T10:15:00+01:00") == "vandaag 10:15"
    assert tijd.kort(datetime(2026, 11, 19, 22, 10, tzinfo=tijd.ZONE)) == "gisteren 22:10"
    assert tijd.kort("2026-11-18T09:05:00") == "2026-11-18 09:05"
    assert tijd.kort(date(2026, 11, 19)) == "gisteren" and tijd.kort(date(2026, 1, 2)) == "2026-01-02"
    assert tijd.kort("2026-11-20T10:15:00+01:00", met_tijd=False) == "vandaag"
    assert tijd.kort(None) == "" and tijd.kort("") == ""
    # UTC wordt Amsterdamse tijd: 23:30 UTC op de 19e is 00:30 op de 20e
    assert tijd.kort(datetime.fromisoformat("2026-11-19T23:30:00+00:00")) == "vandaag 00:30"


def test_filter_moment(app, monkeypatch):
    monkeypatch.setattr(tijd, "nu", lambda: NU)
    with app.test_request_context("/"):
        h = render_template_string("{{ a | moment }}|{{ b | moment(False) }}|{{ c | moment }}",
                                   a="2026-11-20T10:15:00+01:00", b="2026-11-01T08:00:00+01:00", c=None)
    assert h == '<span class="datum">vandaag 10:15</span>|<span class="datum">2026-11-01</span>|'


def test_datum_breekt_niet_af_en_kaart_twee_regels():
    css = open("app/static/stijl.css", encoding="utf-8").read()
    assert ".datum { white-space: nowrap; }" in css
    blok = css[css.index(".statkaart__sub {"):css.index("}", css.index(".statkaart__sub {"))]
    assert "line-clamp: 2" in blok


def test_stijlgids_datums(client):
    tekst = client.get("/beheer/stijlgids").get_data(as_text=True)
    assert 'id="datums"' in tekst and '<span class="datum">vandaag ' in tekst and '<span class="datum">gisteren ' in tekst
