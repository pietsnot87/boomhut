"""Database: SQLite in WAL-modus, migraties en instellingen. (Mechanisme overgenomen uit Heerd.)

De database staat in data/ op een lokale schijf: nooit op NFS, nooit via SMB beschrijven.
"""
import os
import sqlite3

from flask import current_app, g

from . import tijd
from .migraties import MIGRATIES, ZONDER_FK


def pad() -> str:
    return current_app.config["DATABASE"]


def verbind(db_pad: str) -> sqlite3.Connection:
    con = sqlite3.connect(db_pad, timeout=15, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA busy_timeout = 15000")
    return con


def db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = verbind(pad())
    return g.db


def sluit(_exc=None):
    con = g.pop("db", None)
    if con is not None:
        con.close()


def migreer(db_pad: str) -> list[str]:
    """Voert ontbrekende migraties uit, elk in een eigen transactie. Geeft de namen terug die nu gedraaid zijn.
    Veilig bij twee gunicorn-workers tegelijk: BEGIN IMMEDIATE + controle binnen de transactie."""
    os.makedirs(os.path.dirname(db_pad) or ".", exist_ok=True)
    con = verbind(db_pad)
    gedaan = []
    try:
        con.execute("PRAGMA journal_mode = WAL")
        con.execute("CREATE TABLE IF NOT EXISTS instellingen (sleutel TEXT PRIMARY KEY, waarde TEXT)")
        for naam, sql in MIGRATIES:
            sleutel = f"migratie:{naam}"
            if naam in ZONDER_FK:
                con.execute("PRAGMA foreign_keys = OFF")
            con.execute("BEGIN IMMEDIATE")
            try:
                if con.execute("SELECT 1 FROM instellingen WHERE sleutel = ?", (sleutel,)).fetchone():
                    con.execute("COMMIT")
                    continue
                for stmt in _splits(sql):
                    con.execute(stmt)
                con.execute("INSERT OR IGNORE INTO instellingen (sleutel, waarde) VALUES (?, ?)",
                            (sleutel, tijd.nu_tekst()))
                con.execute("COMMIT")
                gedaan.append(naam)
            except Exception:
                con.execute("ROLLBACK")
                raise
            finally:
                if naam in ZONDER_FK:
                    con.execute("PRAGMA foreign_keys = ON")
            if naam in ZONDER_FK and naam in gedaan:
                fout = con.execute("PRAGMA foreign_key_check").fetchall()
                if fout:
                    raise RuntimeError(f"Migratie {naam}: koppelingen kloppen niet meer: {fout[:5]}")
    finally:
        con.close()
    return gedaan


def _splits(sql: str) -> list[str]:
    """Splitst een migratie in losse statements (executescript commit zelf, dat willen we niet)."""
    stukken, huidig = [], []
    for regel in sql.splitlines():
        if regel.strip().startswith("--"):
            continue
        huidig.append(regel)
        if regel.rstrip().endswith(";"):
            stuk = "\n".join(huidig).strip()
            if sqlite3.complete_statement(stuk):
                stukken.append(stuk)
                huidig = []
    rest = "\n".join(huidig).strip()
    if rest:
        stukken.append(rest)
    return stukken


# --- Instellingen (sleutel, waarde) ----------------------------------------------
# Alles wat een beheerder kan aanpassen, staat hier; niets hard in templates.

def instelling(sleutel: str, standaard: str | None = None) -> str | None:
    rij = db().execute("SELECT waarde FROM instellingen WHERE sleutel = ?", (sleutel,)).fetchone()
    return rij["waarde"] if rij else standaard


def zet_instelling(sleutel: str, waarde: str) -> None:
    db().execute("INSERT INTO instellingen (sleutel, waarde) VALUES (?, ?) "
                 "ON CONFLICT(sleutel) DO UPDATE SET waarde = excluded.waarde", (sleutel, waarde))
