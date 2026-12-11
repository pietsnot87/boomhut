"""Start, Over, Wat is er nieuw, Op je beginscherm en Meer (telefoon)."""
from flask import Blueprint, abort, g, redirect, render_template, request, url_for

from . import gebruikers, tijd
from .activiteit import log
from .db import db
from .gebruikers import heeft_rol
from .meldingen import Fout, gelukt

bp = Blueprint("main", __name__)


@bp.get("/")
def start():
    """De boom (Boomhut). Het seizoen volgt de kalender; ?seizoen=winter laat een ander seizoen zien."""
    from . import boom
    return render_template("main_start.html", seizoen=boom.seizoen(request.args.get("seizoen")),
                           post=False, nieuw={}, bewoners=boom.bewoners(), BLAADJES=boom.BLAADJES)


@bp.get("/over")
def over():
    return render_template("main_over.html")


@bp.route("/nieuw", methods=["GET", "POST"])
def nieuws():
    if request.method == "POST":
        # Beheerders schrijven hier zelf een bericht; iedereen ziet daarna een stip bij ⓘ.
        if not heeft_rol(g.ik, "beheerder"):
            abort(404)
        titel = request.form.get("titel", "").strip()
        if not titel:
            raise Fout("Geef het bericht een titel.")
        cur = db().execute("INSERT INTO nieuws (datum, titel, tekst, door) VALUES (?, ?, ?, ?)",
                           (tijd.vandaag(), titel[:120], request.form.get("tekst", "").strip(), g.ik["id"]))
        _gezien(cur.lastrowid)
        log("nieuwsbericht geplaatst", titel=titel)
        gelukt("Bericht geplaatst.")
        return redirect(url_for("main.nieuws"))
    berichten = db().execute("SELECT * FROM nieuws ORDER BY datum DESC, id DESC").fetchall()
    if berichten:
        _gezien(max(b["id"] for b in berichten))
    return render_template("main_nieuws.html", berichten=berichten)


def _gezien(tot_id: int) -> None:
    db().execute("UPDATE gebruikers SET nieuws_gezien = ? WHERE id = ?", (str(tot_id), g.ik["id"]))
    g.ik = gebruikers.op_id(g.ik["id"])          # meteen geen stip meer op deze pagina


def ongelezen() -> int:
    """Aantal nieuwsberichten dat je nog niet zag (stip bij ⓘ)."""
    ik = g.get("ik")
    if not ik:
        return 0
    return db().execute("SELECT COUNT(*) FROM nieuws WHERE id > ?", (int(ik["nieuws_gezien"] or 0),)).fetchone()[0]


@bp.get("/beginscherm")
def beginscherm():
    return render_template("main_beginscherm.html")


@bp.get("/meer")
def meer():
    return render_template("main_meer.html")
