"""Boomhut — besloten boomhut voor een kring van gezinnen, gebouwd op Henk Basis (skill henk-apps).

Opbouw: één blueprint per onderdeel (routes_*.py), één stylesheet, één basistemplate.
"""
import os
import secrets
from datetime import timedelta
from urllib.parse import urlsplit

from flask import Flask, g, redirect, render_template, request
from flask_wtf.csrf import CSRFError, CSRFProtect
from werkzeug.middleware.proxy_fix import ProxyFix

from . import config, rechten, tijd
from . import db as dbmod
from . import backup, meldingen, nieuws, plaatjescode, taken, uitleg, weergave
from .gebruikers import ROL_NAAM, heeft_rol

csrf = CSRFProtect()


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    data = (test_config or {}).get("DATA") or config.DATA
    os.makedirs(data, exist_ok=True)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY") or _bewaarde_sleutel(data),
        DATA=data,
        DATABASE=os.path.join(data, f"{config.TECHNISCHE_NAAM}.db"),
        SESSION_COOKIE_NAME=f"{config.TECHNISCHE_NAAM}_sessie",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "1") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(days=365),   # G8
        WTF_CSRF_TIME_LIMIT=None,                          # token geldig zolang de sessie (G6)
        BASIS_URL=os.environ.get("BASIS_URL", "").rstrip("/"),  # voor links in het beheerscript
        VINKJES=dict(config.VINKJES),
        NIEUWS_BESTAND=nieuws.standaard_pad(os.path.dirname(__file__)),
    )
    if test_config:
        vinkjes = {**app.config["VINKJES"], **test_config.pop("VINKJES", {})}
        app.config.update(test_config, VINKJES=vinkjes)
    dbmod.migreer(app.config["DATABASE"])
    nieuws.bij_opstarten(app.config["DATABASE"], app.config["NIEUWS_BESTAND"])   # Wat is er nieuw vanzelf (0.35.0)

    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)  # achter de DSM-proxy
    app.teardown_appcontext(dbmod.sluit)
    csrf.init_app(app)
    app.before_request(rechten.laad_gebruiker)
    app.before_request(rechten.inloggen_vereist)
    meldingen.registreer(app)
    weergave.registreer(app)
    uitleg.registreer(app)
    app.before_request(backup.dagelijks)
    taken.registreer(app, "dagkopie", "Dagkopie", rood_na_uur=36, laatst=lambda: backup.laatste(app),
                     uitleg="Kopie van de database, elke dag bij het eerste bezoek")

    @app.errorhandler(CSRFError)
    def _csrf(_e):
        meldingen.fout("Dit formulier was verlopen. Probeer het nog een keer.")
        terug = urlsplit(request.referrer or "")
        return redirect(rechten.veilig_doel(terug.path + (f"?{terug.query}" if terug.query else "")))

    # Foutpagina's (0.32.0): in de stijl van de app en in gewone taal, in plaats van de Engelse pagina van Flask.
    # 404 zegt bewust niet of een pagina bestaat: "geen rechten" ziet er hetzelfde uit (G-regel: geen rechten = 404).
    @app.errorhandler(404)
    def _niet_gevonden(_e):
        return render_template("systeem_fout.html", titel="Deze pagina bestaat niet",
                               tekst="Het adres klopt niet, de pagina is weg, of je kunt hem niet zien. "
                                     "Via de start kom je weer verder."), 404

    @app.errorhandler(500)
    def _serverfout(_e):
        # De fout zelf staat al in de log (Flask logt hem vóór deze handler).
        try:
            return render_template("systeem_fout.html", titel="Er ging iets mis",
                                   tekst="Dit lukte niet door een fout in de app, niet door jou. "
                                         "Probeer het straks nog eens; blijft het gebeuren, meld het dan."), 500
        except Exception:                                # ook het template faalt: dan kale tekst
            return "Er ging iets mis. Probeer het straks nog eens.", 500, {"Content-Type": "text/plain; charset=utf-8"}

    @app.after_request
    def cache(antwoord):
        # private, no-cache (niet no-store): dan werken terugknop en scrollpositie. Een route die zelf no-store zet
        # (bijv. een fragment dat elke minuut ververst), houdt dat (0.29.2).
        if antwoord.mimetype == "text/html" and "no-store" not in antwoord.headers.get("Cache-Control", ""):
            antwoord.headers["Cache-Control"] = "private, no-cache"
        return antwoord

    from . import routes_main
    from .bewerken import bewerk_url
    from .url import url_met, url_velden

    @app.context_processor
    def overal():
        return {
            "APP_NAAM": config.APP_NAAM, "KORTE_NAAM": config.KORTE_NAAM,
            "ONDERTITEL": config.ONDERTITEL, "VERSIE": config.VERSIE,
            "BASIS_VERSIE": config.BASIS_VERSIE,
            "KLEUR_ACHTERGROND": config.KLEUR_ACHTERGROND, "tijd_nu": lambda: tijd.mooi(tijd.nu_tekst(), True),
            "TOEVOEGEN": app.config["VINKJES"]["toevoegen"], "VINKJES": app.config["VINKJES"],
            "ik": g.get("ik"), "heeft_rol": heeft_rol, "ROL_NAAM": ROL_NAAM,
            "statisch": statisch, "nieuws_ongelezen": routes_main.ongelezen(),
            "url_met": url_met, "url_velden": url_velden, "bewerk_url": bewerk_url,
            "taken_rood": lambda: taken.rood(app) if heeft_rol(g.get("ik"), "beheerder") else [],
            "inlogverzoeken": (lambda: plaatjescode.open_voor(g.get("ik"))) if app.config["VINKJES"]["plaatjescode"]
            else (lambda: []),
        }

    def statisch(bestand: str) -> str:
        """Pad naar een statisch bestand met ?v=<wijzigingstijd> (W2): nooit meer oude CSS of JS."""
        from flask import url_for
        try:
            versie = int(os.path.getmtime(os.path.join(app.static_folder, bestand)))
        except OSError:
            versie = config.VERSIE
        return url_for("static", filename=bestand, v=versie)

    app.jinja_env.filters["mooi"] = tijd.mooi
    app.jinja_env.filters["moment"] = tijd.moment      # besluit 20: 'vandaag 10:15', nooit afbreken
    app.jinja_env.filters["initialen"] = initialen

    from .routes_auth import bp as auth_bp
    from .routes_main import bp as main_bp
    from .routes_beheer import bp as beheer_bp
    from .routes_hut import bp as hut_bp
    from .routes_plaatjes import bp as plaatjes_bp
    from .routes_systeem import bp as systeem_bp
    app.register_blueprint(systeem_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(beheer_bp)
    app.register_blueprint(hut_bp)
    if app.config["VINKJES"]["plaatjescode"]:
        app.register_blueprint(plaatjes_bp)
    return app


def initialen(naam: str) -> str:
    delen = [d for d in (naam or "").split() if d[:1].isupper()] or (naam or "?").split()
    return (delen[0][:1] + (delen[-1][:1] if len(delen) > 1 else "")).upper()


def _bewaarde_sleutel(data: str) -> str:
    """Zonder SECRET_KEY in .env: één sleutel in data/, gedeeld door alle workers."""
    pad = os.path.join(data, "geheim.sleutel")
    if not os.path.exists(pad):
        with open(pad, "w") as f:
            f.write(secrets.token_hex(32))
        os.chmod(pad, 0o600)
    with open(pad) as f:
        return f.read().strip()
