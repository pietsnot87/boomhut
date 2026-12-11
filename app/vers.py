"""Vanzelf verversen (0.30.0, uit Scrobble Road H14): een stuk van de pagina dat app.js elke minuut opnieuw ophaalt.

Afspraak: de route van zo'n fragment eindigt op /vers (sw.js slaat hem dan nooit op) en geeft fragment(html) terug.
Het fragment is één element (bijv. <ul class="lijst">) met de regels erin; elke regel heeft data-sleutel, en bij
aanvullen ook data-ts (unix-tijd). Zie de stijlgids, onderdeel "Verversen"."""
from flask import make_response, request


def fragment(html: str):
    """Antwoord voor een verversfragment: nooit uit een cache (no-store; de basis laat dat staan sinds 0.29.2)."""
    r = make_response(html)
    r.headers["Cache-Control"] = "no-store"
    return r


def na() -> int | None:
    """?na=<unix-tijd> die app.js meestuurt bij aanvullen: de nieuwste regel die al in beeld staat."""
    try:
        return int(request.args.get("na", ""))
    except ValueError:
        return None
