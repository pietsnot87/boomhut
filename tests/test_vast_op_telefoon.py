"""Besluit 25 (0.29.0): niet zoomen en niet zijwaarts schuiven op de telefoon."""
import re


def _css():
    return open("app/static/stijl.css", encoding="utf-8").read()


def test_viewport_zonder_zoomen(client):
    html = client.get("/").get_data(as_text=True)
    meta = re.search(r'<meta name="viewport" content="([^"]+)"', html).group(1)
    assert "maximum-scale=1" in meta and "user-scalable=no" in meta and "width=device-width" in meta


def test_vangnet_en_dubbeltik():
    css = _css()
    assert "html, body { overflow-x: clip; }" in css and "overflow-x: hidden" not in css.split("/* 3. Basis")[1][:2000]
    assert "touch-action: manipulation" in css


def test_velden_minstens_16_px():
    css = _css()
    assert "input, select, textarea { font-size: max(1rem, 16px); }" in css
    # geen veld dat daarna weer kleiner wordt gemaakt
    for regel in re.findall(r"([^{}]*(?:invoer|input|select|textarea)[^{}]*)\{([^}]*)\}", css):
        m = re.search(r"font-size:\s*([0-9.]+)px", regel[1])
        assert not m or float(m.group(1)) >= 16, regel


def test_wierij_houdt_verborgen_namen_binnen():
    regel = _css().split(".wierij {")[1].split("}")[0]
    assert "position: relative" in regel and "overflow-x: auto" in regel


def test_uitstekers_bij_de_bron():
    """0.29.1: brede tabellen, het dichte periodepaneel en lange woorden maken de pagina niet breder."""
    css = _css()
    assert ".stapel > * { margin: 0; min-width: 0; }" in css and ".grafiek > * { min-width: 0; }" in css
    assert ".periodekeuze__anders:not([open]) > .periodekeuze__paneel { display: none; }" in css
    assert "overflow-wrap: break-word" in css.split("\nbody {")[1].split("}")[0]


def test_no_store_blijft(app, maak):
    """0.29.2: een route die zelf no-store zet, wordt niet overschreven met private, no-cache."""
    from flask import make_response
    from conftest import inloggen

    @app.get("/_proef_no_store")
    def _proef():
        r = make_response("<p>x</p>")
        r.headers["Cache-Control"] = "no-store"
        return r
    maak("Proef", "proef", "lid")
    c = app.test_client()
    inloggen(c, "proef")
    assert c.get("/_proef_no_store").headers["Cache-Control"] == "no-store"
    assert c.get("/").headers["Cache-Control"] == "private, no-cache"
