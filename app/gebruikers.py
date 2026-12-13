"""Gebruikers, rollen en uitnodigingslinks (besluiten G1–G8).

- Geen e-mail: een beheerder maakt een account met naam en rol en deelt zelf een link (WhatsApp).
- De link zet het wachtwoord. Dezelfde soort link dient om een wachtwoord te herstellen.
- In de database staat alleen een sha256-hash van de link, 7 dagen geldig, één per persoon.
- Accounts worden nooit verwijderd, alleen geblokkeerd. De laatste actieve beheerder kan niet weg.
- Nieuw wachtwoord, blokkade of "overal uitloggen" verhoogt de sessieversie: alle sessies vervallen.
(Model uit Skapp, sessieversie uit Nightbites, rangorde en rem-getallen uit Heerd.)
"""
import hashlib
import re
import secrets

from werkzeug.security import check_password_hash, generate_password_hash

from . import tijd
from .db import db
from .meldingen import Fout

# Rangorde, van laag naar hoog (G7). Een app voegt hier rollen toe, bijv. ("gast", "lid", "beheerder").
# Boomhut: kind < volwassene < ouder. De technische namen 'lid' en 'beheerder' blijven, omdat de basis daarop
# controleert (heeft_rol(ik, 'beheerder')); mensen zien Volwassene en Ouder.
ROLLEN = ("kind", "lid", "beheerder")
ROL_NAAM = {"kind": "Kind", "lid": "Volwassene", "beheerder": "Ouder"}
LINK_DAGEN = 7
MIN_WACHTWOORD = 8
POGING_MAX_NAAM = 10
POGING_MAX_ADRES = 30
POGING_VENSTER_MIN = 15


def heeft_rol(gebruiker, minimaal: str) -> bool:
    """heeft_rol(ik, 'beheerder'): mag deze gebruiker dit? Onbekende rol telt als geen rechten."""
    if not gebruiker or gebruiker["rol"] not in ROLLEN:
        return False
    return ROLLEN.index(gebruiker["rol"]) >= ROLLEN.index(minimaal)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _schone_naam(naam: str) -> str:
    naam = " ".join((naam or "").split())
    if not naam:
        raise Fout("Vul een naam in.")
    if len(naam) > 80:
        raise Fout("Die naam is te lang.")
    return naam


def inlognaam_voorstel(naam: str) -> str:
    """'Henk de Haan' -> 'henk.dehaan'. Alleen een voorstel; de beheerder mag het aanpassen."""
    delen = re.sub(r"[^a-z ]", "", (naam or "").lower().replace("é", "e").replace("ë", "e")).split()
    if not delen:
        return ""
    return delen[0] + ("." + "".join(delen[1:]) if len(delen) > 1 else "")


