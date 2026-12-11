"""Activiteitenlog (V1): wie deed wat en wanneer. Alleen zichtbaar voor beheerders.

Regel: loggen mag een actie nooit laten mislukken. Gaat er iets mis bij het schrijven, dan gaat de actie gewoon door.
"""
import json
import logging

from flask import g

from . import tijd
from .db import db

logger = logging.getLogger(__name__)


def log(actie: str, soort: str | None = None, ding_id: int | None = None, gebruiker_id: int | None = None,
        **details) -> None:
    """log('voorbeeld verwijderd', 'voorbeeld', 12, titel='Eerste')"""
    try:
        if gebruiker_id is None:
            ik = g.get("ik")
            gebruiker_id = ik["id"] if ik else None
        db().execute("INSERT INTO activiteit (wanneer, gebruiker_id, actie, soort, ding_id, details) "
                     "VALUES (?, ?, ?, ?, ?, ?)",
                     (tijd.nu_tekst(), gebruiker_id, actie, soort, ding_id,
                      json.dumps(details, ensure_ascii=False) if details else ""))
    except Exception:  # noqa: BLE001 — bewust: loggen mag nooit iets breken
        logger.exception("Activiteit loggen mislukt: %s", actie)


def recent(aantal: int = 200):
    rijen = db().execute(
        "SELECT a.*, gb.naam AS wie FROM activiteit a LEFT JOIN gebruikers gb ON gb.id = a.gebruiker_id "
        "ORDER BY a.wanneer DESC, a.id DESC LIMIT ?", (aantal,)).fetchall()
    uit = []
    for r in rijen:
        d = dict(r)
        try:
            d["details"] = json.loads(r["details"]) if r["details"] else {}
        except ValueError:
            d["details"] = {}
        uit.append(d)
    return uit
