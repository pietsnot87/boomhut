"""De hut: Wie woont er?, mijn blaadje en de plekken die nog gebouwd worden.

Het startscherm (de boom) staat in routes_main.start; dit onderdeel levert wat erbij hoort.
"""
from flask import Blueprint, abort, g, redirect, render_template, request, url_for

from . import boom
from .activiteit import log
from .meldingen import gelukt

bp = Blueprint("hut", __name__)

# Plekken in de boom. Ze krijgen in de volgende stappen een eigen onderdeel; tot dan een pagina met wat er komt.
PLEKKEN = {
    "prikbord": ("Prikbord", "In de hut komt een wand met kaartjes. Je maakt zelf een kaartje met een tekst of een "
                             "foto, en anderen kunnen erop reageren."),
    "gesprekjes": ("Gesprekjes", "In de brievenbus komen de gesprekjes: berichtjes heen en weer. Ouders lezen mee, en "
                                 "dat zie je ook."),
    "spelen": ("Spelen", "Op de schommel komt het rekenspel."),
    "opdracht": ("Opdracht van de week", "Bij het vogelhuisje (of de voerplank) staat straks elke week een opdracht."),
}


@bp.app_context_processor
def mijn_blaadje():
    """Je eigen blaadje rechtsboven in de boom en op het plankje: de weg naar Mijn blaadje, nieuws en uitloggen."""
    ik = g.get("ik")
    if not ik:
        return {"mijn": None}
    naam = boom.naam_van(ik)
    return {"mijn": {"blaadje": boom.blaadje_van(ik), "letter": naam[:1].upper(), "naam": naam}}


@bp.get("/bewoners")
def bewoners():
    return render_template("hut_bewoners.html", bewoners=boom.bewoners(), BLAADJES=boom.BLAADJES)


@bp.get("/plek/<naam>")
def plek(naam):
    if naam not in PLEKKEN:
        abort(404)
    titel, tekst = PLEKKEN[naam]
    return render_template("hut_plek.html", titel=titel, tekst=tekst)


@bp.route("/blaadje", methods=["GET", "POST"])
def blaadje():
    if request.method == "POST":
        boom.zet_profiel(g.ik["id"], request.form.get("gebruikersnaam", ""), request.form.get("blaadje", ""))
        log("blaadje aangepast", "gebruiker", g.ik["id"])
        gelukt("Je blaadje is bewaard.")
        return redirect(url_for("hut.blaadje"))
    return render_template("hut_blaadje.html", BLAADJES=boom.BLAADJES, gekozen=boom.blaadje_van(g.ik),
                           naam=boom.naam_van(g.ik))
