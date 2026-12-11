"""Tests voor gebruikers, rechten en beveiliging (deel 2, besluiten G1–G8, V1, D2)."""
import hashlib
import re

from app import create_app, gebruikers
from app.db import verbind
from conftest import WACHTWOORD, inloggen


def _db(app):
    return verbind(app.config["DATABASE"])


def test_zonder_inloggen_naar_inlogpagina(anoniem):
    r = anoniem.get("/bewoners")
    assert r.status_code == 302 and r.headers["Location"].startswith("/inloggen?volgende=/bewoners")
    assert anoniem.get("/inloggen").status_code == 200


def test_lege_app_zegt_hoe_je_begint(anoniem):
    assert "beheerder-maken" in anoniem.get("/inloggen").get_data(as_text=True)


def test_inloggen_en_volgende_is_veilig(app, maak, anoniem):
    maak("Henk", "henk")
    r = anoniem.post("/inloggen?volgende=//kwaad.nl", data={"inlognaam": "HENK", "wachtwoord": WACHTWOORD})
    assert r.status_code == 302 and r.headers["Location"] == "/"     # hoofdletters maken niet uit, geen open redirect


def test_fout_wachtwoord(app, maak, anoniem):
    maak("Henk", "henk")
    r = inloggen(anoniem, "henk", "fout")
    assert r.status_code == 401 and "Inlognaam of wachtwoord klopt niet." in r.get_data(as_text=True)


def test_rem_na_tien_pogingen(app, maak, anoniem):
    maak("Henk", "henk")
    for _ in range(gebruikers.POGING_MAX_NAAM):
        inloggen(anoniem, "henk", "fout")
    r = inloggen(anoniem, "henk")                              # nu zelfs met het goede wachtwoord niet
    assert "Te veel mislukte pogingen" in r.get_data(as_text=True)
    assert _db(app).execute("SELECT COUNT(*) FROM activiteit WHERE actie = 'inloggen even geblokkeerd'").fetchone()[0]


def test_link_staat_alleen_als_hash_in_de_database(app):
    with app.test_request_context():
        gid, token = gebruikers.maak("Nieuw", "nieuw")
    rij = _db(app).execute("SELECT token_hash FROM links WHERE gebruiker_id = ?", (gid,)).fetchone()
    assert rij["token_hash"] == hashlib.sha256(token.encode()).hexdigest() and token not in rij["token_hash"]


def test_welkom_via_link_eenmalig(app, anoniem):
    with app.test_request_context():
        _gid, token = gebruikers.maak("Nieuw Lid", "nieuw")
    assert anoniem.get(f"/welkom/{token}").status_code == 200
    r = anoniem.post(f"/welkom/{token}", data={"w1": "lang genoeg", "w2": "lang genoeg"})
    assert r.status_code == 302 and r.headers["Location"] == "/"
    assert anoniem.get("/bewoners").status_code == 200                   # meteen ingelogd
    assert anoniem.get(f"/welkom/{token}").status_code == 410                 # tweede keer: werkt niet meer


def test_nieuwe_link_maakt_oude_ongeldig(app):
    with app.test_request_context():
        gid, oud = gebruikers.maak("Nieuw", "nieuw")
        nieuw = gebruikers.nieuwe_link(gid)
        assert gebruikers.bij_link(oud) is None and gebruikers.bij_link(nieuw)["id"] == gid


def test_kort_wachtwoord_geweigerd(app, anoniem):
    with app.test_request_context():
        _gid, token = gebruikers.maak("Nieuw", "nieuw")
    r = anoniem.post(f"/welkom/{token}", data={"w1": "kort", "w2": "kort"})
    assert "minstens 8 tekens" in r.get_data(as_text=True)


def test_nieuw_wachtwoord_logt_andere_apparaten_uit(app, maak):
    maak("Henk", "henk", "beheerder")
    telefoon, laptop = app.test_client(), app.test_client()
    inloggen(telefoon, "henk"); inloggen(laptop, "henk")
    laptop.post("/account", data={"huidig": WACHTWOORD, "w1": "iets nieuws!", "w2": "iets nieuws!"})
    assert laptop.get("/bewoners").status_code == 200                     # hier blijf je ingelogd
    assert telefoon.get("/bewoners").status_code == 302                   # daar niet meer


def test_geen_hash_in_de_cookie(app, maak):
    maak("Henk", "henk")
    c = app.test_client()
    inloggen(c, "henk")
    from flask.sessions import SecureCookieSessionInterface
    with app.test_request_context():
        s = SecureCookieSessionInterface().get_signing_serializer(app)
        inhoud = s.loads(c.get_cookie(app.config["SESSION_COOKIE_NAME"]).value)
    assert set(inhoud) <= {"gid", "versie", "_permanent", "csrf_token", "_fresh"}


