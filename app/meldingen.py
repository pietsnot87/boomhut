"""Meldingen aan de gebruiker (besluit P3) en de Fout-klasse.

- gelukt(tekst): verschijnt als toast die vanzelf verdwijnt.
- Fout("...") gooien in een route: de gebruiker ziet een vaste melding bovenaan en gaat terug
  naar het formulier (Post/Redirect/Get), met wat hij had ingevuld.
"""
from flask import flash, g, jsonify, redirect, request, session, url_for


class Fout(ValueError):
    """Een fout die de gebruiker zelf kan oplossen. De tekst is voor mensen, in gewone taal."""


def gelukt(tekst: str) -> None:
    flash(tekst, "gelukt")


def fout(tekst: str) -> None:
    flash(tekst, "fout")


def bewaar_invoer() -> None:
    """Onthoudt het ingevulde formulier één verzoek lang, zodat niets verloren gaat na een fout."""
    session["_invoer"] = {k: v for k, v in request.form.items() if k != "csrf_token"}


def invoer() -> dict:
    """In een template: invoer().get('titel', standaard). Eén keer per verzoek uit de sessie gehaald."""
    if "invoer" not in g:
        g.invoer = session.pop("_invoer", {})
    return g.invoer


def registreer(app) -> None:
    @app.errorhandler(Fout)
    def _fout(e):
        if request.headers.get("X-Snel") == "1":           # bewerken zonder herladen (app/bewerken.py, 0.34.0)
            return jsonify(ok=False, melding=str(e)), 400
        fout(str(e))
        if request.method == "POST":
            bewaar_invoer()
        doel = request.referrer or url_for("main.start")
        return redirect(doel)

    app.jinja_env.globals["invoer"] = invoer
