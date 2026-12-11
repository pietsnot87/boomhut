"""Hoe werkt dit? bij de paginatitel (0.18.0).

Een pagina schrijft haar uitleg nog steeds in {% block uitleg %}. base.html leest dat blok vóór de inhoud en zet het
hier klaar; paginakop() en detailkop() zetten dan een ?-knop naast de titel en de uitleg (dicht) direct onder de kop.
Heeft een pagina geen van die twee koppen, dan zet base.html de uitleg bovenaan de pagina (inklapbaar).
Alleen de eerste kop op een pagina krijgt de uitleg.
"""
from flask import g
from markupsafe import Markup


def zet(tekst) -> str:
    """Vanuit base.html: de uitleg van deze pagina (leeg = geen)."""
    g.uitleg_tekst = Markup(str(tekst).strip())
    g.uitleg_geplaatst = False
    return ""


def wacht() -> bool:
    """Is er uitleg die nog geen plek heeft?"""
    return bool(g.get("uitleg_tekst")) and not g.get("uitleg_geplaatst")


def pak() -> Markup:
    """De uitleg, één keer: daarna is hij geplaatst en geeft dit niets meer."""
    if not wacht():
        return Markup("")
    g.uitleg_geplaatst = True
    return g.uitleg_tekst


def registreer(app) -> None:
    app.jinja_env.globals.update(uitleg_zet=zet, uitleg_wacht=wacht, uitleg_pak=pak)
