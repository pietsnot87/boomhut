"""Wat is er nieuw vanzelf uit app/nieuws.md (0.35.0)."""
import sqlite3
import threading

import pytest

from app import create_app, nieuws
from conftest import inloggen

TWEE = """# Wat is er nieuw
<!-- ## 2099-01-01 · Dit is een opmerking en telt niet -->

## 2026-11-24 · Tweede bericht
Eerste regel
loopt door.

Nieuwe alinea.

## 2026-11-20 · Eerste bericht
Oudere tekst.
"""


def _app(tmp_path, inhoud):
    bestand = tmp_path / "nieuws.md"
    bestand.write_text(inhoud, encoding="utf-8")
    app = create_app({"DATA": str(tmp_path / "data"), "TESTING": True, "SESSION_COOKIE_SECURE": False,
                      "WTF_CSRF_ENABLED": False, "NIEUWS_BESTAND": str(bestand)})
    return app, bestand


def _rijen(app):
    con = sqlite3.connect(app.config["DATABASE"])
    con.row_factory = sqlite3.Row
    try:
        return con.execute("SELECT * FROM nieuws WHERE sleutel IS NOT NULL ORDER BY id").fetchall()
    finally:
        con.close()


def test_lezen_alineas_en_opmerkingen(tmp_path):
    p = tmp_path / "n.md"
    p.write_text(TWEE, encoding="utf-8")
    b = nieuws.lees(str(p))
    assert [x["titel"] for x in b] == ["Tweede bericht", "Eerste bericht"]
    assert b[0]["tekst"] == "Eerste regel loopt door.\n\nNieuwe alinea."
    assert b[0]["sleutel"] == "2026-11-24 Tweede bericht"


def test_bij_opstarten_en_nooit_dubbel(tmp_path):
    app, bestand = _app(tmp_path, TWEE)
    rijen = _rijen(app)
    assert [r["titel"] for r in rijen] == ["Eerste bericht", "Tweede bericht"]   # nieuwste krijgt hoogste id
    # Opnieuw opstarten (herstart, tweede worker): niets erbij.
    assert nieuws.bij_opstarten(app.config["DATABASE"], str(bestand)) == 0
    create_app({"DATA": app.config["DATA"], "TESTING": True, "NIEUWS_BESTAND": str(bestand)})
    assert len(_rijen(app)) == 2


def test_volgorde_binnen_een_dag(tmp_path):
    """Bovenaan in het bestand = nieuwste = hoogste id, ook bij berichten op dezelfde dag."""
    app, _ = _app(tmp_path, "## 2026-11-24 · Derde\nC\n\n## 2026-11-24 · Tweede\nB\n\n## 2026-11-23 · Eerste\nA\n")
    assert [r["titel"] for r in _rijen(app)] == ["Eerste", "Tweede", "Derde"]


def test_twee_workers_tegelijk(tmp_path):
    app, bestand = _app(tmp_path, "")          # database bestaat, nog geen berichten
    bestand.write_text(TWEE, encoding="utf-8")
    uitkomst = []
    draden = [threading.Thread(target=lambda: uitkomst.append(
        nieuws.bij_opstarten(app.config["DATABASE"], str(bestand)))) for _ in range(4)]
    for d in draden:
        d.start()
    for d in draden:
        d.join()
    assert sum(uitkomst) == 2 and len(_rijen(app)) == 2


def test_tekst_bijwerken_en_weghalen(tmp_path):
    app, bestand = _app(tmp_path, TWEE)
    ids = {r["titel"]: r["id"] for r in _rijen(app)}
    bestand.write_text("## 2026-11-24 · Tweede bericht\nVerbeterde tekst.\n", encoding="utf-8")
    assert nieuws.bij_opstarten(app.config["DATABASE"], str(bestand)) == 0
    rijen = _rijen(app)
    assert [(r["id"], r["tekst"]) for r in rijen] == [(ids["Tweede bericht"], "Verbeterde tekst.")]