def test_blokkeren_logt_meteen_uit(app, maak, client):
    gid = maak("Laura", "laura")
    laura = app.test_client(); inloggen(laura, "laura")
    client.post(f"/beheer/gebruikers/{gid}", data={"actie": "blokkeer"})
    assert laura.get("/bewoners").status_code == 302
    assert "geblokkeerd" in inloggen(laura, "laura").get_data(as_text=True)


def test_laatste_beheerder_kan_niet_weg(app, client):
    with app.test_request_context():
        gid = gebruikers.op_inlognaam("henk.haan")["id"]
    client.post(f"/beheer/gebruikers/{gid}", data={"actie": "opslaan", "naam": "Henk Haan", "rol": "lid"},
                headers={"Referer": f"http://localhost/beheer/gebruikers/{gid}"})
    assert gebruikers.heeft_rol(_db(app).execute("SELECT rol FROM gebruikers WHERE id = ?", (gid,)).fetchone(), "beheerder")


def test_lid_ziet_geen_beheer(lid):
    assert lid.get("/beheer/").status_code == 404
    assert lid.get("/beheer/gebruikers").status_code == 404
    tekst = lid.get("/").get_data(as_text=True)
    assert "menu-beheer" not in tekst and 'href="/meer"' in tekst          # Boomhut: je eigen blaadje
    assert ">Gebruikers<" not in lid.get("/meer").get_data(as_text=True)


def test_beheerder_maakt_account_en_ziet_link_een_keer(client):
    r = client.post("/beheer/gebruikers/nieuw", data={"naam": "Piet Jansen", "inlognaam": "piet.jansen", "rol": "lid"})
    assert r.status_code == 302
    tekst = client.get("/beheer/gebruikers").get_data(as_text=True)
    assert re.search(r"/welkom/[\w-]{20,}", tekst)
    assert not re.search(r"/welkom/[\w-]{20,}", client.get("/beheer/gebruikers").get_data(as_text=True))


def test_dubbele_inlognaam(client):
    client.post("/beheer/gebruikers/nieuw", data={"naam": "A", "inlognaam": "zelfde"})
    client.post("/beheer/gebruikers/nieuw", data={"naam": "B", "inlognaam": "Zelfde"},
                headers={"Referer": "http://localhost/beheer/gebruikers/nieuw"})
    assert "al in gebruik" in client.get("/beheer/gebruikers/nieuw").get_data(as_text=True)


def test_inlognaam_voorstel(client):
    assert client.get("/beheer/gebruikers/voorstel?naam=Henk de Haan").get_json() == {"inlognaam": "henk.dehaan"}


def test_activiteitenlog(client):
    client.post("/blaadje", data={"gebruikersnaam": "henk_zaagt", "blaadje": "mos"})
    tekst = client.get("/beheer/activiteit").get_data(as_text=True)
    assert "blaadje aangepast" in tekst.lower() and "Henk Haan" in tekst


def test_loggen_breekt_nooit_iets(app, client, monkeypatch):
    import app.activiteit as act
    monkeypatch.setattr(act, "db", lambda: (_ for _ in ()).throw(RuntimeError("stuk")))
    assert client.post("/blaadje", data={"gebruikersnaam": "toch_wel", "blaadje": "mos"}).status_code == 302


def test_weergave_per_gebruiker(app, maak):
    maak("Henk", "henk")
    a, b = app.test_client(), app.test_client()
    inloggen(a, "henk"); inloggen(b, "henk")
    a.post("/weergave", data={"thema": "donker", "tekstgrootte": "extra"}, headers={"X-Snel": "1"})
    assert 'data-thema="donker"' in b.get("/").get_data(as_text=True)          # ook op je andere apparaat


def test_csrf_verplicht(tmp_path):
    app = create_app({"DATA": str(tmp_path), "TESTING": True, "SESSION_COOKIE_SECURE": False})
    c = app.test_client()
    r = c.post("/inloggen", data={"inlognaam": "x", "wachtwoord": "y"})
    assert r.status_code == 302                                                 # geweigerd, terug met melding
    assert "verlopen" in c.get("/inloggen").get_data(as_text=True)


def test_beheerscript(app, capsys, monkeypatch, tmp_path):
    monkeypatch.setattr("app.config.DATA", str(tmp_path))
    from app import beheer
    assert beheer.main(["beheerder-maken", "Henk Haan", "henk"]) == 0
    assert "/welkom/" in capsys.readouterr().out
    assert beheer.main(["accounts"]) == 0
    assert "nog geen wachtwoord" in capsys.readouterr().out
    assert beheer.main(["link", "bestaatniet"]) == 1
