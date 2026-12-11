"""0.19.0: rood alleen voor actie (balken neutraal), keuzeknoppen als segment, ranglijst zonder streepjes, legenda."""
import re

from flask import render_template_string

from app import grafiek

CSS = open("app/static/stijl.css", encoding="utf-8").read()


def _regel(selector):
    """De regel die met deze selector begint (niet een langere selector waar hij in voorkomt)."""
    return re.search("^" + re.escape(selector) + r" \{([^}]*)\}", CSS, re.M).group(1)


def test_balken_neutraal():
    assert "var(--balk)" in _regel(".staaf__vul") and "var(--balk)" in _regel(".grafiek__staaf")


def test_keuzeknoppen_zoals_segment():
    gekozen = _regel(".keuzeknoppen__knop input:checked + span")
    assert "accent" not in gekozen and "var(--vlak)" in gekozen
    assert "var(--vlak-zacht)" in _regel(".keuzeknoppen__rij")


def test_ranglijst_zonder_streepjes():
    assert "text-decoration: none" in _regel(".ranglijst__titel a")
    assert ".ranglijst__titel a:focus-visible" in CSS


def test_legenda_anderen(app):
    g = grafiek.lijnen(["2025", "2026"], [{"naam": "A", "waarden": [1, 2], "url": "?a"},
                                          {"naam": "B", "waarden": [3, 4], "uit": True, "url": "?b"},
                                          {"naam": "C", "waarden": [5, 6], "uit": True, "url": "?c"}], titel="T")
    with app.test_request_context("/"):
        h = render_template_string('{% from "_onderdelen.html" import grafiek with context %}{{ grafiek(g) }}', g=g)
    hoofd, anderen = h.split('<details class="grafiek__anderen">')
    assert 'href="?a"' in hoofd and 'href="?b"' not in hoofd
    assert "+2 anderen" in anderen and 'href="?b"' in anderen and 'href="?c"' in anderen
