"""Inloggen, uitloggen, welkom (link gebruiken) en Mijn account."""
from flask import Blueprint, current_app, g, redirect, render_template, request, url_for

from . import gebruikers
from .activiteit import log
from .meldingen import Fout, gelukt
from .rechten import start_sessie, stop_sessie, veilig_doel

bp = Blueprint("auth", __name__)


def _adres() -> str:
    return request.remote_addr or "?"


@bp.route("/inloggen", methods=["GET", "POST"])
def inloggen():
    if g.get("ik"):
        return redirect(veilig_doel(request.args.get("volgende")))
    fout = None
    inlognaam = ""
    gedeeld = current_app.config["VINKJES"]["gedeelde_login"]
    if request.method == "POST":
        inlognaam = gebruikers.GEDEELD if gedeeld else request.form.get("inlognaam", "")
        try:
            gb = gebruikers.inloggen(inlognaam, request.form.get("wachtwoord", ""), _adres())
        except Fout as e:
            fout = str(e)
            gb_naam = gebruikers.op_inlognaam(inlognaam)
            if gebruikers.rem_actief(inlognaam, _adres()):
                log("inloggen even geblokkeerd", "gebruiker", gb_naam["id"] if gb_naam else None,
                    gebruiker_id=None, inlognaam=inlognaam[:80], adres=_adres())
            else:
                log("inloggen mislukt", "gebruiker", gb_naam["id"] if gb_naam else None,
                    gebruiker_id=None, inlognaam=inlognaam[:80])
        else:
            start_sessie(gb)
            log("ingelogd", gebruiker_id=gb["id"])
            return redirect(veilig_doel(request.args.get("volgende")))
    # Nog niemand? Dan moet eerst een beheerder worden gemaakt met het beheerscript.
    leeg = (gebruikers.op_inlognaam(gebruikers.GEDEELD) is None) if gedeeld else gebruikers.aantal() == 0
    return render_template("auth_inloggen.html", fout=fout, inlognaam=inlognaam, leeg=leeg, gedeeld=gedeeld), \
        (401 if fout else 200)


@bp.post("/uitloggen")
def uitloggen():
    stop_sessie()
    return redirect(url_for("auth.inloggen"))


@bp.route("/welkom/<token>", methods=["GET", "POST"])
def welkom(token):
    gb = gebruikers.bij_link(token)
    if gb is None:
        return render_template("auth_link_ongeldig.html"), 410
    fout = None
    if request.method == "POST":
        try:
            nieuw = gebruikers.zet_wachtwoord_via_link(token, request.form.get("w1", ""), request.form.get("w2", ""))
        except Fout as e:
            fout = str(e)
        else:
            start_sessie(nieuw)
            log("wachtwoord gekozen via link" if not gb["wachtwoord_hash"] else "wachtwoord hersteld via link",
                "gebruiker", nieuw["id"], gebruiker_id=nieuw["id"])
            gelukt(f"Welkom, {nieuw['naam'].split()[0]}!" if not gb["wachtwoord_hash"] else "Je nieuwe wachtwoord is ingesteld.")
            return redirect(url_for("main.start"))
    return render_template("auth_welkom.html", gb=gb, fout=fout, min=gebruikers.MIN_WACHTWOORD)


@bp.route("/account", methods=["GET", "POST"])
def account():
    if request.method == "POST":
        if request.form.get("actie") == "overal_uit":
            gebruikers.overal_uitloggen(g.ik["id"])
            log("overal uitgelogd", "gebruiker", g.ik["id"])
            start_sessie(gebruikers.op_id(g.ik["id"]))     # hier blijf je ingelogd
            gelukt("Je bent op al je andere apparaten uitgelogd.")
            return redirect(url_for("auth.account"))
        nieuw = gebruikers.wijzig_wachtwoord(g.ik["id"], request.form.get("huidig", ""),
                                             request.form.get("w1", ""), request.form.get("w2", ""))
        start_sessie(nieuw)                                 # andere apparaten zijn nu uitgelogd
        log("wachtwoord gewijzigd", "gebruiker", g.ik["id"])
        gelukt("Je wachtwoord is gewijzigd. Op je andere apparaten moet je opnieuw inloggen.")
        return redirect(url_for("auth.account"))
    return render_template("auth_account.html", min=gebruikers.MIN_WACHTWOORD)
