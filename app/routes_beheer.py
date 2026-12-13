"""Beheer (alleen beheerders): gebruikers, activiteitenlog, prullenbak en stijlgids."""
from flask import Blueprint, abort, current_app, g, jsonify, redirect, render_template, request, session, url_for
from markupsafe import Markup

from datetime import datetime, timedelta

from . import activiteit, gebruikers, grafiek, kalender, plaatjescode, prullenbak, taken, tijd, vers
from .activiteit import log
from .bewerken import bewerkt, macro_html
from .gebruikers import heeft_rol
from .meldingen import Fout, gelukt
from .periode import periode_uit
from .sortering import Kolom, sortering_uit

bp = Blueprint("beheer", __name__, url_prefix="/beheer")


@bp.before_request
def alleen_beheerders():
    if not heeft_rol(g.get("ik"), "beheerder"):
        abort(404)
    # Gedeelde login: er zijn geen losse accounts om te beheren.
    if current_app.config["VINKJES"]["gedeelde_login"] and request.endpoint and \
            request.endpoint.startswith("beheer.gebruiker"):
        abort(404)


def _rolkeuzes():
    return [(r, gebruikers.ROL_NAAM.get(r, r)) for r in gebruikers.ROLLEN]


def link_url(token: str) -> str:
    """Volledige link om te delen. Achter de DSM-proxy klopt request.host_url dankzij ProxyFix;
    BASIS_URL in .env gaat voor als die gezet is."""
    basis = current_app.config.get("BASIS_URL") or request.host_url.rstrip("/")
    return basis + url_for("auth.welkom", token=token)


@bp.get("/")
def overzicht():
    return render_template("beheer_overzicht.html", n_prullenbak=len(prullenbak.inhoud()), taken=taken.stand(vers=True))


# --- Gebruikers -----------------------------------------------------------------------

@bp.get("/gebruikers")
def gebruikers_lijst():
    lijst = gebruikers.alle()
    links = {gb["id"]: gebruikers.link_geldig_tot(gb["id"]) for gb in lijst}
    return render_template("beheer_gebruikers.html", lijst=lijst, links=links,
                           nieuwe_link=session.pop("nieuwe_link", None))


@bp.route("/gebruikers/nieuw", methods=["GET", "POST"])
def gebruiker_nieuw():
    if request.method == "POST":
        gid, token = gebruikers.maak(request.form.get("naam", ""), request.form.get("inlognaam", ""),
                                     request.form.get("rol", "lid"))
        if current_app.config["VINKJES"]["plaatjescode"] and request.form.get("inlogsoort") == "plaatjes":
            plaatjescode.zet_instellingen(gid, "plaatjes", "elke_dag",
                                          [g.ik["id"]] if heeft_rol(g.ik, "beheerder") else [])
        gb = gebruikers.op_id(gid)
        log("account aangemaakt", "gebruiker", gid, naam=gb["naam"], rol=gb["rol"])
        session["nieuwe_link"] = {"naam": gb["naam"], "url": link_url(token), "herstel": False}
        return redirect(url_for("beheer.gebruikers_lijst"))
    return render_template("beheer_gebruiker_nieuw.html", rolkeuzes=_rolkeuzes(), inlogsoorten=plaatjescode.INLOGSOORTEN)


@bp.get("/gebruikers/voorstel")
def inlognaam_voorstel():
    return {"inlognaam": gebruikers.inlognaam_voorstel(request.args.get("naam", ""))}


