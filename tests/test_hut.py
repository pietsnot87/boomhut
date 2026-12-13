"""Boomhut stap 1: de boom, Wie woont er?, Mijn blaadje, rollen en de plekken die nog komen."""
import re

import pytest

from app import boom, config
from tests.conftest import inloggen


@pytest.fixture()
def kind(app, maak):
    maak("Gijs Haan", "gijs", "kind")
    c = app.test_client()
    assert inloggen(c, "gijs").status_code == 302
    return c


@pytest.mark.parametrize("datum,verwacht", [("2026-12-11", "winter"), ("2027-02-28", "winter"), ("2027-03-01", "lente"),
                                            ("2027-06-15", "zomer"), ("2027-09-01", "herfst"), ("2027-11-30", "herfst")])
def test_seizoen_volgt_kalender(monkeypatch, datum, verwacht):
    monkeypatch.setattr(boom.tijd, "vandaag", lambda: datum)
    assert boom.seizoen() == verwacht
    assert boom.seizoen("zomer") == "zomer" and boom.seizoen("onzin") == verwacht


@pytest.mark.parametrize("seizoen", boom.SEIZOENEN)
def test_boom_per_seizoen(client, seizoen):
    h = client.get(f"/?seizoen={seizoen}").get_data(as_text=True)
    assert f"boom--{seizoen}" in h and "boom--smal" in h and "boom--breed" in h
    for plek in ("prikbord", "gesprekjes", "spelen", "opdracht"):
        assert h.count(f'href="/plek/{plek}"') == 2, plek                  # in de smalle én de brede boom
    assert h.count('href="/bewoners" data-bewoners-open') == 2             # de uil
    assert f"<h1" in h and config.APP_NAAM in h
    assert "style=" not in h and "{{" not in h and "sc-if" not in h
    ids = re.findall(r'\bid="([^"]+)"', h)
    assert len(ids) == len(set(ids)), "id's dubbel op de pagina"


def test_seizoensdingen(client):
    winter = client.get("/?seizoen=winter").get_data(as_text=True)
    zomer = client.get("/?seizoen=zomer").get_data(as_text=True)
    assert "vlok" in winter and "vlok" not in zomer                          # sneeuw alleen in de winter
    assert "schommel-stil" in winter and "schommel-stil" not in zomer        # schommel beweegt alleen lente/zomer


def test_wie_woont_er(client, maak):
    maak("Gijs Haan", "gijs", "kind")
    h = client.get("/").get_data(as_text=True)
    assert 'data-bewoners' in h and "Wie woont er in de boomhut?" in h
    assert ">Henk<" in h and ">Gijs<" in h                                   # voornaam zolang er geen gebruikersnaam is
    h = client.get("/bewoners").get_data(as_text=True)
    assert "2 bewoners" in h and h.count('class="bewoner ') == 2


def test_geblokkeerd_woont_er_niet(app, client, maak):
    from app import gebruikers
    gid = maak("Oud Lid", "oud")
    with app.test_request_context():
        gebruikers.zet_actief(gid, False)
    assert ">Oud<" not in client.get("/bewoners").get_data(as_text=True)


def test_blaadje_bewaren_en_tonen(client):
    r = client.post("/blaadje", data={"gebruikersnaam": "Papa_Zaagt", "blaadje": "olijf"})
    assert r.status_code == 302
    h = client.get("/bewoners").get_data(as_text=True)
    assert ">papa_zaagt<" in h and "blaadje--olijf" in h and ">P<" in h


@pytest.mark.parametrize("naam", ["ab", "met spatie", "héél", "a" * 21])
def test_gebruikersnaam_regels(client, naam):
    client.post("/blaadje", data={"gebruikersnaam": naam, "blaadje": "mos"})
    assert "3 tot 20 tekens" in client.get("/blaadje").get_data(as_text=True)


def test_gebruikersnaam_uniek(client, kind):
    kind.post("/blaadje", data={"gebruikersnaam": "klimaap", "blaadje": "mos"})
    client.post("/blaadje", data={"gebruikersnaam": "KlimAap", "blaadje": "goud"})
    assert "heeft iemand anders al" in client.get("/blaadje").get_data(as_text=True)


def test_onbekend_blaadje(client):
    client.post("/blaadje", data={"gebruikersnaam": "henk", "blaadje": "paars"})
    assert "Kies een blaadje" in client.get("/blaadje").get_data(as_text=True)


