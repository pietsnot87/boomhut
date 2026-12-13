"""Inloggen met plaatjes en goedkeuren door een ouder (vinkje PLAATJESCODE). Uitleg: app/plaatjescode.py.

Het kind is tot het laatst niet ingelogd: wat het al deed (wie, welke plaatjes, welk verzoek) staat in
session["plaatjes"]. Pas als alles klopt (code goed, zo nodig een ouder akkoord) volgt start_sessie.
Elke tik is een gewone POST, dus het werkt ook zonder script; de plaatjes blijven op hun plek tot een poging klaar is.
"""
import random

from flask import (Blueprint, abort, after_this_request, current_app, flash, g, jsonify, redirect,
                   render_template, request, session, url_for)

from . import gebruikers, plaatjescode as pc, tijd
from .activiteit import log
from .meldingen import Fout, gelukt
from .rechten import start_sessie

bp = Blueprint("plaatjes", __name__)
OPEN = {"plaatjes.tik", "plaatjes.kies", "plaatjes.wacht", "plaatjes.stand"}


def set_namen() -> list[str]:
    return list(current_app.jinja_env.get_template("_plaatjes.html").module.NAMEN)


def _adres() -> str:
    return request.remote_addr or "?"


def kenmerk() -> str:
    """Kenmerk van dit apparaat (cookie); maakt er een als het er nog niet is."""
    k = request.cookies.get(pc.APPARAAT_COOKIE) or g.get("nieuw_kenmerk")
    if not k:
        k = g.nieuw_kenmerk = pc.nieuw_kenmerk()

        @after_this_request
        def zet(resp):
            resp.set_cookie(pc.APPARAAT_COOKIE, k, max_age=10 * 365 * 24 * 3600, httponly=True, samesite="Lax",
                            secure=current_app.config.get("SESSION_COOKIE_SECURE", False))
            return resp
    return k


def _stand() -> dict:
    return session.get("plaatjes") or {}


def _bewaar(**velden) -> None:
    s = dict(_stand())
    s.update(velden)
    session["plaatjes"] = s


def begin(gebruiker, fase: str = "tik", **extra) -> None:
    """Start de plaatjesstappen voor deze gebruiker (vanuit inloggen of de welkomstlink)."""
    session.pop("plaatjes", None)
    _bewaar(gid=gebruiker["id"], fase=fase, gekozen=[], volgorde=_hussel(), **extra)


def _hussel() -> list[str]:
    namen = set_namen()
    random.shuffle(namen)
    return namen


def _kind():
    s = _stand()
    gb = gebruikers.op_id(s["gid"]) if s.get("gid") else None
    if gb is None or not gb["actief"] or gb["inlogsoort"] != "plaatjes":
        session.pop("plaatjes", None)
        return None
    return gb


def _klaar(gb):
    """Alles klopt: inloggen, apparaat onthouden. Een sessie met plaatjes geldt tot het eind van de dag."""
    k = kenmerk()
    pc.onthoud(gb["id"], k, pc.apparaat_naam(request.headers.get("User-Agent", "")))
    from .db import db
    db().execute("UPDATE gebruikers SET laatst_ingelogd = ? WHERE id = ?", (tijd.nu_tekst(), gb["id"]))
    start_sessie(gebruikers.op_id(gb["id"]))
    session["dag"] = tijd.vandaag()
    log("ingelogd met plaatjes", gebruiker_id=gb["id"])
    return redirect(url_for("main.start"))


def _na_goede_code(gb):
    if pc.code_verlopen(gb):
        _bewaar(fase="kies1", gekozen=[], volgorde=_hussel(), reden="vernieuwen")
        return redirect(url_for("plaatjes.kies"))
    if pc.goedkeuring_nodig(gb, kenmerk()):
        return _vraag_ouder(gb)
    return _klaar(gb)


