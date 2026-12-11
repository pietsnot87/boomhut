"""Eén prullenbak voor alles (D2): zacht verwijderen en terugzetten.

Elk onderdeel dat je kunt verwijderen, krijgt in zijn tabel de kolommen `verwijderd` en `verwijderd_door`
(zie migratie 004) en een regel in SOORTEN. Lijsten tonen alleen rijen met `verwijderd IS NULL`.
"""
from flask import url_for

from . import tijd
from .db import db

# soort -> (tabel, kolom met de titel, endpoint van de detailpagina, naam van de id in die route, naam voor mensen)
SOORTEN: dict[str, tuple[str, str, str, str, str]] = {
    # Boomhut: nog leeg; het prikbord (stap 3) komt hier als eerste bij.
}


def _tabel(soort: str):
    if soort not in SOORTEN:
        raise KeyError(soort)
    return SOORTEN[soort]


def verwijder(soort: str, ding_id: int, door: int | None) -> None:
    tabel = _tabel(soort)[0]
    db().execute(f"UPDATE {tabel} SET verwijderd = ?, verwijderd_door = ? WHERE id = ? AND verwijderd IS NULL",
                 (tijd.nu_tekst(), door, ding_id))


def zet_terug(soort: str, ding_id: int) -> None:
    tabel = _tabel(soort)[0]
    db().execute(f"UPDATE {tabel} SET verwijderd = NULL, verwijderd_door = NULL WHERE id = ?", (ding_id,))


def inhoud():
    """Alles in de prullenbak, nieuwste eerst."""
    uit = []
    for soort, (tabel, titel, _endpoint, _param, mens) in SOORTEN.items():
        for r in db().execute(f"SELECT t.id, t.{titel} AS titel, t.verwijderd, gb.naam AS door FROM {tabel} t "
                              f"LEFT JOIN gebruikers gb ON gb.id = t.verwijderd_door WHERE t.verwijderd IS NOT NULL"):
            uit.append({"soort": soort, "soort_naam": mens, **dict(r)})
    return sorted(uit, key=lambda x: x["verwijderd"], reverse=True)


def link(soort: str | None, ding_id: int | None) -> str | None:
    """Link naar het ding, voor het activiteitenlog. None als het niet bestaat of in de prullenbak ligt."""
    if not soort or soort not in SOORTEN or not ding_id:
        return None
    tabel, _titel, endpoint, param, _mens = SOORTEN[soort]
    if db().execute(f"SELECT 1 FROM {tabel} WHERE id = ? AND verwijderd IS NULL", (ding_id,)).fetchone() is None:
        return None
    return url_for(endpoint, **{param: ding_id})
