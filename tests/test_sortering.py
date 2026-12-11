"""Sorteren op kolom (0.5.0): sortering_uit, url_met, sorteerkop/sorteerkeuze en de ranglijst in de stijlgids."""
from flask import render_template_string
from werkzeug.datastructures import MultiDict

from app.sortering import Kolom, sortering_uit

K = {"aantal": Kolom("Aantal", "neer", "minste eerst", "meeste eerst"), "naam": Kolom("Naam", "op", "A–Z", "Z–A")}


def test_sortering_uit_de_url():
    s = sortering_uit(MultiDict(), K, "aantal")
    assert (s.kolom, s.richting, s.neer, s.is_standaard) == ("aantal", "neer", True, True)
    s = sortering_uit(MultiDict({"sorteer": "naam"}), K, "aantal")
    assert (s.kolom, s.richting) == ("naam", "op") and s.label == "Naam, A–Z"
    s = sortering_uit(MultiDict({"sorteer": "naam", "richting": "neer"}), K, "aantal")
    assert s.richting == "neer" and s.label == "Naam, Z–A"
    s = sortering_uit(MultiDict({"sorteer": "naam; DROP TABLE x", "richting": "zijwaarts"}), K, "aantal")
    assert (s.kolom, s.richting) == ("aantal", "neer")                    # onbekend = standaard, nooit url-tekst


def test_volgende_en_args():
    s = sortering_uit(MultiDict(), K, "aantal")
    assert s.volgende("aantal") == "op" and s.volgende("naam") == "op"
    assert s.args("naam") == {"sorteer": "naam", "richting": None, "pagina": None}
    assert s.args("aantal") == {"sorteer": None, "richting": "op", "pagina": None}   # zelfde kolom: omdraaien
    s = sortering_uit(MultiDict({"sorteer": "naam"}), K, "aantal")
    assert s.args("naam") == {"sorteer": "naam", "richting": "neer", "pagina": None}
    assert s.args("aantal") == {"sorteer": None, "richting": None, "pagina": None}   # terug naar de standaard
    assert [k[:3] for k in s.keuzes()] == [("aantal", "neer", "Aantal, meeste eerst"), ("aantal", "op", "Aantal, minste eerst"),
                                          ("naam", "op", "Naam, A–Z"), ("naam", "neer", "Naam, Z–A")]
    assert [k[3] for k in s.keuzes()] == [False, False, True, False]


def test_url_met(app):
    with app.test_request_context("/beheer/stijlgids?tag=a&tag=b&pagina=3&sorteer=naam"):
        from app.url import url_met
        assert url_met(sorteer=None, richting="op") == "/beheer/stijlgids?tag=a&tag=b&richting=op"   # pagina valt weg
        assert url_met(pagina=2) == "/beheer/stijlgids?tag=a&tag=b&sorteer=naam&pagina=2"


def test_sorteerkop_en_keuze(app):
    with app.test_request_context("/beheer/stijlgids?sorteer=naam"):
        s = sortering_uit(MultiDict({"sorteer": "naam"}), K, "aantal")
        html = render_template_string('{% from "_onderdelen.html" import sorteerkop, sorteerkeuze with context %}'
                                      "{{ sorteerkop('naam', s) }}|{{ sorteerkop('aantal', s) }}|{{ sorteerkeuze(s) }}", s=s,
                                      url_met=__import__("app.url", fromlist=["url_met"]).url_met)
    naam, aantal, keuze = html.split("|")
    assert 'class="sorteerkop is-actief" href="/beheer/stijlgids?sorteer=naam&amp;richting=neer"' in naam
    assert "#i-op" in naam and ", gesorteerd: A–Z" in naam
    assert 'class="sorteerkop" href="/beheer/stijlgids"' in aantal and "gesorteerd" not in aantal
    assert "<summary" in keuze and "Sorteren: Naam, A–Z" in keuze and 'aria-current="true">Naam, A–Z</a>' in keuze
    assert 'href="/beheer/stijlgids?sorteer=naam&amp;richting=neer">Naam, Z–A</a>' in keuze


def test_stijlgids_ranglijst_sorteert_rang_blijft(client):
    t = lambda naam: f'ranglijst__titel">{naam}<'
    html = client.get("/beheer/stijlgids").get_data(as_text=True)
    deel = html.split('id="ranglijst"')[1].split("</section>")[0]
    assert deel.index(t("Utrecht")) < deel.index(t("Groningen")) < deel.index(t("Sneek"))          # meeste inwoners eerst
    html = client.get("/beheer/stijlgids?sorteer=naam").get_data(as_text=True)
    deel = html.split('id="ranglijst"')[1].split("</section>")[0]
    assert deel.index(t("Amersfoort")) < deel.index(t("Assen")) < deel.index(t("Utrecht"))
    rij = deel.split('<li class="ranglijst__rij">')[1]
    assert '<span class="ranglijst__rang">3</span>' in rij and ">Amersfoort<" in rij             # nummer blijft: op inwoners
    html = client.get("/beheer/stijlgids?sorteer=provincie&richting=neer").get_data(as_text=True)
    deel = html.split('id="ranglijst"')[1].split("</section>")[0]
    assert deel.index(t("Middelburg")) < deel.index(t("Amersfoort"))                               # Zeeland vóór Utrecht
