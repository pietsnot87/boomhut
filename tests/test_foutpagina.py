"""0.32.0: foutpagina's in de stijl van de app, in gewone taal."""


def test_404_ingelogd_en_anoniem(client, anoniem):
    for c in (client, anoniem):
        r = c.get("/bestaat-echt-niet")
        h = r.get_data(as_text=True)
        assert r.status_code == 404
        assert "Deze pagina bestaat niet" in h and "Not Found" not in h
        assert 'name="viewport"' in h and "stijl.css" in h


def test_geen_rechten_ziet_er_hetzelfde_uit(lid):
    r = lid.get("/beheer/gebruikers")
    assert r.status_code == 404 and "Deze pagina bestaat niet" in r.get_data(as_text=True)


def test_500(app, anoniem, monkeypatch):
    """Een fout in een pagina: de foutpagina met 500, zonder de foutmelding zelf te tonen."""
    app.config["PROPAGATE_EXCEPTIONS"] = False

    def _kapot(*a, **k):
        raise RuntimeError("expres")

    monkeypatch.setitem(app.view_functions, "auth.inloggen", _kapot)
    r = anoniem.get("/inloggen")
    h = r.get_data(as_text=True)
    assert r.status_code == 500 and "Er ging iets mis" in h and "expres" not in h
