"""Meerkeuze, bewerkveld en tabblokken (0.34.0): macro's, het JSON-antwoord van app/bewerken.py en de stijlgids."""
from flask import render_template_string

from app.bewerken import bewerk_url, macro_html, terug_naar

M = '{% from "_onderdelen.html" import meerkeuze, bewerkveld, tabblokken with context %}'


def _html(app, tekst, url="/", **ctx):
    with app.test_request_context(url):
        return render_template_string(M + tekst, **ctx)


def test_meerkeuze_zonder_script_vinkjes_groepen_en_markering(app):
    h = _html(app, "{{ meerkeuze('g', 'Genres', [('a', 'Alfa', '', 'TMDb', 'Genre'), ('b', 'Beta', 'markering', 'uitgevinkt', 'Thema')], ['a', 'z'], vrij=True) }}")
    assert '<fieldset class="meerkeuze" id="m-g" data-meerkeuze' in h and "data-vrij" in h
    assert '<legend class="veld__label" id="m-g-label">Genres</legend>' in h
    assert '<p class="meerkeuze__groep">Genre</p>' in h and '<p class="meerkeuze__groep">Thema</p>' in h
    assert 'value="a" checked' in h and 'value="b">' in h and 'value="z" checked' in h       # onbekende keuze blijft
    assert 'class="meerkeuze__vinkje markering" data-groep="Thema"' in h and '<span class="meerkeuze__meta">uitgevinkt</span>' in h
    assert 'class="invoer meerkeuze__nieuw" name="g"' in h                                     # vrij zonder script


def test_bewerkveld_standen(app):
    t = "{{ bewerkveld('f-titel', 'Titel', waarde, '/opslaan', herkomst='TMDb', aangepast=aangepast, voorstel='Hamnet', terug_actie='/terug') }}"
    h = _html(app, t, "/film?x=1", waarde="Hamnet", aangepast=False)
    assert '<div class="bewerkveld" id="f-titel" data-bewerkveld>' in h
    assert '<span class="bewerkveld__label" id="f-titel-label">Titel</span>' in h and "bewerkveld__herkomst" in h
    assert 'href="/film?x=1&amp;bewerk=f-titel#f-titel"' in h and "Titel bewerken" in h       # potlood zonder script
    assert '<form class="bewerkveld__vorm" method="post" action="/opslaan" hidden>' in h
    assert 'name="terug" value="/film?x=1"' in h and "Terug naar voorstel" not in h
    h = _html(app, t, "/film?bewerk=f-titel", waarde="Ander", aangepast=True)
    assert "bewerkveld--aangepast" in h and "bewerkveld__stip" in h and "(aangepast)" in h
    assert '<div class="bewerkveld__rust" hidden>' in h and '<form class="bewerkveld__vorm" method="post" action="/opslaan">' in h
    assert "Terug naar voorstel (Hamnet)" in h and 'action="/terug" hidden' in h
    assert 'value="Ander"' in h and 'href="/film#f-titel" data-annuleer' in h


def test_bewerkveld_soorten(app):
    h = _html(app, "{{ bewerkveld('d', 'Première', '', '/x', soort='datum') }}")
    assert 'pattern="[0-9]{4}-[0-9]{2}-[0-9]{2}" placeholder="JJJJ-MM-DD"' in h and 'bewerkveld__leeg">—<' in h
    h = _html(app, "{{ bewerkveld('k', 'Soort', 'docu', '/x', soort='keuze', opties=[('film', 'Film'), ('docu', 'Documentaire')]) }}")
    assert 'bewerkveld__waarde">Documentaire<' in h and '<option value="docu" selected>' in h
    h = _html(app, "{{ bewerkveld('p', 'Plot', 'a\nb', '/x', soort='tekstvak') }}")
    assert "<textarea" in h and "bewerkveld__waarde--lang" in h and "Ctrl+Enter = opslaan" in h
    h = _html(app, "{% call bewerkveld('g', 'Genres', ['a'], '/x', tonen='Alfa') %}{{ meerkeuze('waarde', 'Genres', [('a', 'Alfa')], ['a']) }}{% endcall %}")
    assert 'bewerkveld__waarde">Alfa<' in h and "data-meerkeuze" in h