def test_kind_mag_niet_in_beheer(kind):
    assert kind.get("/").status_code == 200 and kind.get("/bewoners").status_code == 200
    assert kind.get("/blaadje").status_code == 200
    for url in ("/beheer/", "/beheer/gebruikers", "/beheer/stijlgids"):
        assert kind.get(url).status_code == 404, url


def test_rollen_heten_zoals_mensen_ze_kennen(client):
    h = client.get("/beheer/gebruikers/nieuw").get_data(as_text=True)
    assert ">Kind<" in h and ">Volwassene<" in h and ">Ouder<" in h


def test_plek_in_aanbouw(client):
    h = client.get("/plek/gesprekjes").get_data(as_text=True)
    assert "Hier wordt nog aan gebouwd" in h and "Ouders lezen mee" in h


def test_zonder_inloggen_geen_boom(anoniem):
    for url in ("/", "/bewoners", "/blaadje", "/plek/prikbord"):
        assert anoniem.get(url).status_code == 302, url


def test_beheerscript_account_maken(tmp_path, monkeypatch, capsys):
    from app import beheer, config as cfg
    monkeypatch.setattr(cfg, "DATA", str(tmp_path))
    assert beheer.main(["account-maken", "Gijs Haan", "gijs", "kind"]) == 0
    uit = capsys.readouterr().out
    assert "Kind gijs gemaakt" in uit and "/welkom/" in uit
    assert beheer.main(["account-maken", "Iemand", "iemand", "koning"]) == 1


def test_geen_menu_in_de_boom(kind, client):
    """Boomhut: geen kop en geen onderbalk voor bewoners; alles zit in de tekening (besloten 2026-12-11)."""
    h = kind.get("/").get_data(as_text=True)
    assert 'class="kop"' not in h and 'class="onderbalk"' not in h and 'class="hutkop"' not in h
    assert h.count('class="boom__ik"') == 2 and 'href="/meer"' in h                     # je eigen blaadje
    assert "Hoe werkt dit?" not in h
    for url in ("/bewoners", "/blaadje", "/plek/spelen", "/meer", "/nieuw", "/account"):
        h = kind.get(url).get_data(as_text=True)
        assert 'class="hutkop"' in h and "Naar de boom" in h, url
        assert 'class="kop"' not in h and 'class="onderbalk"' not in h, url
    h = client.get("/beheer/").get_data(as_text=True)                                    # ouders: beheer zoals altijd
    assert 'class="kop"' in h and 'class="onderbalk"' in h and 'class="hutkop"' not in h
    assert ">Activiteitenlog<" in client.get("/meer").get_data(as_text=True)


def test_inloggen_in_boomstijl(anoniem):
    """Boomhut 0.2.0: inloggen met plaatjes staat aan; vóór het inloggen een plankje met alleen de naam."""
    h = anoniem.get("/inloggen").get_data(as_text=True)
    assert 'class="hutkop"' in h and 'class="hutkop__naam"' in h and "Naar de boom" not in h
    assert 'name="wachtwoord"' not in h                                   # eerst alleen je naam
    from app.routes_plaatjes import set_namen
    with anoniem.application.test_request_context():
        assert sorted(set_namen()) == sorted(["uil", "eikel", "brievenbus", "blad", "appel", "paddenstoel", "egel",
                                              "vogelhuisje", "zon", "sneeuwvlok", "schommel", "vlieger"])


def test_stip_op_blaadje_als_kind_wacht(app, client):
    from app import plaatjescode as pc
    from app.db import db
    from app import gebruikers
    with app.test_request_context():
        gid, _ = gebruikers.maak("Gijs Haan", "gijs", "kind")
        pc.zet_instellingen(gid, "plaatjes", "elke_dag", [])
        pc.zet_code(gid, ["uil", "appel", "zon", "eikel"])
        db().commit()
    assert "hut__stip" not in client.get("/").get_data(as_text=True)
    kind = app.test_client()
    kind.post("/inloggen", data={"inlognaam": "gijs"})
    for n in ["uil", "appel", "zon", "eikel"]:
        kind.post("/inloggen/plaatjes", data={"plaatje": n})
    h = client.get("/").get_data(as_text=True)
    assert "hut__stip" in h and "er wacht een kind op jou" in h and "wacht op jou om in te loggen" in h
    assert ">Goedkeuren<" in client.get("/meer").get_data(as_text=True)
