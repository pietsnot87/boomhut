"""Weergave: licht/donker/auto en tekstgrootte (K3–K6).

Ingelogd: per gebruiker in de database, dus ook op je andere apparaten (K6).
Niet ingelogd (inlogpagina, apps zonder accounts): in een cookie. Zo komt de pagina meteen goed binnen, zonder flits.
"""
from flask import Blueprint, g, jsonify, redirect, request

from .rechten import veilig_doel

from . import config

bp = Blueprint("weergave", __name__)
COOKIE = "weergave"
GELDIGE_THEMAS = {w for w, _ in config.THEMAS}
GELDIGE_GROOTTES = {w for w, _ in config.TEKSTGROOTTES}


def huidig() -> dict:
    ik = g.get("ik")
    if ik and (ik["thema"] or ik["tekstgrootte"]):
        thema, tekst = ik["thema"] or "", ik["tekstgrootte"] or ""
    else:
        thema, _, tekst = (request.cookies.get(COOKIE) or "").partition("|")
    return {
        "thema": thema if thema in GELDIGE_THEMAS else config.STANDAARD_THEMA,
        "tekstgrootte": tekst if tekst in GELDIGE_GROOTTES else "normaal",
    }


@bp.post("/weergave")
def zet():
    nu = huidig()
    thema = request.form.get("thema", nu["thema"])
    tekst = request.form.get("tekstgrootte", nu["tekstgrootte"])
    if thema not in GELDIGE_THEMAS:
        thema = nu["thema"]
    if tekst not in GELDIGE_GROOTTES:
        tekst = nu["tekstgrootte"]
    if g.get("ik"):
        from .gebruikers import zet_weergave
        zet_weergave(g.ik["id"], thema, tekst)
    if request.headers.get("X-Snel") == "1":
        antwoord = jsonify(thema=thema, tekstgrootte=tekst)
    else:
        antwoord = redirect(veilig_doel(request.form.get("terug")))
    antwoord.set_cookie(COOKIE, f"{thema}|{tekst}", max_age=365 * 24 * 3600, samesite="Lax", httponly=True,
                        secure=request.is_secure)
    return antwoord


def registreer(app) -> None:
    app.register_blueprint(bp)

    @app.before_request
    def _laad():
        g.weergave = huidig()

    @app.context_processor
    def _weergave():
        return {"weergave": g.get("weergave") or huidig(),
                "THEMAS": config.THEMAS, "TEKSTGROOTTES": config.TEKSTGROOTTES}
