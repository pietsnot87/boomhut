from app import config
"""Tests voor de kern (deel 1)."""
import re

import pytest

from app import db as dbmod


@pytest.mark.parametrize("url", ["/", "/over", "/nieuw", "/beginscherm", "/meer", "/bewoners",
                                 "/plek/prikbord", "/blaadje", "/?seizoen=lente", "/?seizoen=zomer", "/?seizoen=herfst",
                                 "/?seizoen=winter",
                                 "/beheer/", "/beheer/stijlgids", "/account", "/beheer/gebruikers",
                                 "/beheer/gebruikers/nieuw", "/beheer/activiteit", "/beheer/prullenbak"])
def test_paginas_laden(client, url):
    r = client.get(url)
    assert r.status_code == 200, url
    assert r.headers["Cache-Control"] == "private, no-cache"
    tekst = r.get_data(as_text=True)
    assert "<style" not in tekst and 'style="' not in tekst, "geen losse opmaak in templates (S-regel)"


def test_naam_op_een_plek(client):
    tekst = client.get("/over").get_data(as_text=True)
    assert f"<title>Over · {config.APP_NAAM}</title>" in tekst
    assert f'apple-mobile-web-app-title" content="{config.KORTE_NAAM}"' in tekst


def test_cachebusting(client):
    tekst = client.get("/").get_data(as_text=True)
    assert re.search(r'/static/stijl\.css\?v=\d+', tekst)
    assert re.search(r'/static/app\.js\?v=\d+', tekst)


def test_migraties_twee_keer_draaien(app):
    assert dbmod.migreer(app.config["DATABASE"]) == []   # alles was al gedaan


def test_onbekende_plek_geeft_404(client):
    assert client.get("/plek/kelder").status_code == 404


def test_nieuw_gelukt_geeft_toast_en_prg(client):
    r = client.post("/blaadje", data={"gebruikersnaam": "henk_zaagt", "blaadje": "mos"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/blaadje")
    tekst = client.get(r.headers["Location"]).get_data(as_text=True)
    assert 'class="toast">Je blaadje is bewaard.' in tekst


def test_fout_geeft_vaste_melding_en_bewaart_invoer(client):
    r = client.post("/blaadje", data={"gebruikersnaam": "Niet Goed!", "blaadje": "mos"},
                    headers={"Referer": "http://localhost/blaadje"})
    assert r.status_code == 302
    tekst = client.get("/blaadje").get_data(as_text=True)
    assert "melding--fout" in tekst and "3 tot 20 tekens" in tekst
    assert "Niet Goed!" in tekst


def test_weergave_cookie(client):
    r = client.post("/weergave", data={"thema": "donker", "tekstgrootte": "groot"}, headers={"X-Snel": "1"})
    assert r.get_json() == {"thema": "donker", "tekstgrootte": "groot"}
    tekst = client.get("/").get_data(as_text=True)
    assert 'data-thema="donker"' in tekst and 'data-tekst="groot"' in tekst


def test_weergave_onzin_wordt_genegeerd(client):
    client.post("/weergave", data={"thema": "paars"}, headers={"X-Snel": "1"})
    tekst = client.get("/").get_data(as_text=True)
    assert 'data-thema="paars"' not in tekst


def test_tijd_altijd_amsterdam():
    from app import tijd
    assert tijd.nu().tzinfo.key == "Europe/Amsterdam"
    assert tijd.mooi("2026-11-04T12:00:00+01:00", True) == "4 november 2026, 12:00"


def test_versie_op_over(client, monkeypatch):
    """Besluit 18: Over toont de versie van de app, en in een app ook op welke basis hij gebouwd is."""
    tekst = client.get("/over").get_data(as_text=True)
    assert f"versie {config.VERSIE}" in tekst
    if config.APP_NAAM == "Henk Basis":
        assert "gebouwd op" not in tekst
    monkeypatch.setattr(config, "APP_NAAM", "Proefapp")
    monkeypatch.setattr(config, "VERSIE", "1.2.0")
    tekst = client.get("/over").get_data(as_text=True)
    assert f"versie 1.2.0 · gebouwd op Henk Basis {config.BASIS_VERSIE}" in tekst
    assert client.get("/gezond").get_json()["versie"] == "1.2.0"
