"""Systeem: gezondheidscheck (Docker), manifest (W1) en service worker (vinkje offline)."""
from flask import Blueprint, abort, current_app, jsonify, render_template, send_from_directory, url_for

from . import config
from .db import db

bp = Blueprint("systeem", __name__)


@bp.get("/gezond")
def gezond():
    """Voor de healthcheck van Docker: de app draait en de database antwoordt."""
    db().execute("SELECT 1").fetchone()
    return jsonify(status="ok", versie=config.VERSIE)


@bp.get("/manifest.webmanifest")
def manifest():
    """Naam en kleuren komen uit config.py (N1); de iconen maakt scripts/maak_iconen.py uit icoon.svg (N2)."""
    iconen = [
        {"src": url_for("static", filename="iconen/icoon-192.png"), "sizes": "192x192", "type": "image/png"},
        {"src": url_for("static", filename="iconen/icoon-512.png"), "sizes": "512x512", "type": "image/png"},
        {"src": url_for("static", filename="iconen/icoon-maskable-512.png"), "sizes": "512x512",
         "type": "image/png", "purpose": "maskable"},
        {"src": url_for("static", filename="iconen/icoon.svg"), "sizes": "any", "type": "image/svg+xml"},
    ]
    antwoord = jsonify(name=config.APP_NAAM, short_name=config.KORTE_NAAM, lang="nl", start_url="/",
                       scope="/", display="standalone", background_color=config.KLEUR_ACHTERGROND,
                       theme_color=config.KLEUR_ACHTERGROND, icons=iconen)
    antwoord.mimetype = "application/manifest+json"
    return antwoord


@bp.get("/sw.js")
def service_worker():
    """De service worker moet op / staan om de hele app te mogen bedienen. Alleen met het vinkje offline."""
    if not current_app.config["VINKJES"]["offline"]:
        abort(404)
    antwoord = send_from_directory(current_app.static_folder, "sw.js", mimetype="text/javascript", max_age=0)
    antwoord.headers["Cache-Control"] = "no-cache"
    antwoord.headers["Service-Worker-Allowed"] = "/"
    return antwoord


@bp.get("/offline")
def offline():
    return render_template("systeem_offline.html")