def test_tabblokken(app):
    t = "{% call(b) tabblokken('Delen', [('a', 'Alfa', 3, 'kort'), ('b', 'Beta')]) %}inhoud-{{ b }}{% endcall %}"
    h = _html(app, t)
    assert '<div class="tabblokken__balk" role="tablist" aria-label="Delen" hidden>' in h
    assert 'role="tab" id="tab-a" aria-controls="a-inhoud" aria-selected="false" tabindex="-1">Alfa<span class="tabblokken__teller">3</span>' in h
    assert '<details class="tabblokken__blok uitklap kaart" id="a" open>' in h and "inhoud-a" in h and "inhoud-b" in h
    assert '<span class="tabblokken__samenvatting">kort</span>' in h


def test_hulpjes(app):
    with app.test_request_context("/film/1?bewerk=x&y=2"):
        assert bewerk_url("t") == "/film/1?y=2&bewerk=t" and bewerk_url(None) == "/film/1?y=2"
        assert "bewerkveld" in macro_html("bewerkveld", "t", "Titel", "A", "/x")
    with app.test_request_context("/opslaan", method="POST", data={"terug": "/film/1?bewerk=t&y=2"}):
        assert terug_naar("t") == "/film/1?y=2#t" and bewerk_url("t") == "/film/1?y=2&bewerk=t"
    with app.test_request_context("/opslaan", method="POST", data={"terug": "https://elders.nl/x"}):
        assert terug_naar() == "/"                                                     # geen open redirect


def test_opslaan_json_en_redirect(client):
    r = client.post("/beheer/stijlgids/bewerk/titel", data={"waarde": "Hamnet (film)", "terug": "/beheer/stijlgids?bewerk=sg-titel"},
                    headers={"X-Snel": "1"})
    d = r.get_json()
    assert r.status_code == 200 and d["ok"] and 'id="sg-titel"' in d["html"] and "Hamnet (film)" in d["html"]
    assert "bewerkveld--aangepast" in d["html"] and "Terug naar voorstel (Hamnet)" in d["html"]
    assert 'href="/beheer/stijlgids?bewerk=sg-titel#sg-titel"' in d["html"]                  # potlood naar de pagina, niet de POST
    assert "Hamnet (film)" in d["bijwerken"]["#sg-bewerk-kop"]
    r = client.post("/beheer/stijlgids/bewerk/titel", data={"waarde": " "}, headers={"X-Snel": "1"})
    assert r.status_code == 400 and r.get_json() == {"ok": False, "melding": "Een titel mag niet leeg zijn."}
    r = client.post("/beheer/stijlgids/bewerk/premiere", data={"waarde": "27-11-2025", "terug": "/beheer/stijlgids"},
                    headers={"Referer": "http://localhost/beheer/stijlgids"})
    assert r.status_code == 302                                                       # zonder script: gewone melding
    r = client.post("/beheer/stijlgids/bewerk/duur", data={"waarde": "130", "terug": "/beheer/stijlgids?bewerk=sg-duur"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/beheer/stijlgids#sg-duur")
    r = client.post("/beheer/stijlgids/bewerk/titel/terug", data={"terug": "/beheer/stijlgids"}, headers={"X-Snel": "1"})
    assert r.get_json()["ok"] and "bewerkveld--aangepast" not in r.get_json()["html"]
    r = client.post("/beheer/stijlgids/bewerk/genres", data={"waarde": ["Genre: Drama", "Nieuw genre", ""]}, headers={"X-Snel": "1"})
    assert "Drama, Nieuw genre" in r.get_json()["html"]


def test_stijlgids_en_css(client):
    html = client.get("/beheer/stijlgids").get_data(as_text=True)
    for stuk in ('id="meerkeuze"', 'id="bewerkveld"', 'id="tabblokken"', "data-meerkeuze", "data-bewerkveld", "data-tabblokken",
                 'id="sg-bewerk-kop"'):
        assert stuk in html, stuk
    assert 'style="' not in html
    css = open("app/static/stijl.css", encoding="utf-8").read()
    for sel in (".meerkeuze__knop", ".meerkeuze__paneel", ".bewerkveld__potlood", ".bewerkveld--aangepast", ".tabblokken.is-tabs"):
        assert sel in css, sel
    assert "min-height: var(--tikvlak)" in css.split(".meerkeuze__optie {")[1].split("}")[0]
    js = open("app/static/app.js", encoding="utf-8").read()
    for stuk in ('aria-multiselectable', '"X-Snel": "1"', "henk.onderdeel(\"[data-bewerkveld]\"", "(min-width: 720px)"):
        assert stuk in js, stuk