def _vraag_ouder(gb, nieuwe_code=None):
    vid, token = pc.maak_verzoek(gb, kenmerk(), pc.apparaat_naam(request.headers.get("User-Agent", "")), _adres(),
                                 nieuwe_code)
    log("vraagt een ouder om goed te keuren", "gebruiker", gb["id"], gebruiker_id=None)
    _bewaar(fase="wacht", verzoek=vid, token=token, gekozen=[])
    return redirect(url_for("plaatjes.wacht"))


@bp.route("/inloggen/plaatjes", methods=["GET", "POST"])
def tik():
    gb = _kind()
    if gb is None:
        return redirect(url_for("auth.inloggen", ander=1))
    s = _stand()
    if s.get("fase") != "tik":
        return redirect(url_for("plaatjes.wacht" if s.get("fase") == "wacht" else "plaatjes.kies"))
    fout = None
    if request.method == "POST":
        if request.form.get("actie") == "opnieuw":
            _bewaar(gekozen=[])
            return redirect(url_for("plaatjes.tik"))
        if gb["plaatjes_slot"]:
            _bewaar(gekozen=[])
            return redirect(url_for("plaatjes.tik"))
        if gebruikers.rem_actief(gb["inlognaam"], _adres()):
            raise Fout(f"Te veel mislukte pogingen. Probeer het over {gebruikers.POGING_VENSTER_MIN} minuten opnieuw.")
        p = request.form.get("plaatje", "")
        gekozen = list(s.get("gekozen", []))
        if p in set_namen() and len(gekozen) < pc.AANTAL:
            gekozen.append(p)
        if len(gekozen) < pc.AANTAL:
            _bewaar(gekozen=gekozen)
            return redirect(url_for("plaatjes.tik"))
        if pc.probeer(gb, gekozen, _adres()):
            return _na_goede_code(gebruikers.op_id(gb["id"]))
        gb = gebruikers.op_id(gb["id"])
        _bewaar(gekozen=[], volgorde=_hussel(), fout_poging=gekozen)
        if gb["plaatjes_slot"]:
            log("plaatjescode op slot", "gebruiker", gb["id"], gebruiker_id=None, adres=_adres())
        else:
            log("plaatjescode fout", "gebruiker", gb["id"], gebruiker_id=None)
        return redirect(url_for("plaatjes.tik"))
    s = _stand()
    fout_poging = s.get("fout_poging")
    if fout_poging and request.method == "GET":
        _bewaar(fout_poging=None)
    return render_template("plaatjes_tik.html", gb=gb, volgorde=s["volgorde"], gekozen=s.get("gekozen", []),
                           fout_poging=fout_poging, over=pc.MAX_FOUT - (gb["plaatjes_fout"] or 0), fout=fout,
                           op_slot=bool(gb["plaatjes_slot"]))


@bp.route("/inloggen/nieuwe-code", methods=["GET", "POST"])
def kies():
    gb = _kind()
    if gb is None:
        return redirect(url_for("auth.inloggen"))
    s = _stand()
    if s.get("fase") not in ("kies1", "kies2"):
        return redirect(url_for("plaatjes.tik" if s.get("fase") == "tik" else "plaatjes.wacht"))
    if request.method == "POST":
        if request.form.get("actie") == "opnieuw":
            _bewaar(fase="kies1", gekozen=[], eerste=None)
            return redirect(url_for("plaatjes.kies"))
        p = request.form.get("plaatje", "")
        gekozen = list(s.get("gekozen", []))
        if p in set_namen() and p not in gekozen and len(gekozen) < pc.AANTAL:
            gekozen.append(p)
        if len(gekozen) < pc.AANTAL:
            _bewaar(gekozen=gekozen)
            return redirect(url_for("plaatjes.kies"))
        if s["fase"] == "kies1":
            _bewaar(fase="kies2", eerste=gekozen, gekozen=[], volgorde=_hussel())
            return redirect(url_for("plaatjes.kies"))
        if gekozen != s.get("eerste"):
            _bewaar(fase="kies1", eerste=None, gekozen=[], volgorde=_hussel())
            flash("Dat was niet hetzelfde. Kies je 4 plaatjes nog een keer.", "fout")
            return redirect(url_for("plaatjes.kies"))
        if s.get("reden") == "welkom":
            # De ouder maakte de link en is erbij: code meteen zetten en dit apparaat goedkeuren.
            pc.zet_code(gb["id"], gekozen)
            from .db import db
            db().execute("DELETE FROM links WHERE gebruiker_id = ?", (gb["id"],))
            log("plaatjescode gekozen via link", "gebruiker", gb["id"], gebruiker_id=gb["id"])
            antwoord = _klaar(gb)
            pc.onthoud(gb["id"], kenmerk(), pc.apparaat_naam(request.headers.get("User-Agent", "")))
            db().execute("UPDATE apparaten SET goedgekeurd_op = ? WHERE gebruiker_id = ?", (tijd.nu_tekst(), gb["id"]))
            gelukt(f"Welkom, {gb['naam'].split()[0]}! Onthoud je plaatjes goed.")
            return antwoord
        return _vraag_ouder(gb, nieuwe_code=gekozen)
    return render_template("plaatjes_kies.html", gb=gb, volgorde=s["volgorde"], gekozen=s.get("gekozen", []),
                           tweede=s["fase"] == "kies2", welkom=s.get("reden") == "welkom")


