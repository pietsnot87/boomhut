"""Taken: lopen de vaste klussen van de app nog? (0.17.0)

Een taak is alles wat vanzelf moet gebeuren: de dagkopie, een nachtjob, een cron van een andere container die data
aanlevert. De app meldt per taak hoe hij kan zien wanneer die voor het laatst liep; de basis zet ze in Beheer
(blok Taken) en laat beheerders op de startpagina een melding zien als er een te laat is of fout ging.

    taken.registreer(app, "backup", "Dagkopie", rood_na_uur=36, laatst=lambda: ..., uitleg="...")

laatst: functie zonder argumenten die een datetime (of ISO-tekst, of unix-tijd) teruggeeft, of None als hij nog nooit
liep. fout (optioneel): functie die een foutmelding teruggeeft als de laatste keer mislukte, anders None.
Gaat zo'n functie zelf mis, dan staat de taak op "Kon niet nagaan" (ook rood). De stand wordt per proces een minuut
onthouden, zodat de startpagina er niet trager van wordt.
"""
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from flask import current_app

from . import tijd

ONTHOUD_SECONDEN = 60


@dataclass
class Taak:
    sleutel: str
    naam: str
    rood_na_uur: float
    laatst: Callable
    uitleg: str = ""
    fout: Callable | None = None


def registreer(app, sleutel: str, naam: str, rood_na_uur: float, laatst: Callable, uitleg: str = "",
               fout: Callable | None = None) -> None:
    app.extensions.setdefault("taken", {})[sleutel] = Taak(sleutel, naam, rood_na_uur, laatst, uitleg, fout)
    app.extensions.pop("taken_stand", None)


def _als_tijd(w) -> datetime | None:
    if w is None or w == "":
        return None
    if isinstance(w, (int, float)):
        return datetime.fromtimestamp(w, tijd.ZONE)
    if isinstance(w, str):
        return tijd.lees(w)
    return w if w.tzinfo else w.replace(tzinfo=tijd.ZONE)


def geleden(d: datetime) -> str:
    """'net', '12 minuten geleden', '5 uur geleden', 'gisteren 04:45', '3 dagen geleden'."""
    sec = (tijd.nu() - d).total_seconds()
    if sec < 90:
        return "net"
    if sec < 3600:
        return f"{round(sec / 60)} minuten geleden"
    dagen = (tijd.nu().date() - d.date()).days
    if dagen == 0:
        return f"vandaag {d:%H:%M}"
    if dagen == 1:
        return f"gisteren {d:%H:%M}"
    return f"{dagen} dagen geleden"


def _bekijk(t: Taak) -> dict:
    uit = {"sleutel": t.sleutel, "naam": t.naam, "uitleg": t.uitleg, "laatst": None, "status": "goed", "tekst": ""}
    try:
        laatst = _als_tijd(t.laatst())
        fout = t.fout() if t.fout else None
    except Exception as e:  # noqa: BLE001 — een kapotte controle mag de pagina niet breken
        uit.update(status="fout", tekst=f"Kon niet nagaan: {e}")
        return uit
    uit["laatst"] = laatst
    if fout:
        uit.update(status="fout", tekst=str(fout))
    elif laatst is None:
        uit.update(status="nooit", tekst="Nog nooit gelopen")
    elif (tijd.nu() - laatst).total_seconds() > t.rood_na_uur * 3600:
        uit.update(status="te-laat", tekst=f"Te laat: laatst {geleden(laatst)}")
    else:
        uit["tekst"] = f"Laatst {geleden(laatst)}"
    return uit


def stand(app=None, vers: bool = False) -> list[dict]:
    """Alle taken met status goed / te-laat / fout / nooit, in de volgorde van registreren."""
    app = app or current_app
    bewaard = app.extensions.get("taken_stand")
    if bewaard and not vers and time.monotonic() - bewaard[0] < ONTHOUD_SECONDEN:
        return bewaard[1]
    rijen = [_bekijk(t) for t in app.extensions.get("taken", {}).values()]
    app.extensions["taken_stand"] = (time.monotonic(), rijen)
    return rijen


def rood(app=None) -> list[dict]:
    """De taken die aandacht nodig hebben."""
    return [r for r in stand(app) if r["status"] != "goed"]
