"""Wie-rij (0.22.0): macro wierij en het voorbeeld in de stijlgids."""
from flask import render_template_string

M = '{% from "_onderdelen.html" import wierij with context %}'
MENSEN = "[{'waarde': 'a', 'naam': 'Anna'}, {'waarde': 'b', 'naam': 'Bram'}, {'waarde': 'c', 'naam': 'Cas', 'stil': 'stil'}]"


def _html(app, url, gekozen, ik="none"):
    with app.test_request_context(url):
        return render_template_string(M + "{{ wierij('wie', " + MENSEN + ", " + gekozen + ", ik=" + ik + ") }}")


def test_iedereen_tik_zet_uit(app):
    """0.36.0: bij iedereen staat alles aan; een tik zet die ene uit, Iedereen gaat naar alleen jij."""
    h = _html(app, "/beheer/stijlgids", "[]", ik="'b'")
    assert 'href="/beheer/stijlgids?wie=b" role="button" aria-pressed="true">Iedereen' in h
    assert ">Ik<" not in h
    assert h.index("Bram") < h.index("Anna") < h.index("Cas")      # jij vooraan, dan vaste volgorde, stil achteraan
    assert 'href="/beheer/stijlgids?wie=b&amp;wie=c" role="button" aria-pressed="true"' in h   # Anna uit
    assert 'wierij__chip--stil" href="/beheer/stijlgids?wie=a&amp;wie=b"' in h and 'title="stil"' in h


def test_deel_aan_vaste_plek(app):
    h = _html(app, "/beheer/stijlgids?wie=c&pagina=3", "['c']")
    assert 'aria-pressed="false">Iedereen' in h and 'href="/beheer/stijlgids" role="button" aria-pressed="false">Iedereen' in h
    assert h.index("Anna") < h.index("Cas")                       # gekozen blijft op zijn plek
    assert 'href="/beheer/stijlgids" role="button" aria-pressed="true"' in h     # laatste uit = iedereen
    assert 'href="/beheer/stijlgids?wie=a&amp;wie=c"' in h and "pagina" not in h


def test_allemaal_aan_is_iedereen(app):
    h = _html(app, "/beheer/stijlgids?wie=a&wie=b", "['a', 'b']")
    assert 'href="/beheer/stijlgids" role="button" aria-pressed="false"' in h   # Cas erbij = iedereen


def test_zonder_ik_niemand(app):
    h = _html(app, "/beheer/stijlgids", "[]")
    assert 'href="/beheer/stijlgids?wie=-" role="button" aria-pressed="true">Iedereen' in h
    h = _html(app, "/beheer/stijlgids?wie=-", "['-']")
    assert h.count('aria-pressed="false"') == 4 and 'href="/beheer/stijlgids?wie=a"' in h


def test_wie_keuze(app):
    from app.url import wie_keuze
    with app.test_request_context("/?wie=a&wie=x"):
        assert wie_keuze("wie", ["a", "b"]) == ["a"] and wie_keuze("ander") is None
    with app.test_request_context("/?wie=-"):
        assert wie_keuze("wie") == []


def test_stijlgids_wierij(client):
    h = client.get("/beheer/stijlgids?sg_wie=anna").get_data(as_text=True)
    assert 'id="wierij"' in h and "Gekozen: anna." in h and "data-wierij" in h


def test_wierij_met_foto(client):
    """0.23.0: niet gekozen alleen de foto (naam onzichtbaar en in title), gekozen foto + naam; zonder foto de stip."""
    h = client.get("/beheer/stijlgids?sg_wie=anna").get_data(as_text=True)
    rij = h.split('aria-label="Voor wie, met foto"')[1].split("</nav>")[0]
    assert rij.count('class="wierij__foto"') == 5 and rij.count("wierij__chip--foto") == 4
    assert 'title="Bram"' in rij and '<span class="onzichtbaar">Bram</span>' in rij
    assert 'alt="" width="28" height="28" loading="lazy">Anna</a>' in rij           # gekozen: foto en naam
    assert '<span class="wierij__stip" aria-hidden="true"></span>Fien</a>' in rij     # zonder foto de stip
    assert 'title="Eef · Al een jaar niet actief"' in rij



def test_url_met_ander_endpoint(app):
    """0.24.0: dezelfde parameters naar een andere pagina; de chips van de wie-rij ook."""
    from app.url import url_met
    with app.test_request_context("/beheer/stijlgids?x=1&pagina=3"):
        assert url_met("main.start", wie=["anna", "bram"]) == "/?x=1&wie=anna&wie=bram"
        h = render_template_string(M + "{{ wierij('wie', " + MENSEN + ", ['a'], endpoint='main.start') }}")
    assert 'href="/?x=1" role="button" aria-pressed="false">Iedereen' in h
    assert 'href="/?x=1&amp;wie=a&amp;wie=b"' in h      # Bram erbij
