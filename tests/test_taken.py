"""0.17.0: taken (lopen de vaste klussen nog?)."""
from datetime import timedelta

from app import taken, tijd


def test_stand(app):
    nu = tijd.nu()
    taken.registreer(app, "vers", "Vers", 24, lambda: nu - timedelta(hours=2))
    taken.registreer(app, "oud", "Oud", 24, lambda: (nu - timedelta(days=3)).timestamp())
    taken.registreer(app, "nooit", "Nooit", 24, lambda: None)
    taken.registreer(app, "fout", "Fout", 24, lambda: nu.isoformat(), fout=lambda: "Server gaf geen antwoord")
    taken.registreer(app, "kapot", "Kapot", 24, lambda: 1 / 0)
    with app.app_context():
        s = {r["sleutel"]: r for r in taken.stand(vers=True)}
        assert s["vers"]["status"] == "goed" and s["vers"]["tekst"].startswith("Laatst ")
        assert s["oud"]["status"] == "te-laat" and "3 dagen geleden" in s["oud"]["tekst"]
        assert s["nooit"]["status"] == "nooit"
        assert s["fout"]["status"] == "fout" and s["fout"]["tekst"] == "Server gaf geen antwoord"
        assert s["kapot"]["status"] == "fout" and s["kapot"]["tekst"].startswith("Kon niet nagaan")
        assert {r["sleutel"] for r in taken.rood()} - {"dagkopie"} == {"oud", "nooit", "fout", "kapot"}


def test_onthoudt_een_minuut(app):
    teller = []
    taken.registreer(app, "t", "T", 24, lambda: teller.append(1) or tijd.nu())
    with app.app_context():
        taken.stand(); taken.stand()
        assert len(teller) == 1
        taken.stand(vers=True)
        assert len(teller) == 2


def test_geleden():
    nu = tijd.nu()
    assert taken.geleden(nu) == "net"
    assert taken.geleden(nu - timedelta(minutes=12)) == "12 minuten geleden"
    assert taken.geleden(nu - timedelta(days=5)) == "5 dagen geleden"


def test_beheer_en_startpagina(app, client, lid):
    # De dagkopie is er na het eerste verzoek: in Beheer staat hij goed, op de start geen melding.
    h = client.get("/beheer/").get_data(as_text=True)
    assert 'id="taken"' in h and "Dagkopie" in h and "Te laat" not in h
    assert "loopt niet zoals verwacht" not in client.get("/").get_data(as_text=True)
    taken.registreer(app, "nacht", "Nachtjob", 24, lambda: None)
    h = client.get("/").get_data(as_text=True)
    assert "Nachtjob: loopt niet zoals verwacht" in h and 'href="/beheer/#taken"' in h
    assert "loopt niet zoals verwacht" not in lid.get("/").get_data(as_text=True)     # alleen beheerders
    h = client.get("/beheer/").get_data(as_text=True)
    assert "Nog nooit" in h


def test_stijlgids(client):
    h = client.get("/beheer/stijlgids").get_data(as_text=True)
    assert 'id="taken"' in h and "Te laat" in h and "taken.registreer" in h
