"""Inloggen met plaatjes en ouderbevestiging (Henk Basis 0.39.0, in Boomhut standaard aan), met de plaatjes van Boomhut."""
import re

import pytest

from app import config, create_app, gebruikers, plaatjescode as pc, tijd
from app.db import db
from tests.conftest import WACHTWOORD, inloggen

CODE = ["uil", "appel", "sneeuwvlok", "eikel"]


@pytest.fixture()
def app(tmp_path):
    vinkjes = dict(config.VINKJES, plaatjescode=True)
    return create_app({"DATA": str(tmp_path), "TESTING": True, "SESSION_COOKIE_SECURE": False,
                       "WTF_CSRF_ENABLED": False, "VINKJES": vinkjes})


@pytest.fixture()
def ouder(app, maak):
    maak("Henk Haan", "henk", "beheerder")
    c = app.test_client()
    assert inloggen(c, "henk").status_code == 302
    return c


@pytest.fixture()
def kind_id(app, ouder):
    """Gijs: plaatjescode CODE, goedkeuren elke dag, Henk is zijn ouder."""
    with app.test_request_context():
        gid, _ = gebruikers.maak("Gijs Haan", "gijs", "lid")
        henk = gebruikers.op_inlognaam("henk")
        pc.zet_instellingen(gid, "plaatjes", "elke_dag", [henk["id"]])
        pc.zet_code(gid, CODE)
        db().commit()
    return gid


def tik(c, namen, pad="/inloggen/plaatjes"):
    r = None
    for n in namen:
        r = c.post(pad, data={"plaatje": n})
    return r


def naar_plaatjes(c, naam="gijs"):
    r = c.post("/inloggen", data={"inlognaam": naam})
    assert r.status_code == 302 and r.headers["Location"].endswith("/inloggen/plaatjes"), r.get_data(as_text=True)[:400]


def test_zonder_vinkje_alles_zoals_altijd(tmp_path):
    app = create_app({"DATA": str(tmp_path), "TESTING": True, "WTF_CSRF_ENABLED": False,
                      "VINKJES": dict(config.VINKJES, plaatjescode=False)})
    c = app.test_client()
    assert "plaatjes.tik" not in app.view_functions
    assert 'name="wachtwoord"' in c.get("/inloggen").get_data(as_text=True)


def test_stap_een_alleen_naam(app):
    h = app.test_client().get("/inloggen").get_data(as_text=True)
    assert 'name="inlognaam"' in h and 'name="wachtwoord"' not in h and ">Verder<" in h


def test_ouder_logt_in_met_wachtwoord_in_twee_stappen(app, maak):
    maak("Mama Haan", "mama", "beheerder")
    c = app.test_client()
    h = c.post("/inloggen", data={"inlognaam": "mama"}).get_data(as_text=True)
    assert 'name="wachtwoord"' in h and 'value="mama"' in h
    assert inloggen(c, "mama").status_code == 302
    assert c.get("/").status_code == 200


def test_onbekende_naam_krijgt_ook_wachtwoordveld(app):
    h = app.test_client().post("/inloggen", data={"inlognaam": "niemand"}).get_data(as_text=True)
    assert 'name="wachtwoord"' in h                                    # niets verklappen over wie er bestaat


def test_goede_code_vraagt_ouder_en_ouder_keurt_goed(app, ouder, kind_id):
    c = app.test_client()
    naar_plaatjes(c)
    h = c.get("/inloggen/plaatjes").get_data(as_text=True)
    assert "Hoi Gijs!" in h and h.count('class="plaatjes__knop') == 12
    r = tik(c, CODE)
    assert r.headers["Location"].endswith("/inloggen/wacht")
    h = c.get("/inloggen/wacht").get_data(as_text=True)
    assert "Bijna klaar" in h and "<svg" in h and "data-wacht" in h
    assert c.get("/inloggen/wacht/stand").get_json() == {"status": "wacht"}
    assert c.get("/").status_code == 302                                 # nog niet binnen
    # De ouder ziet het verzoek op de startpagina en bij Goedkeuren.
    assert "wacht op jou" in ouder.get("/").get_data(as_text=True)
    lijst = ouder.get("/goedkeuren").get_data(as_text=True)
    vid = re.search(r"/goedkeuren/verzoek/(\d+)", lijst).group(1)
    assert ouder.post(f"/goedkeuren/verzoek/{vid}", data={"besluit": "ja"}).status_code == 302
    assert c.get("/inloggen/wacht/stand").get_json() == {"status": "goed"}
    assert c.get("/inloggen/wacht").status_code == 302
    assert c.get("/").status_code == 200                                 # binnen
    assert "wacht op jou" not in ouder.get("/").get_data(as_text=True)


