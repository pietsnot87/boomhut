"""Bewaakt de uitkomst van de toegankelijkheidscontrole (2026-11-06, WCAG 2.1 AA)."""
import os
import re

import pytest

CSS = open(os.path.join(os.path.dirname(__file__), "..", "app", "static", "stijl.css")).read()


def _tokens(blok: str) -> dict:
    return dict(re.findall(r"--([a-z0-9-]+):\s*(#[0-9A-Fa-f]{6})", blok))


LICHT = _tokens(CSS[CSS.index(":root {"):CSS.index("@media (prefers-color-scheme: dark)")])
DONKER = _tokens(CSS[CSS.index(':root[data-thema="donker"]'):CSS.index("/* Tekstgrootte")])


def _lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    hoog, laag = sorted([_lum(a), _lum(b)], reverse=True)
    return (hoog + 0.05) / (laag + 0.05)


@pytest.mark.parametrize("thema", [LICHT, DONKER], ids=["licht", "donker"])
@pytest.mark.parametrize("voor,achter,eis", [
    ("tekst", "achtergrond", 4.5), ("tekst-gedempt", "vlak-zacht", 4.5), ("tekst-zacht", "achtergrond", 4.5),
    ("tekst-zacht", "vlak-zacht", 4.5), ("accent", "achtergrond", 4.5), ("accent-tekst", "accent", 4.5),
    ("rand-veld", "vlak", 3.0), ("rand-veld", "achtergrond", 3.0),
    ("balk", "vlak", 3.0), ("balk", "achtergrond", 3.0), ("balk", "vlak-zacht", 3.0),
])
def test_contrast(thema, voor, achter, eis):
    assert contrast(thema[voor], thema[achter]) >= eis, f"{voor} op {achter}"


def _lab(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c]
    xyz = ((c[0] * 0.4124 + c[1] * 0.3576 + c[2] * 0.1805) / 0.95047, c[0] * 0.2126 + c[1] * 0.7152 + c[2] * 0.0722,
           (c[0] * 0.0193 + c[1] * 0.1192 + c[2] * 0.9505) / 1.08883)
    f = [t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116 for t in xyz]
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])


@pytest.mark.parametrize("thema", [LICHT, DONKER], ids=["licht", "donker"])
def test_grafiekkleuren(thema):
    """0.12.4: acht lijnkleuren, elk minstens 3:1 op vlak en achtergrond, onderling duidelijk anders (ΔE ≥ 25)."""
    import itertools
    import math
    kleuren = [thema[f"grafiek-{i}"] for i in range(1, 9)]
    for i, k in enumerate(kleuren, 1):
        for achter in ("vlak", "achtergrond"):
            assert contrast(k, thema[achter]) >= 3.0, f"grafiek-{i} op {achter}"
    for (i, a), (j, b) in itertools.combinations(enumerate(kleuren, 1), 2):
        assert math.dist(_lab(a), _lab(b)) >= 25, f"grafiek-{i} en grafiek-{j} lijken te veel op elkaar"


def test_link_naar_de_inhoud(client):
    tekst = client.get("/").get_data(as_text=True)
    assert '<a class="overslaan" href="#inhoud">' in tekst and 'id="inhoud"' in tekst


def test_typografie_en_keuzebalk_0_21(app):
    """0.21.0: 16 px, regelhoogte 1,45, kaartgetal in de bedieningsletter; keuzebalken even hoog en gelijk op de telefoon."""
    css = open(app.static_folder + "/stijl.css").read()
    assert "--maat-basis: 1rem;" in css and "/1.45 var(--letter-bediening)" in css
    assert ".statkaart__waarde { font: 600 1.5rem/1.2 var(--letter-bediening)" in css
    assert css.count("min-height: var(--keuze-hoogte)") >= 3
    assert ".segment > a, .keuzeknoppen__knop { flex: 1 1 0; min-width: max-content; }" in css


def test_stijlgids_keuzebalk(client):
    h = client.get("/beheer/stijlgids").get_data(as_text=True)
    assert 'id="keuzebalk"' in h and "Alleen deze" in h
