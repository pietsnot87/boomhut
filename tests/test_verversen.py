"""0.30.0: vanzelf verversen. Fragment-route (no-store, ?na=), voorbeeld in de stijlgids, script, css en sw.js."""
import re


def _ts(html):
    return [int(x) for x in re.findall(r'data-ts="(\d+)"', html)]


def test_stijlgids_heeft_voorbeeld(client):
    h = client.get("/beheer/stijlgids").get_data(as_text=True)
    assert 'id="verversen"' in h and 'data-vers="/beheer/stijlgids/vers"' in h and 'data-vers-modus="aanvul"' in h
    assert len(_ts(h)) == 3 and 'href="#verversen"' in h


def test_fragment(client):
    r = client.get("/beheer/stijlgids/vers")
    h = r.get_data(as_text=True)
    assert r.headers["Cache-Control"] == "no-store" and h.lstrip().startswith(("{#", "<ul")) and "<html" not in h
    ts = _ts(h)
    assert ts == sorted(ts, reverse=True) and len(set(re.findall(r'data-sleutel="([^"]+)"', h))) == len(ts)
    assert _ts(client.get(f"/beheer/stijlgids/vers?na={ts[0]}").get_data(as_text=True)) == []
    assert _ts(client.get(f"/beheer/stijlgids/vers?na={ts[1]}").get_data(as_text=True)) == [ts[0]]
    assert len(_ts(client.get("/beheer/stijlgids/vers?na=0").get_data(as_text=True))) <= 11   # nooit eindeloos


def test_alleen_beheer(app, maak):
    from conftest import inloggen
    maak("Lid", "lid", "lid")
    c = app.test_client()
    inloggen(c, "lid")
    assert c.get("/beheer/stijlgids/vers").status_code == 404
    assert app.test_client().get("/beheer/stijlgids/vers").status_code in (302, 404)


def test_script_css_sw():
    js = open("app/static/app.js", encoding="utf-8").read()
    blok = js[js.index("/* Verversen (0.30.0"):]
    blok = blok[:blok.find("\n/* ", 10)] if "\n/* " in blok[10:] else blok     # alleen dit blok (0.34.0: er volgt meer)
    for stuk in ("data-vers", "visibilitychange", "document.hidden", "HenkVers", "data-vers-tijdelijk", "prefers-reduced-motion",
                 "scrollBy", 'cache: "no-store"'):
        assert stuk in blok, stuk
    assert "setAttribute(\"aria-live" not in blok
    assert ".vers--nieuw { animation" in open("app/static/stijl.css", encoding="utf-8").read()
    assert 'url.pathname.endsWith("/vers")' in open("app/static/sw.js", encoding="utf-8").read()