def test_qr_link_voor_de_ouder(app, ouder, kind_id):
    c = app.test_client()
    naar_plaatjes(c)
    tik(c, CODE)
    with c.session_transaction() as s:
        token = s["plaatjes"]["token"]
    h = ouder.get(f"/goedkeuren/{token}").get_data(as_text=True)
    assert "Gijs wil inloggen" in h and "nieuw apparaat" in h and ">Goedkeuren<" in h
    assert app.test_client().get(f"/goedkeuren/{token}").status_code == 302   # eerst inloggen
    assert ouder.get("/goedkeuren/onzin").status_code == 404


def test_nee_van_ouder(app, ouder, kind_id):
    c = app.test_client()
    naar_plaatjes(c)
    tik(c, CODE)
    vid = re.search(r"/goedkeuren/verzoek/(\d+)", ouder.get("/goedkeuren").get_data(as_text=True)).group(1)
    ouder.post(f"/goedkeuren/verzoek/{vid}", data={"besluit": "nee"})
    assert "zei nee" in c.get("/inloggen/wacht").get_data(as_text=True)
    assert c.get("/").status_code == 302
    assert c.post("/inloggen/wacht").headers["Location"].endswith("/inloggen/wacht")   # opnieuw vragen
    assert "Bijna klaar" in c.get("/inloggen/wacht").get_data(as_text=True)


def _binnen(app, ouder, c):
    naar_plaatjes(c)
    tik(c, CODE)
    vid = re.search(r"/goedkeuren/verzoek/(\d+)", ouder.get("/goedkeuren").get_data(as_text=True)).group(1)
    ouder.post(f"/goedkeuren/verzoek/{vid}", data={"besluit": "ja"})
    c.get("/inloggen/wacht")
    assert c.get("/").status_code == 200


def test_sessie_een_dag_en_apparaat_onthoudt_naam(app, ouder, kind_id, monkeypatch):
    c = app.test_client()
    _binnen(app, ouder, c)
    morgen = tijd.over(dagen=1)[:10]
    monkeypatch.setattr(tijd, "vandaag", lambda: morgen)
    r = c.get("/")
    assert r.status_code == 302                                          # nieuwe dag: opnieuw
    r = c.get("/inloggen")
    assert r.headers["Location"].endswith("/inloggen/plaatjes")         # naam onthouden
    r = tik(c, CODE)
    assert r.headers["Location"].endswith("/inloggen/wacht")            # elke dag: weer een ouder
    # 'Ik ben Gijs niet' vergeet het apparaat.
    h = c.get("/inloggen?ander=1").get_data(as_text=True)
    assert 'name="inlognaam"' in h
    assert c.get("/inloggen").status_code == 200


def test_nieuw_apparaat_stand(app, ouder, kind_id, monkeypatch):
    with app.test_request_context():
        pc.zet_instellingen(kind_id, "plaatjes", "nieuw_apparaat", [])
        db().commit()
    c = app.test_client()
    _binnen(app, ouder, c)
    monkeypatch.setattr(tijd, "vandaag", lambda: "2099-01-01")
    c.get("/")
    r = tik(c, CODE) if c.get("/inloggen").status_code == 302 else None
    assert r is not None and r.headers["Location"].endswith("/")        # bekend apparaat: meteen binnen
    anders = app.test_client()
    naar_plaatjes(anders)
    assert tik(anders, CODE).headers["Location"].endswith("/inloggen/wacht")   # ander apparaat: ouder


def test_goedkeuren_uit(app, kind_id):
    with app.test_request_context():
        pc.zet_instellingen(kind_id, "plaatjes", "uit", [])
        db().commit()
    c = app.test_client()
    naar_plaatjes(c)
    assert tik(c, CODE).headers["Location"].endswith("/")
    assert c.get("/").status_code == 200


def test_fout_en_op_slot(app, ouder, kind_id):
    c = app.test_client()
    naar_plaatjes(c)
    fout = ["appel", "uil", "sneeuwvlok", "eikel"]
    tik(c, fout)
    h = c.get("/inloggen/plaatjes").get_data(as_text=True)
    assert "Oeps!" in h and "nog 4 keer" in h and "plaatjes__vakjes--fout" in h
    for _ in range(4):
        tik(c, fout)
    h = c.get("/inloggen/plaatjes").get_data(as_text=True)
    assert "Op slot" in h and "plaatjes__raster" not in h
    tik(c, CODE)                                                         # ook goed helpt niet meer
    assert "Op slot" in c.get("/inloggen/plaatjes").get_data(as_text=True)
    h = ouder.get(f"/beheer/gebruikers/{kind_id}").get_data(as_text=True)
    assert "op slot" in h and ">Weer openmaken<" in h
    assert "plaatjescode op slot" in ouder.get("/beheer/activiteit").get_data(as_text=True).lower()
    ouder.post(f"/beheer/gebruikers/{kind_id}", data={"actie": "plaatjes_open"})
    assert tik(c, CODE).headers["Location"].endswith("/inloggen/wacht")