def _schone_inlognaam(inlognaam: str) -> str:
    inlognaam = (inlognaam or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{1,39}", inlognaam):
        raise Fout("Een inlognaam bestaat uit 2 tot 40 kleine letters, cijfers, punten of streepjes.")
    return inlognaam


# Vinkje gedeelde login: één account met deze inlognaam; op de inlogpagina vul je alleen het wachtwoord in.
GEDEELD = "gedeeld"


# --- Opzoeken -----------------------------------------------------------------------

def op_id(gid: int):
    return db().execute("SELECT * FROM gebruikers WHERE id = ?", (gid,)).fetchone()


def op_inlognaam(inlognaam: str):
    return db().execute("SELECT * FROM gebruikers WHERE inlognaam = ?", ((inlognaam or "").strip(),)).fetchone()


def alle():
    return db().execute("SELECT * FROM gebruikers ORDER BY actief DESC, naam COLLATE NOCASE").fetchall()


def aantal() -> int:
    return db().execute("SELECT COUNT(*) FROM gebruikers").fetchone()[0]


def _actieve_beheerders(behalve: int | None = None) -> int:
    hoog = ROLLEN[ROLLEN.index("beheerder"):]
    vraag = f"SELECT COUNT(*) FROM gebruikers WHERE actief = 1 AND rol IN ({','.join('?' * len(hoog))})"
    rijen = list(hoog)
    if behalve is not None:
        vraag += " AND id != ?"
        rijen.append(behalve)
    return db().execute(vraag, rijen).fetchone()[0]


# --- Accounts en links ------------------------------------------------------------------

def maak(naam: str, inlognaam: str, rol: str = "lid") -> tuple[int, str]:
    """Nieuw account zonder wachtwoord. Geeft (gebruiker_id, link-token)."""
    naam = _schone_naam(naam)
    inlognaam = _schone_inlognaam(inlognaam)
    if rol not in ROLLEN:
        raise Fout("Onbekende rol.")
    if op_inlognaam(inlognaam):
        raise Fout(f"De inlognaam {inlognaam} is al in gebruik.")
    laatste_nieuws = db().execute("SELECT COALESCE(MAX(id), 0) FROM nieuws").fetchone()[0]
    cur = db().execute("INSERT INTO gebruikers (naam, inlognaam, rol, aangemaakt, nieuws_gezien) VALUES (?, ?, ?, ?, ?)",
                       (naam, inlognaam, rol, tijd.nu_tekst(), str(laatste_nieuws)))
    return cur.lastrowid, nieuwe_link(cur.lastrowid)


def nieuwe_link(gid: int) -> str:
    """Maakt een nieuwe uitnodigings- of herstellink; een oude link van deze persoon vervalt."""
    token = secrets.token_urlsafe(24)
    db().execute("INSERT INTO links (token_hash, gebruiker_id, verloopt) VALUES (?, ?, ?) "
                 "ON CONFLICT(gebruiker_id) DO UPDATE SET token_hash = excluded.token_hash, verloopt = excluded.verloopt",
                 (_hash(token), gid, tijd.over(dagen=LINK_DAGEN)))
    return token


def link_geldig_tot(gid: int) -> str | None:
    rij = db().execute("SELECT verloopt FROM links WHERE gebruiker_id = ? AND verloopt > ?",
                       (gid, tijd.nu_tekst())).fetchone()
    return rij["verloopt"] if rij else None


def bij_link(token: str):
    """De gebruiker bij een geldige link, of None (verlopen, gebruikt, ingetrokken of geblokkeerd)."""
    return db().execute("SELECT g.* FROM links l JOIN gebruikers g ON g.id = l.gebruiker_id "
                        "WHERE l.token_hash = ? AND l.verloopt > ? AND g.actief = 1",
                        (_hash(token or ""), tijd.nu_tekst())).fetchone()


def _controleer_wachtwoord(w1: str, w2: str) -> None:
    if len(w1 or "") < MIN_WACHTWOORD:
        raise Fout(f"Kies een wachtwoord van minstens {MIN_WACHTWOORD} tekens.")
    if w1 != w2:
        raise Fout("De twee wachtwoorden zijn niet hetzelfde.")


def zet_wachtwoord_via_link(token: str, w1: str, w2: str):
    gebruiker = bij_link(token)
    if gebruiker is None:
        raise Fout("Deze link werkt niet meer. Vraag een beheerder om een nieuwe.")
    _controleer_wachtwoord(w1, w2)
    db().execute("UPDATE gebruikers SET wachtwoord_hash = ?, sessie_versie = sessie_versie + 1 WHERE id = ?",
                 (generate_password_hash(w1), gebruiker["id"]))
    db().execute("DELETE FROM links WHERE gebruiker_id = ?", (gebruiker["id"],))
    return op_id(gebruiker["id"])


def wijzig_wachtwoord(gid: int, huidig: str, w1: str, w2: str):
    gebruiker = op_id(gid)
    if gebruiker is None or not check_password_hash(gebruiker["wachtwoord_hash"] or "", huidig or ""):
        raise Fout("Je huidige wachtwoord klopt niet.")
    _controleer_wachtwoord(w1, w2)
    db().execute("UPDATE gebruikers SET wachtwoord_hash = ?, sessie_versie = sessie_versie + 1 WHERE id = ?",
                 (generate_password_hash(w1), gid))
    return op_id(gid)


def overal_uitloggen(gid: int) -> None:
    db().execute("UPDATE gebruikers SET sessie_versie = sessie_versie + 1 WHERE id = ?", (gid,))


def zet_rol(gid: int, rol: str) -> None:
    if rol not in ROLLEN:
        raise Fout("Onbekende rol.")
    if not heeft_rol({"rol": rol}, "beheerder") and _actieve_beheerders(behalve=gid) == 0:
        raise Fout("Er moet minstens één beheerder overblijven.")
    db().execute("UPDATE gebruikers SET rol = ? WHERE id = ?", (rol, gid))


def zet_actief(gid: int, actief: bool) -> None:
    if not actief and _actieve_beheerders(behalve=gid) == 0 and heeft_rol(op_id(gid), "beheerder"):
        raise Fout("Je kunt de laatste beheerder niet blokkeren.")
    db().execute("UPDATE gebruikers SET actief = ?, sessie_versie = sessie_versie + 1 WHERE id = ?",
                 (1 if actief else 0, gid))
    if not actief:
        db().execute("DELETE FROM links WHERE gebruiker_id = ?", (gid,))


def zet_naam(gid: int, naam: str) -> None:
    db().execute("UPDATE gebruikers SET naam = ? WHERE id = ?", (_schone_naam(naam), gid))


# --- Inloggen met rem (G5) --------------------------------------------------------------

def _te_veel_pogingen(inlognaam: str, adres: str) -> bool:
    sinds = tijd.over(minuten=-POGING_VENSTER_MIN)
    n_naam = db().execute("SELECT COUNT(*) FROM inlogpogingen WHERE inlognaam = ? AND wanneer > ?",
                          (inlognaam, sinds)).fetchone()[0]
    n_adres = db().execute("SELECT COUNT(*) FROM inlogpogingen WHERE adres = ? AND wanneer > ?",
                           (adres, sinds)).fetchone()[0]
    return n_naam >= POGING_MAX_NAAM or n_adres >= POGING_MAX_ADRES


def inloggen(inlognaam: str, wachtwoord: str, adres: str):
    """Geeft de gebruiker terug, of gooit een Fout met een tekst voor mensen."""
    inlognaam = (inlognaam or "").strip()
    if _te_veel_pogingen(inlognaam, adres):
        raise Fout(f"Te veel mislukte pogingen. Probeer het over {POGING_VENSTER_MIN} minuten opnieuw.")
    gebruiker = op_inlognaam(inlognaam)
    goed = (gebruiker is not None and gebruiker["wachtwoord_hash"]
            and check_password_hash(gebruiker["wachtwoord_hash"], wachtwoord or ""))
    if not goed:
        db().execute("INSERT INTO inlogpogingen (inlognaam, adres, wanneer) VALUES (?, ?, ?)",
                     (inlognaam, adres, tijd.nu_tekst()))
        db().execute("DELETE FROM inlogpogingen WHERE wanneer < ?", (tijd.over(dagen=-1),))
        if gebruiker is not None and gebruiker["actief"] and not gebruiker["wachtwoord_hash"]:
            raise Fout("Je hebt nog geen wachtwoord. Gebruik de uitnodigingslink die je hebt gekregen.")
        raise Fout("Inlognaam of wachtwoord klopt niet.")
    if not gebruiker["actief"]:
        raise Fout("Dit account is geblokkeerd. Neem contact op met de beheerder.")
    if gebruiker["inlogsoort"] == "plaatjes":
        raise Fout("Jij logt in met je plaatjes. Typ alleen je naam en tik op Verder.")
    db().execute("DELETE FROM inlogpogingen WHERE inlognaam = ?", (inlognaam,))
    db().execute("UPDATE gebruikers SET laatst_ingelogd = ? WHERE id = ?", (tijd.nu_tekst(), gebruiker["id"]))
    return gebruiker


def rem_actief(inlognaam: str, adres: str) -> bool:
    return _te_veel_pogingen((inlognaam or "").strip(), adres)


# --- Weergave per gebruiker (K6) -------------------------------------------------------------

def zet_weergave(gid: int, thema: str, tekstgrootte: str) -> None:
    db().execute("UPDATE gebruikers SET thema = ?, tekstgrootte = ? WHERE id = ?", (thema, tekstgrootte, gid))