@bp.route("/gebruikers/<int:gid>", methods=["GET", "POST"])
def gebruiker(gid):
    gb = gebruikers.op_id(gid)
    if gb is None:
        abort(404)
    if request.method == "POST":
        actie = request.form.get("actie")
        if actie == "opslaan":
            gebruikers.zet_naam(gid, request.form.get("naam", ""))
            if request.form.get("rol") != gb["rol"]:
                gebruikers.zet_rol(gid, request.form.get("rol", ""))
                log("rol gewijzigd", "gebruiker", gid, van=gb["rol"], naar=request.form.get("rol"))
            gelukt("Opgeslagen.")
        elif actie == "link":
            token = gebruikers.nieuwe_link(gid)
            herstel = bool(gb["wachtwoord_hash"])
            log("herstellink gemaakt" if herstel else "nieuwe uitnodigingslink", "gebruiker", gid)
            session["nieuwe_link"] = {"naam": gb["naam"], "url": link_url(token), "herstel": herstel}
            return redirect(url_for("beheer.gebruikers_lijst"))
        elif actie in ("blokkeer", "toelaten"):
            if actie == "blokkeer" and gid == g.ik["id"]:
                raise Fout("Je kunt jezelf niet blokkeren.")
            gebruikers.zet_actief(gid, actie == "toelaten")
            log("geblokkeerd" if actie == "blokkeer" else "weer toegelaten", "gebruiker", gid)
            gelukt(f"{gb['naam']} is {'geblokkeerd' if actie == 'blokkeer' else 'weer toegelaten'}.")
        elif actie == "inloggen_opslaan":
            ouders = [int(x) for x in request.form.getlist("ouders") if x.isdigit()]
            plaatjescode.zet_instellingen(gid, request.form.get("inlogsoort", ""), request.form.get("goedkeuren", ""), ouders)
            log("inloginstellingen gewijzigd", "gebruiker", gid, inlogsoort=request.form.get("inlogsoort"),
                goedkeuren=request.form.get("goedkeuren"))
            gelukt("Opgeslagen.")
        elif actie == "plaatjes_open":
            plaatjescode.openmaken(gid)
            log("plaatjescode weer opengemaakt", "gebruiker", gid)
            gelukt(f"De plaatjescode van {gb['naam'].split()[0]} is weer open.")
        elif actie == "plaatjes_vernieuwen":
            plaatjescode.laat_vernieuwen(gid)
            log("nieuwe plaatjescode gevraagd", "gebruiker", gid)
            gelukt(f"{gb['naam'].split()[0]} kiest bij de volgende keer inloggen een nieuwe plaatjescode.")
        elif actie == "overal_uit":
            gebruikers.overal_uitloggen(gid)
            log("overal uitgelogd door beheerder", "gebruiker", gid)
            gelukt(f"{gb['naam']} is overal uitgelogd.")
        return redirect(url_for("beheer.gebruiker", gid=gid))
    return render_template("beheer_gebruiker.html", gb=gb, rolkeuzes=_rolkeuzes(),
                           link_tot=gebruikers.link_geldig_tot(gid), pc=plaatjescode,
                           ouders=plaatjescode.ouders_van(gid),
                           beheerders=[b for b in gebruikers.alle() if b["rol"] == "beheerder" and b["actief"] and b["id"] != gid])


# --- Activiteitenlog en prullenbak ------------------------------------------------------

@bp.get("/activiteit")
def activiteitenlog():
    regels = activiteit.recent(200)
    for r in regels:
        if r["soort"] == "gebruiker" and r["ding_id"]:
            r["link"] = url_for("beheer.gebruiker", gid=r["ding_id"])
        else:
            r["link"] = prullenbak.link(r["soort"], r["ding_id"])
    return render_template("beheer_activiteit.html", regels=regels)


@bp.route("/prullenbak", methods=["GET", "POST"])
def prullenbak_lijst():
    if request.method == "POST":
        soort, ding_id = request.form.get("soort", ""), request.form.get("id", type=int)
        if soort not in prullenbak.SOORTEN or not ding_id:
            abort(400)
        prullenbak.zet_terug(soort, ding_id)
        log("teruggezet uit prullenbak", soort, ding_id)
        gelukt("Teruggezet.")
        return redirect(url_for("beheer.prullenbak_lijst"))
    return render_template("beheer_prullenbak.html", inhoud=prullenbak.inhoud())


# Voorbeeld voor de ranglijst met sorteren in de stijlgids (0.5.0). Inwoners afgerond, alleen om te laten zien.
_SG_KOLOMMEN = {"inwoners": Kolom("Inwoners", "neer", "minste eerst", "meeste eerst"),
                "naam": Kolom("Plaats", "op", "A–Z", "Z–A"),
                "provincie": Kolom("Provincie", "op", "A–Z", "Z–A")}
_SG_PLAATSEN = [("Groningen", "Groningen", 240000), ("Utrecht", "Utrecht", 370000), ("Leeuwarden", "Friesland", 125000),
                ("Amersfoort", "Utrecht", 160000), ("Emmen", "Drenthe", 107000), ("Assen", "Drenthe", 69000),
                ("Middelburg", "Zeeland", 50000), ("Sneek", "Friesland", 34000)]