def test_opnieuw_knop(app, kind_id):
    c = app.test_client()
    naar_plaatjes(c)
    tik(c, CODE[:2])
    assert 'aria-label="2 van de 4' in c.get("/inloggen/plaatjes").get_data(as_text=True)
    c.post("/inloggen/plaatjes", data={"actie": "opnieuw"})
    assert 'aria-label="0 van de 4' in c.get("/inloggen/plaatjes").get_data(as_text=True)


def test_onzin_plaatje_telt_niet(app, kind_id):
    c = app.test_client()
    naar_plaatjes(c)
    tik(c, ["draak", "<script>"])
    assert 'aria-label="0 van de 4' in c.get("/inloggen/plaatjes").get_data(as_text=True)


def test_wachtwoord_werkt_niet_voor_plaatjeskind(app, kind_id):
    with app.test_request_context():
        from werkzeug.security import generate_password_hash
        db().execute("UPDATE gebruikers SET wachtwoord_hash = ? WHERE id = ?", (generate_password_hash(WACHTWOORD), kind_id))
        db().commit()
    r = inloggen(app.test_client(), "gijs")
    assert r.status_code == 401 and "met je plaatjes" in r.get_data(as_text=True)


def test_welkomstlink_kiest_code(app, ouder):
    r = ouder.post("/beheer/gebruikers/nieuw", data={"naam": "Lotje Haan", "inlognaam": "lotje", "rol": "lid",
                                                     "inlogsoort": "plaatjes"})
    with ouder.session_transaction() as s:
        url = s["nieuwe_link"]["url"]
    pad = url[url.index("/welkom/"):]
    c = app.test_client()
    assert c.get(pad).headers["Location"].endswith("/inloggen/nieuwe-code")
    assert "Welkom, Lotje!" in c.get("/inloggen/nieuwe-code").get_data(as_text=True)
    tik(c, ["blad", "egel", "appel", "vlieger"], "/inloggen/nieuwe-code")
    assert "Nog één keer" in c.get("/inloggen/nieuwe-code").get_data(as_text=True)
    r = tik(c, ["blad", "egel", "appel", "vlieger"], "/inloggen/nieuwe-code")
    assert r.headers["Location"].endswith("/")
    assert c.get("/").status_code == 200                                 # ouder was erbij: meteen binnen
    assert c.get(pad).status_code == 410                                 # link is gebruikt
    with app.test_request_context():
        lotje = gebruikers.op_inlognaam("lotje")
        assert pc.code_klopt(lotje, ["blad", "egel", "appel", "vlieger"])
        henk = gebruikers.op_inlognaam("henk")
        assert pc.ouders_van(lotje["id"]) == [henk["id"]]


def test_twee_keer_anders_kiezen(app, ouder):
    ouder.post("/beheer/gebruikers/nieuw", data={"naam": "Lotje", "inlognaam": "lotje", "inlogsoort": "plaatjes"})
    with ouder.session_transaction() as s:
        url = s["nieuwe_link"]["url"]
    c = app.test_client()
    c.get(url[url.index("/welkom/"):])
    tik(c, ["blad", "egel", "appel", "vlieger"], "/inloggen/nieuwe-code")
    tik(c, ["blad", "egel", "vlieger", "appel"], "/inloggen/nieuwe-code")
    h = c.get("/inloggen/nieuwe-code").get_data(as_text=True)
    assert "niet hetzelfde" in h and 'aria-label="0 van de 4' in h and "Nog één keer" not in h


