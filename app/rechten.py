"""Wie is er ingelogd, en mag hij dit? (G4, G7, G8)

- De sessie bewaart het gebruikers-id en de sessieversie. Klopt de versie niet meer (nieuw wachtwoord,
  blokkade, overal uitloggen), dan ben je uitgelogd. Er staat nooit iets van de wachtwoordhash in de cookie.
- Alles vraagt om inloggen, behalve de pagina's in OPEN.
- Geen rechten = 404 (niet 403): wie het niet mag zien, hoeft ook niet te weten dat het bestaat.
"""
from functools import wraps

from flask import abort, g, redirect, request, session, url_for

from . import gebruikers, tijd
from .gebruikers import heeft_rol

# Endpoints die je zonder inloggen mag zien.
OPEN = {"static", "auth.inloggen", "auth.welkom", "auth.uitloggen", "weergave.zet",
        "systeem.gezond", "systeem.manifest", "systeem.service_worker", "systeem.offline",
        # Inloggen met plaatjes (0.39.0): de stappen vóór je ingelogd bent.
        "plaatjes.tik", "plaatjes.kies", "plaatjes.wacht", "plaatjes.stand"}


def start_sessie(gebruiker) -> None:
    session.clear()
    session.permanent = True                      # een jaar ingelogd blijven (G8)
    session["gid"] = gebruiker["id"]
    session["versie"] = gebruiker["sessie_versie"]


def stop_sessie() -> None:
    session.clear()


def laad_gebruiker() -> None:
    g.ik = None
    gid = session.get("gid")
    if not gid:
        return
    gb = gebruikers.op_id(gid)
    if gb is None or not gb["actief"] or gb["sessie_versie"] != session.get("versie"):
        session.clear()
        return
    # Met een plaatjescode ben je één dag ingelogd (0.39.0): elke nieuwe dag opnieuw je plaatjes.
    if gb["inlogsoort"] == "plaatjes" and session.get("dag") != tijd.vandaag():
        session.clear()
        return
    g.ik = gb


def inloggen_vereist():
    if g.get("ik") or request.endpoint in OPEN or request.endpoint is None:
        return None
    volgende = request.full_path if request.method == "GET" else None
    return redirect(url_for("auth.inloggen", volgende=volgende.rstrip("?") if volgende else None))


def rol_vereist(minimaal: str):
    def decorator(f):
        @wraps(f)
        def binnen(*args, **kwargs):
            if not heeft_rol(g.get("ik"), minimaal):
                abort(404)
            return f(*args, **kwargs)
        return binnen
    return decorator


def veilig_doel(doel: str | None) -> str:
    """Alleen terug naar een pad binnen de eigen app (geen open redirect)."""
    if doel and doel.startswith("/") and not doel.startswith("//") and "\\" not in doel:
        return doel
    return url_for("main.start")