def _sg_ranglijst():
    s = sortering_uit(request.args, _SG_KOLOMMEN, "inwoners")
    rijen = sorted(_SG_PLAATSEN, key=lambda p: -p[2])
    hoogste = rijen[0][2]
    rijen = [{"rang": i + 1, "naam": p[0], "provincie": p[1], "inwoners": p[2],
              "staaf": max(5, round(p[2] / hoogste * 20) * 5)} for i, p in enumerate(rijen)]   # rang blijft: op inwoners
    sleutel = {"inwoners": lambda r: r["inwoners"], "naam": lambda r: r["naam"].lower(),
               "provincie": lambda r: (r["provincie"].lower(), r["naam"].lower())}[s.kolom]
    return s, sorted(rijen, key=sleutel, reverse=s.neer)


# Voorbeeld voor de periodekeuze (0.6.0): vaste periodes met een kort label voor de telefoon.
_SG_PERIODES = {"7": ("7 dagen", 7, "7 d"), "30": ("30 dagen", 30, "30 d"), "365": ("365 dagen", 365, "365 d"),
                "alles": ("Alles", None)}


@bp.get("/stijlgids")
def stijlgids():
    sg_sortering, sg_rijen = _sg_ranglijst()
    sg_periode = periode_uit(request.args, _SG_PERIODES, "30", eerste_jaar=2015)
    sg_balk = periode_uit(request.args, _SG_PERIODES, "maand", eerste_jaar=2015)    # 0.37.0: standaard deze maand
    return render_template("beheer_stijlgids.html", sg_sortering=sg_sortering, sg_rijen=sg_rijen, sg_periode=sg_periode, sg_balk=sg_balk,
                           sg_staven=_SG_STAVEN, sg_lijnen=_SG_LIJNEN, sg_kal=_sg_kalender(),
                           sg_direct=request.args.get("sg_direct") == "1" if "sg_direct_veld" in request.args else True,
                           sg_momenten=[tijd.nu(), tijd.lees(tijd.over(dagen=-1)), tijd.lees(tijd.over(dagen=-9))],
                           sg_metingen=_sg_metingen(None), sg_velden=_sg_velden(), sg_meer=_sg_meerkeuze_demo())


_SG_SOORTEN = {"dag": "Dag", "week": "Week", "maand": "Maand", "seizoen": "Seizoen", "jaar": "Jaar"}
_SG_NU = {"dag": "Vandaag", "week": "Deze week", "maand": "Deze maand", "seizoen": "Dit seizoen", "jaar": "Dit jaar"}


def _sg_kalender() -> dict:
    """Voorbeeld voor kalender + bladeren (0.12.0): ?sg_kalender=<sleutel>, standaard deze maand. Wisselen van soort
    blijft bij de laatste dag van de periode (of vandaag als die nog loopt); geen pijl naar de toekomst."""
    nu = tijd.nu()
    p = kalender.uit_sleutel(request.args.get("sg_kalender", "")) or kalender.rond("maand", nu)
    anker = min(p.eind, nu) - timedelta(seconds=1)
    volgende = p.volgende()
    huidig = kalender.rond(p.soort, nu)
    return {"p": p, "keuzes": [(kalender.rond(s, anker).sleutel, t) for s, t in _SG_SOORTEN.items()],
            "vorige": p.vorige() if kalender.uit_sleutel(p.vorige().sleutel) else None,
            "volgende": None if volgende.toekomst() else volgende,
            "nu": None if huidig == p else (huidig, _SG_NU[p.soort])}


# Voorbeeld voor de grafiek in de stijlgids (0.10.0): verzonnen bestellingen per maand en per klant.
_SG_MAANDEN = ["2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08",
               "2026-09", "2026-10", "2026-11"]
_SG_STAVEN = grafiek.staven(list(zip(_SG_MAANDEN, [96, 88, 102, 131, 140, 155, 168, 120, 74, 139, 151, 64])),
                            titel="Bestellingen per maand", eenheid="bestellingen",
                            urls=[f"#grafiek-{m}" for m in _SG_MAANDEN])
_SG_LIJNEN = grafiek.lijnen(["2021", "2022", "2023", "2024", "2025", "2026"],
                            [{"naam": "De Korenaar", "waarden": [210, 260, 290, 300, 330, 312]},
                             {"naam": "Het Zoete Huis", "waarden": [None, 40, 95, 120, 118, 140]},
                             {"naam": "Molen De Hoop", "waarden": [180, 150, 160, None, 90, 70]},
                             {"naam": "Bakkerij Ter Borg", "waarden": [400, 420, 380, 390, 410, 430], "uit": True,
                              "url": "#grafiek"}],
                            titel="Bestellingen per jaar per klant", eenheid="bestellingen")


# Voorbeeld voor verversen in de stijlgids (0.30.0): elke 15 seconden een "meting", zonder opslag (uit de klok).
_SG_STAP = 15