def test_code_na_half_jaar_vernieuwen(app, ouder, kind_id):
    with app.test_request_context():
        db().execute("UPDATE gebruikers SET plaatjes_sinds = ? WHERE id = ?", (tijd.over(dagen=-200)[:10], kind_id))
        db().commit()
    c = app.test_client()
    naar_plaatjes(c)
    assert tik(c, CODE).headers["Location"].endswith("/inloggen/nieuwe-code")
    assert "tijd voor een nieuwe plaatjescode" in c.get("/inloggen/nieuwe-code").get_data(as_text=True).lower()
    nieuw = ["schommel", "vlieger", "paddenstoel", "blad"]
    tik(c, nieuw, "/inloggen/nieuwe-code")
    assert tik(c, nieuw, "/inloggen/nieuwe-code").headers["Location"].endswith("/inloggen/wacht")
    lijst = ouder.get("/goedkeuren").get_data(as_text=True)
    assert "wil een nieuwe plaatjescode" in lijst and 'aria-label="schommel"' not in lijst  # de ouder ziet de code niet
    vid = re.search(r"/goedkeuren/verzoek/(\d+)", lijst).group(1)
    ouder.post(f"/goedkeuren/verzoek/{vid}", data={"besluit": "ja"})
    c.get("/inloggen/wacht")
    assert c.get("/").status_code == 200
    with app.test_request_context():
        gijs = gebruikers.op_id(kind_id)
        assert pc.code_klopt(gijs, nieuw) and not pc.code_klopt(gijs, CODE) and gijs["plaatjes_sinds"] == tijd.vandaag()


def test_andere_ouder_mag_niet_goedkeuren(app, ouder, kind_id, maak):
    maak("Andere Ouder", "ander", "beheerder")
    maak("Opa", "opa", "lid")
    c = app.test_client()
    naar_plaatjes(c)
    tik(c, CODE)
    ander = app.test_client(); inloggen(ander, "ander")
    assert "Niemand wacht op jou" in ander.get("/goedkeuren").get_data(as_text=True)
    assert ander.post("/goedkeuren/verzoek/1", data={"besluit": "ja"}).status_code == 404
    opa = app.test_client(); inloggen(opa, "opa")
    assert opa.get("/goedkeuren").status_code == 404


def test_beheer_instellingen(ouder, kind_id):
    h = ouder.get(f"/beheer/gebruikers/{kind_id}").get_data(as_text=True)
    assert "Inloggen met" in h and "Ouder keurt goed" in h and "Nieuwe nodig vanaf" in h
    ouder.post(f"/beheer/gebruikers/{kind_id}", data={"actie": "inloggen_opslaan", "inlogsoort": "plaatjes",
                                                      "goedkeuren": "nieuw_apparaat"})
    h = ouder.get(f"/beheer/gebruikers/{kind_id}").get_data(as_text=True)
    assert '<option value="nieuw_apparaat" selected>' in h
    r = ouder.post(f"/beheer/gebruikers/{kind_id}", data={"actie": "inloggen_opslaan", "inlogsoort": "x", "goedkeuren": "uit"})
    assert r.status_code == 302
    assert "Kies hoe deze persoon inlogt" in ouder.get(f"/beheer/gebruikers/{kind_id}").get_data(as_text=True)


def test_beheer_vernieuwen_dwingt_nieuwe_code(app, ouder, kind_id):
    ouder.post(f"/beheer/gebruikers/{kind_id}", data={"actie": "plaatjes_vernieuwen"})
    c = app.test_client()
    naar_plaatjes(c)
    assert tik(c, CODE).headers["Location"].endswith("/inloggen/nieuwe-code")


def test_zonder_code_nog_geen_plaatjes(app, ouder):
    with app.test_request_context():
        gid, _ = gebruikers.maak("Kees", "kees", "lid")
        pc.zet_instellingen(gid, "plaatjes", "elke_dag", [])
        db().commit()
    h = app.test_client().post("/inloggen", data={"inlognaam": "kees"}).get_data(as_text=True)
    assert "nog geen plaatjescode" in h


def test_stappen_niet_overslaan(app, kind_id):
    c = app.test_client()
    assert c.get("/inloggen/plaatjes").status_code == 302
    assert c.get("/inloggen/nieuwe-code").status_code == 302
    assert c.get("/inloggen/wacht").status_code == 302
    naar_plaatjes(c)
    assert c.get("/inloggen/wacht").status_code == 302                   # eerst de code
    assert c.get("/goedkeuren").status_code == 302


def test_apparaatcookie(app, kind_id):
    c = app.test_client()
    naar_plaatjes(c)
    tik(c, CODE)
    assert c.get_cookie(pc.APPARAAT_COOKIE) is not None
    ck = c.get_cookie(pc.APPARAAT_COOKIE)
    assert ck.http_only and len(ck.value) > 20


def test_apparaat_naam():
    assert pc.apparaat_naam("Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0") == "Linux, Firefox"
    assert pc.apparaat_naam("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Safari/604.1") == "iPhone, Safari"