@bp.route("/inloggen/wacht", methods=["GET", "POST"])
def wacht():
    gb = _kind()
    s = _stand()
    if gb is None or s.get("fase") != "wacht":
        return redirect(url_for("auth.inloggen"))
    v = pc.verzoek(s["verzoek"])
    if request.method == "POST":                      # opnieuw vragen na verlopen of nee
        return _vraag_ouder(gb, nieuwe_code=None) if not (v and v["nieuwe_hash"]) else redirect(url_for("plaatjes.wacht"))
    if v and v["status"] == "goed":
        return _klaar(gebruikers.op_id(gb["id"]))
    qr_url = (current_app.config.get("BASIS_URL") or request.host_url.rstrip("/")) + \
        url_for("plaatjes.qr", token=s["token"])
    return render_template("plaatjes_wacht.html", gb=gb, v=v, qr=_qr_svg(qr_url), qr_url=qr_url)


@bp.get("/inloggen/wacht/stand")
def stand():
    s = _stand()
    v = pc.verzoek(s["verzoek"]) if s.get("fase") == "wacht" and s.get("verzoek") else None
    return jsonify({"status": v["status"] if v else "geen"})


def _qr_svg(tekst: str) -> str:
    import segno
    return segno.make(tekst, error="m").svg_inline(scale=5, dark="#1f1d1a", light="#ffffff", omitsize=True,
                                                    svgclass="qr__beeld", lineclass=None)


# --- Voor de ouder -------------------------------------------------------------------------------

@bp.get("/goedkeuren/<token>")
def qr(token):
    """Hier komt de ouder als hij de QR-code scant (inloggen kan eerst nodig zijn)."""
    v = pc.verzoek_bij_token(token)
    if v is None or not pc.mag_goedkeuren(g.ik, v["gebruiker_id"]):
        abort(404)
    return render_template("plaatjes_verzoek.html", v=v)


@bp.get("/goedkeuren")
def lijst():
    if not gebruikers.heeft_rol(g.ik, "beheerder"):
        abort(404)
    return render_template("plaatjes_verzoeken.html", verzoeken=pc.open_voor(g.ik))


@bp.post("/goedkeuren/verzoek/<int:vid>")
def beslis(vid):
    v = pc.verzoek(vid)
    if v is None or not pc.mag_goedkeuren(g.ik, v["gebruiker_id"]):
        abort(404)
    ja = request.form.get("besluit") == "ja"
    pc.beslis(v, g.ik, ja)
    log("inloggen goedgekeurd" if ja else "inloggen niet goedgekeurd", "gebruiker", v["gebruiker_id"],
        nieuwe_code="ja" if v["nieuwe_hash"] else "nee")
    voornaam = v["kind_naam"].split()[0]
    gelukt(f"{voornaam} kan verder." if ja else f"{voornaam} ziet dat je nee zei.")
    return redirect(url_for("plaatjes.lijst"))
