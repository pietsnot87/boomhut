"""Detailkop (0.8.0): macro detailkop en het voorbeeld in de stijlgids."""
from flask import render_template_string

M = '{% from "_onderdelen.html" import detailkop with context %}'


def _html(app, aanroep):
    with app.test_request_context("/"):
        return render_template_string(M + aanroep)


def test_detailkop_minimaal(app):
    h = _html(app, "{{ detailkop('Slowdive') }}")
    assert '<h1 class="detailkop__titel">Slowdive</h1>' in h and '<span class="detailkop__initialen" aria-hidden="true">Sl</span>' in h and '<img' not in h
    assert "detailkop__chips" not in h and "detailkop__tekst" not in h and "detailkop__acties" not in h


def test_detailkop_alles(app):
    h = _html(app, "{{ detailkop('X <b>', sub='sub', beeld='https://cdn.example/x.jpg', chips=['a', ('b', '/b')], "
                   "link='https://last.fm/x', link_tekst='Last.fm', tekst=['een', 'twee <i>', 'drie']) }}")
    assert 'detailkop__initialen" aria-hidden="true">X </span><img' in h and "X &lt;b&gt;" in h and 'loading="lazy" referrerpolicy="no-referrer"' in h and 'src="https://cdn.example/x.jpg"' in h
    assert '<span class="chip">a</span>' in h and '<a class="chip chip--link" href="/b">b</a>' in h
    assert 'href="https://last.fm/x" rel="noopener noreferrer"' in h and "<span>Last.fm</span>" in h
    zicht, meer = h.split("<summary>Meer lezen</summary>")
    assert "<p>een</p>" in zicht and "twee &lt;i&gt;" in meer and "<p>drie</p>" in meer       # tekst wordt ge-escaped
    h = _html(app, "{{ detailkop('X', tekst=['een']) }}")
    assert "Meer lezen" not in h                                                             # niets uit te klappen
    h = _html(app, "{% call detailkop('X') %}<button class=\"knop\">Volgen</button>{% endcall %}")
    assert '<div class="detailkop__acties"><button class="knop">Volgen</button>' in h


def test_stijlgids_detailkop(client):
    tekst = client.get("/beheer/stijlgids").get_data(as_text=True)
    assert 'id="detailkop"' in tekst and "Bakkerij De Korenaar</h1>" in tekst and "Meer lezen" in tekst
