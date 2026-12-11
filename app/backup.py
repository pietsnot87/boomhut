"""Dagkopie van de database (B1).

De app maakt zelf één keer per dag een kopie in data/backups/<technische naam>-JJJJ-MM-DD.db, met de
backup-API van SQLite (een betrouwbaar moment, ook terwijl de app draait). Kopieën ouder dan BACKUP_DAGEN
worden opgeruimd. Daarnaast hoort de hele app-map in een backup BUITEN de host (Hyper Backup / rsync):
deze dagkopie beschermt tegen fouten, niet tegen een kapotte schijf.

Gemaakt bij het eerste verzoek van de dag (geen cron nodig), of met: python -m app.beheer backup
"""
import os
import re
import sqlite3
import threading
from datetime import date, timedelta

from flask import current_app

from . import config, tijd

_slot = threading.Lock()
_laatst_gecontroleerd: dict[str, str] = {}   # per database: datum waarop al gecontroleerd is


def map_(app=None) -> str:
    app = app or current_app
    return os.path.join(app.config["DATA"], "backups")


def maak(app=None, forceer: bool = False) -> str | None:
    """Maakt de kopie van vandaag als die er nog niet is. Geeft het pad terug, of None als hij er al was."""
    app = app or current_app
    vandaag = tijd.vandaag()
    doel_map = map_(app)
    doel = os.path.join(doel_map, f"{config.TECHNISCHE_NAAM}-{vandaag}.db")
    if os.path.exists(doel) and not forceer:
        return None
    os.makedirs(doel_map, exist_ok=True)
    tijdelijk = doel + ".bezig"
    bron = sqlite3.connect(app.config["DATABASE"])
    try:
        kopie = sqlite3.connect(tijdelijk)
        with kopie:
            bron.backup(kopie)
        kopie.close()
    finally:
        bron.close()
    os.replace(tijdelijk, doel)        # pas als de kopie compleet is, krijgt hij zijn echte naam
    opruimen(app)
    return doel


def opruimen(app=None) -> list[str]:
    app = app or current_app
    grens = date.fromisoformat(tijd.vandaag()) - timedelta(days=config.BACKUP_DAGEN)
    weg = []
    patroon = re.compile(rf"^{re.escape(config.TECHNISCHE_NAAM)}-(\d{{4}}-\d{{2}}-\d{{2}})\.db$")
    for naam in os.listdir(map_(app)):
        m = patroon.match(naam)
        if m and date.fromisoformat(m.group(1)) < grens:
            os.remove(os.path.join(map_(app), naam))
            weg.append(naam)
    return weg


def lijst(app=None) -> list[dict]:
    app = app or current_app
    if not os.path.isdir(map_(app)):
        return []
    uit = []
    for naam in sorted(os.listdir(map_(app)), reverse=True):
        if naam.endswith(".db"):
            pad = os.path.join(map_(app), naam)
            uit.append({"naam": naam, "grootte": os.path.getsize(pad)})
    return uit


def laatste(app=None):
    """Wanneer de nieuwste kopie gemaakt is (unix-tijd), of None (voor Taken)."""
    kopieen = lijst(app)
    return os.path.getmtime(os.path.join(map_(app or current_app), kopieen[0]["naam"])) if kopieen else None


def dagelijks() -> None:
    """before_request: hooguit één keer per dag per proces echt kijken. Een mislukte backup breekt de app niet."""
    sleutel = current_app.config["DATABASE"]
    vandaag = tijd.vandaag()
    if _laatst_gecontroleerd.get(sleutel) == vandaag:
        return
    with _slot:
        if _laatst_gecontroleerd.get(sleutel) == vandaag:
            return
        try:
            maak()
        except Exception:  # noqa: BLE001
            current_app.logger.exception("Dagkopie maken mislukt")
        _laatst_gecontroleerd[sleutel] = vandaag