def test_fouten_houden_de_app_niet_tegen(tmp_path, caplog):
    kapot = "## gisteren · Geen datum\nTekst\n## 2026-13-45 · Rare datum\n## 2026-11-24 · Goed\nWel.\n"
    app, bestand = _app(tmp_path, kapot)
    assert [r["titel"] for r in _rijen(app)] == ["Goed"]
    assert "overgeslagen" in caplog.text
    # Leeg of weg: er verandert niets (nooit per ongeluk alles van de pagina).
    bestand.write_text("# Wat is er nieuw\n", encoding="utf-8")
    nieuws.bij_opstarten(app.config["DATABASE"], str(bestand))
    bestand.unlink()
    nieuws.bij_opstarten(app.config["DATABASE"], str(bestand))
    assert len(_rijen(app)) == 1
    # Kapotte database-pad: geen fout naar boven.
    assert nieuws.bij_opstarten(str(tmp_path / "bestaat" / "niet" / "x.db"), str(tmp_path / "x")) == 0


def _laura(app):
    from app import gebruikers
    from app.db import db
    return gebruikers.op_id(db().execute("SELECT id FROM gebruikers WHERE inlognaam = 'laura'").fetchone()[0])


@pytest.fixture()
def opgezet(tmp_path):
    app, bestand = _app(tmp_path, "## 2026-11-20 · Eerste bericht\nTekst.\n")
    from app import gebruikers
    with app.test_request_context():
        for naam, inlog, rol in (("Henk Haan", "henk.haan", "beheerder"), ("Laura Lid", "laura", "lid")):
            _gid, token = gebruikers.maak(naam, inlog, rol)
            gebruikers.zet_wachtwoord_via_link(token, "geheim-genoeg", "geheim-genoeg")
    return app, bestand


def test_stip_na_nieuw_bericht_en_handgeschreven_blijft(opgezet):
    app, bestand = opgezet
    henk, laura = app.test_client(), app.test_client()
    inloggen(henk, "henk.haan")
    inloggen(laura, "laura")
    laura.get("/nieuw")                                    # alles gezien
    henk.post("/nieuw", data={"titel": "Zelf geschreven", "tekst": "Van Henk."})
    # Nieuwe versie met een nieuw bericht in het bestand.
    bestand.write_text("## 2026-11-24 · Nieuwer bericht\nNieuw.\n\n## 2026-11-20 · Eerste bericht\nTekst.\n",
                       encoding="utf-8")
    assert nieuws.bij_opstarten(app.config["DATABASE"], str(bestand)) == 1
    with app.test_request_context():
        from flask import g
        from app import gebruikers, routes_main
        g.ik = _laura(app)
        assert routes_main.ongelezen() == 2               # het zelfgeschreven bericht en het nieuwe uit het bestand
    pagina = laura.get("/nieuw").get_data(as_text=True)
    assert "Nieuwer bericht" in pagina and "Zelf geschreven" in pagina and "Eerste bericht" in pagina
    with app.test_request_context():
        from flask import g
        from app import gebruikers, routes_main
        g.ik = _laura(app)
        assert routes_main.ongelezen() == 0


def test_echte_nieuws_md_is_geldig():
    """Het bestand in de repo moet minstens één geldig bericht hebben, en geen kop die wordt overgeslagen."""
    import os
    pad = nieuws.standaard_pad(os.path.join(os.path.dirname(__file__), "..", "app"))
    tekst = open(pad, encoding="utf-8").read()
    berichten = nieuws.lees(pad)
    assert berichten
    import re
    koppen = [r for r in re.sub(r"<!--.*?-->", "", tekst, flags=re.S).splitlines() if r.startswith("## ")]
    assert len(koppen) == len(berichten), "een kop in app/nieuws.md wordt overgeslagen of staat er dubbel in"