def _sg_metingen(na: int | None) -> list[dict]:
    zone = tijd.nu().tzinfo
    nu = int(tijd.nu().timestamp()) // _SG_STAP * _SG_STAP
    van = nu - 2 * _SG_STAP if na is None else max(na + _SG_STAP, nu - 10 * _SG_STAP)
    return [{"ts": t, "tijd": datetime.fromtimestamp(t, zone).strftime("%H:%M:%S"), "waarde": 18 + (t // _SG_STAP) % 7}
            for t in range(nu, van - 1, -_SG_STAP)]


@bp.get("/stijlgids/vers")
def stijlgids_vers():
    """Fragment voor het voorbeeld Verversen: de metingen ná ?na=."""
    return vers.fragment(render_template("_sg_vers.html", metingen=_sg_metingen(vers.na())))


# Voorbeelddata voor de zoekbalk en de kiezer met zoekbron in de stijlgids (0.4.0).
_PLAATSEN = {
    "Groningen": ["Groningen", "Delfzijl", "Veendam", "Winschoten", "Stadskanaal"],
    "Friesland": ["Leeuwarden", "Sneek", "Heerenveen", "Drachten", "Harlingen", "Franeker"],
    "Drenthe": ["Assen", "Emmen", "Hoogeveen", "Meppel", "Coevorden"],
    "Utrecht": ["Utrecht", "Amersfoort", "Zeist", "Nieuwegein", "Veenendaal"],
    "Zeeland": ["Middelburg", "Vlissingen", "Goes", "Terneuzen", "Zierikzee"],
}


@bp.get("/stijlgids/zoek.json")
def stijlgids_zoek():
    """?q=… → plaatsen en provincies. voor=kop: [{tekst, url, meta, soort}]; anders voor de kiezer:
    [{waarde, tekst, meta}], beperkt tot de gekozen ?provincie= (zoals een filtervolgorde)."""
    q = request.args.get("q", "").strip().lower()
    if not q:
        return jsonify([])
    gekozen = [p for p in request.args.getlist("provincie") if p in _PLAATSEN]
    if request.args.get("voor") == "kop":
        uit = [{"tekst": p, "url": url_for("beheer.stijlgids", provincie=p) + "#zoeken", "meta": f"{len(s)} plaatsen",
                "soort": "Provincies"} for p, s in _PLAATSEN.items() if q in p.lower()]
        uit += [{"tekst": s, "url": url_for("beheer.stijlgids", plaats=s) + "#zoeken", "meta": p, "soort": "Plaatsen"}
                for p, steden in _PLAATSEN.items() for s in steden if q in s.lower()]
        return jsonify(uit[:10])
    uit = [{"waarde": s, "tekst": s, "meta": p} for p, steden in _PLAATSEN.items() if not gekozen or p in gekozen
           for s in steden if q in s.lower()]
    uit.sort(key=lambda r: (not r["tekst"].lower().startswith(q), r["tekst"]))   # begint ermee: eerst
    return jsonify(uit[:10])



# --- Voorbeeld voor bewerkveld en meerkeuze in de stijlgids (0.34.0): opslaan in de sessie, niets in de database. ---

_SG_VOORSTEL = {"titel": "Hamnet", "plot": "Het krachtige verhaal van liefde en verlies dat het ontstaan inspireerde van "
                "een van Shakespeares bekendste werken.", "duur": "125", "premiere": "2025-11-27", "soort": "film",
                "genres": ["Genre: Drama", "Bron: Ware feiten", "Thema: Rouw"]}
_SG_SOORTEN_VELD = [("film", "Film"), ("docu", "Documentaire"), ("live", "Live")]
_SG_GENRES = [("Genre: Drama", "Drama", "", "TMDb", "Genre"), ("Genre: Romantiek", "Romantiek", "", "TMDb", "Genre"),
              ("Genre: Historisch", "Historisch", "", "", "Genre"), ("Genre: Thriller", "Thriller", "", "", "Genre"),
              ("Thema: Rouw", "Rouw", "", "trefwoord grief", "Thema"),
              ("Thema: Familierelaties", "Familierelaties", "markering", "door jou uitgevinkt", "Thema"),
              ("Thema: Bovennatuurlijk", "Bovennatuurlijk", "", "", "Thema"),
              ("Bron: Ware feiten", "Ware feiten", "", "trefwoord based on true story", "Bron"),
              ("Bron: Boekverfilming", "Boekverfilming", "", "", "Bron")]


def _sg_waarden() -> dict:
    return {**_SG_VOORSTEL, **session.get("sg_bewerk", {})}


def _sg_veld(sleutel: str) -> dict:
    """De argumenten voor bewerkveld(...) van één voorbeeldveld."""
    w = _sg_waarden()
    aangepast = sleutel in session.get("sg_bewerk", {})
    basis = {"id": f"sg-{sleutel}", "waarde": w[sleutel], "actie": url_for("beheer.stijlgids_bewerk", veld=sleutel),
             "aangepast": aangepast, "terug_actie": url_for("beheer.stijlgids_bewerk_terug", veld=sleutel)}
    if sleutel == "titel":
        return {**basis, "label": "Titel", "herkomst": "TMDb", "voorstel": _SG_VOORSTEL["titel"]}
    if sleutel == "plot":
        return {**basis, "label": "Plot", "soort": "tekstvak", "herkomst": "Claude · 136 tekens"}
    if sleutel == "duur":
        return {**basis, "label": "Speelduur (min)", "soort": "getal", "voorstel": _SG_VOORSTEL["duur"]}
    if sleutel == "premiere":
        return {**basis, "label": "Première", "soort": "datum", "hint": "Als JJJJ-MM-DD.", "voorstel": _SG_VOORSTEL["premiere"]}
    if sleutel == "soort":
        return {**basis, "label": "Soort", "soort": "keuze", "opties": _SG_SOORTEN_VELD, "herkomst": "voorstel: TMDb-genre Drama",
                "voorstel": dict(_SG_SOORTEN_VELD)[_SG_VOORSTEL["soort"]]}
    if sleutel == "genres":
        tekst = dict((o[0], o[1]) for o in _SG_GENRES)
        return {**basis, "label": "Genres", "tonen": ", ".join(tekst.get(g, g) for g in w["genres"]),
                "invoer": Markup(macro_html("meerkeuze", "waarde", "Genres", _SG_GENRES, w["genres"], vrij=True,
                                            id="sg-genres-keuze"))}
    abort(404)


def _sg_velden() -> dict:
    return {k: _sg_veld(k) for k in _SG_VOORSTEL}


def _sg_meerkeuze_demo() -> dict:
    return {"landen": request.args.getlist("land"), "genres": [g for g in request.args.getlist("genre") if g]}


@bp.post("/stijlgids/bewerk/<veld>")
def stijlgids_bewerk(veld):
    if veld not in _SG_VOORSTEL:
        abort(404)
    if veld == "genres":
        nieuw = [g.strip() for g in request.form.getlist("waarde") if g.strip()]
    else:
        nieuw = request.form.get("waarde", "").strip()
        if veld == "titel" and not nieuw:
            raise Fout("Een titel mag niet leeg zijn.")
        if veld == "duur" and not (nieuw.isdigit() and 1 <= int(nieuw) <= 1000):
            raise Fout("Speelduur: een aantal minuten, bijvoorbeeld 125.")
        if veld == "premiere":
            try:
                datetime.strptime(nieuw, "%Y-%m-%d")
            except ValueError:
                raise Fout("Première: schrijf de datum als JJJJ-MM-DD, bijvoorbeeld 2025-11-27.") from None
        if veld == "soort" and nieuw not in dict(_SG_SOORTEN_VELD):
            raise Fout("Kies film, documentaire of live.")
    bewaard = dict(session.get("sg_bewerk", {}))
    if nieuw == _SG_VOORSTEL[veld]:
        bewaard.pop(veld, None)
    else:
        bewaard[veld] = nieuw
    session["sg_bewerk"] = bewaard
    return _sg_antwoord(veld)


@bp.post("/stijlgids/bewerk/<veld>/terug")
def stijlgids_bewerk_terug(veld):
    if veld not in _SG_VOORSTEL:
        abort(404)
    bewaard = dict(session.get("sg_bewerk", {}))
    bewaard.pop(veld, None)
    session["sg_bewerk"] = bewaard
    return _sg_antwoord(veld)


def _sg_antwoord(veld: str):
    """Het nieuwe veld, en (voorbeeld van 'bijwerken') de samenvatting boven de velden."""
    w = _sg_waarden()
    kop = Markup('<p class="gedempt" id="sg-bewerk-kop">Nu: <strong>{}</strong> ({}), {} min</p>').format(
        w["titel"], dict(_SG_SOORTEN_VELD)[w["soort"]], w["duur"])
    return bewerkt(macro_html("bewerkveld", **_sg_veld(veld)), anker=f"sg-{veld}", bijwerken={"#sg-bewerk-kop": str(kop)})
