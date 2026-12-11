from app import config
"""Tests voor deel 3: systeem, backup, manifest en de vinkjes."""
import os

import pytest

from app import create_app, gebruikers
from conftest import WACHTWOORD, inloggen


def _app(tmp_path, **vinkjes):
    return create_app({"DATA": str(tmp_path), "TESTING": True, "SESSION_COOKIE_SECURE": False,
                       "WTF_CSRF_ENABLED": False, "VINKJES": vinkjes})


def test_gezond_zonder_inloggen(anoniem):
    r = anoniem.get("/gezond")
    assert r.status_code == 200 and r.get_json()["status"] == "ok"


def test_manifest_uit_config(anoniem):
    r = anoniem.get("/manifest.webmanifest")
    assert r.mimetype == "application/manifest+json"
    m = r.get_json()
    assert m["name"] == config.APP_NAAM and m["short_name"] == config.KORTE_NAAM
    assert any(i.get("purpose") == "maskable" for i in m["icons"])


def test_iconen_bestaan(app):
    for naam in ("icoon.svg", "favicon-32.png", "apple-touch-icon.png", "icoon-192.png", "icoon-512.png",
                 "icoon-maskable-512.png"):
        assert os.path.exists(os.path.join(app.static_folder, "iconen", naam)), naam


def test_dagkopie(app, client):
    client.get("/")
    kopieen = os.listdir(os.path.join(app.config["DATA"], "backups"))
    assert len(kopieen) == 1 and kopieen[0].startswith(config.TECHNISCHE_NAAM + "-") and kopieen[0].endswith(".db")


def test_oude_kopieen_opgeruimd(app):
    from app import backup
    map_ = os.path.join(app.config["DATA"], "backups")
    os.makedirs(map_, exist_ok=True)
    open(os.path.join(map_, f"{config.TECHNISCHE_NAAM}-2020-01-01.db"), "w").close()
    open(os.path.join(map_, "ander-bestand.db"), "w").close()
    with app.app_context():
        backup.maak(app, forceer=True)
    namen = os.listdir(map_)
    assert f"{config.TECHNISCHE_NAAM}-2020-01-01.db" not in namen and "ander-bestand.db" in namen


def test_sw_alleen_met_vinkje(tmp_path, anoniem):
    assert anoniem.get("/sw.js").status_code == 404
    met = _app(tmp_path / "b", offline=True).test_client()
    r = met.get("/sw.js")
    assert r.status_code == 200 and r.headers["Service-Worker-Allowed"] == "/"


def test_nieuws_stip(app, client, maak):
    assert "kopmenu__stip" not in client.get("/").get_data(as_text=True)
    client.post("/nieuw", data={"titel": "Iets nieuws", "tekst": "uitleg"})
    gid = maak("Laura", "laura")
    laura = app.test_client(); inloggen(laura, "laura")
    assert "kopmenu__stip" not in laura.get("/").get_data(as_text=True)   # nieuw account: oud nieuws telt niet
    client.post("/nieuw", data={"titel": "Nog iets"})
    assert "kopmenu__stip" in laura.get("/").get_data(as_text=True)
    laura.get("/nieuw")
    assert "kopmenu__stip" not in laura.get("/").get_data(as_text=True)


def test_lid_kan_geen_nieuws_schrijven(lid):
    assert lid.post("/nieuw", data={"titel": "x"}).status_code == 404


def test_gedeelde_login(tmp_path):
    app = _app(tmp_path, gedeelde_login=True)
    c = app.test_client()
    tekst = c.get("/inloggen").get_data(as_text=True)
    assert "gedeelde-login" in tekst and 'id="v-inlognaam"' not in tekst
    with app.test_request_context():
        _gid, token = gebruikers.maak("Henk Basis", gebruikers.GEDEELD, "beheerder")
        gebruikers.zet_wachtwoord_via_link(token, WACHTWOORD, WACHTWOORD)
    r = c.post("/inloggen", data={"wachtwoord": WACHTWOORD})
    assert r.status_code == 302
    assert c.get("/beheer/gebruikers").status_code == 404                       # geen accounts te beheren
    assert c.get("/beheer/").status_code == 200
    assert "Gebruikers</a>" not in c.get("/").get_data(as_text=True)


def test_beheerscript_backup_en_gedeeld(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("app.config.DATA", str(tmp_path))
    from app import beheer
    assert beheer.main(["gedeelde-login"]) == 0 and "/welkom/" in capsys.readouterr().out
    assert beheer.main(["backup"]) == 0 and "Kopie gemaakt" in capsys.readouterr().out
