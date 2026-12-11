"""Bladeren (0.11.0): macro bladeren en het voorbeeld in de stijlgids."""
from flask import render_template_string

M = '{% from "_onderdelen.html" import bladeren with context %}'


def _html(app, aanroep):
    with app.test_request_context("/"):
        return render_template_string(M + "{{ " + aanroep + " }}")


def test_bladeren_met_buren(app):
    h = _html(app, "bladeren('maart 2024', '2024-03', vorige=('/a', 'februari 2024'), volgende=('/c', 'april 2024'), nu=('/n', 'Deze maand'))")
    assert '<a class="bladeren__pijl" href="/a" rel="prev">' in h and "Vorige: februari 2024" in h
    assert '<a class="bladeren__pijl" href="/c" rel="next">' in h and "Volgende: april 2024" in h
    assert '<h1 class="bladeren__naam">maart 2024</h1>' in h and '2024-03 · <a href="/n">Deze maand</a>' in h


def test_bladeren_zonder_volgende(app):
    h = _html(app, "bladeren('vandaag', vorige=('/a', 'gisteren'), niveau=2)")
    assert 'bladeren__pijl--uit' in h and 'rel="next"' not in h and "<h2" in h and "bladeren__sub" not in h


def test_stijlgids_bladeren(client):
    tekst = client.get("/beheer/stijlgids").get_data(as_text=True)
    assert 'id="bladeren"' in tekst and tekst.count('class="bladeren"') == 2   # 0.12.0 kalender; 0.37.0 ook in de periodebalk


def test_ranglijst_zonder_rang(client):
    """0.11.1: variant zonder rangnummer, met voorbeeld in de stijlgids."""
    tekst = client.get("/beheer/stijlgids").get_data(as_text=True)
    assert 'class="kaart ranglijst ranglijst--zonder-rang"' in tekst


def test_bladeren_als_paginatitel_met_uitleg(client):
    """0.20.0: bladeren als paginatitel (niveau 1) krijgt de ?-knop van Hoe werkt dit?; niveau 2 niet."""
    from flask import render_template_string
    app = client.application
    with app.test_request_context("/"):
        h = render_template_string('{% from "_onderdelen.html" import bladeren with context %}'
                                   '{{ uitleg_zet("<p>Uitleg</p>") }}{{ bladeren("maart 2024") }}')
    assert 'class="bladeren__titelrij"' in h and "data-uitlegknop" in h and 'id="uitleg"' in h
    with app.test_request_context("/"):
        h = render_template_string('{% from "_onderdelen.html" import bladeren with context %}'
                                   '{{ uitleg_zet("<p>Uitleg</p>") }}{{ bladeren("maart 2024", niveau=2) }}')
    assert "data-uitlegknop" not in h
