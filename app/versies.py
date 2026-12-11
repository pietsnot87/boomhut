"""Versiegeschiedenis van teksten (vinkje D3). Uit Skapp en Heerd: elke wijziging bewaart eerst de oude inhoud.

Gebruik in een route, vóór de UPDATE:
    versies.bewaar("voorbeeld", vid, {"titel": oud["titel"], "notitie": oud["notitie"]})
Staat het vinkje uit, dan doet bewaar() niets.
"""
import json

from flask import current_app, g

from . import tijd
from .db import db


def aan() -> bool:
    return bool(current_app.config["VINKJES"].get("versies"))


def bewaar(soort: str, ding_id: int, inhoud: dict) -> None:
    if not aan():
        return
    laatste = db().execute("SELECT inhoud FROM versies WHERE soort = ? AND ding_id = ? ORDER BY id DESC LIMIT 1",
                           (soort, ding_id)).fetchone()
    tekst = json.dumps(inhoud, ensure_ascii=False, sort_keys=True)
    if laatste and laatste["inhoud"] == tekst:
        return                                   # niets veranderd sinds de vorige versie
    ik = g.get("ik")
    db().execute("INSERT INTO versies (soort, ding_id, inhoud, wanneer, door) VALUES (?, ?, ?, ?, ?)",
                 (soort, ding_id, tekst, tijd.nu_tekst(), ik["id"] if ik else None))


def lijst(soort: str, ding_id: int) -> list[dict]:
    if not aan():
        return []
    rijen = db().execute("SELECT v.*, gb.naam AS wie FROM versies v LEFT JOIN gebruikers gb ON gb.id = v.door "
                         "WHERE v.soort = ? AND v.ding_id = ? ORDER BY v.id DESC", (soort, ding_id)).fetchall()
    return [{**dict(r), "inhoud": json.loads(r["inhoud"])} for r in rijen]


def haal(soort: str, ding_id: int, versie_id: int) -> dict | None:
    r = db().execute("SELECT inhoud FROM versies WHERE id = ? AND soort = ? AND ding_id = ?",
                     (versie_id, soort, ding_id)).fetchone()
    return json.loads(r["inhoud"]) if r else None
