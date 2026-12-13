"""Inloggen met een plaatjescode, met ouderbevestiging (vinkje PLAATJESCODE, basis 0.39.0).

Voor jonge kinderen: in plaats van een wachtwoord tik je 4 plaatjes in de goede volgorde uit een raster van 12.
Een ouder (beheerder) beslist per account:
- inlogsoort: 'wachtwoord' of 'plaatjes';
- goedkeuren: 'elke_dag' (standaard), 'nieuw_apparaat' of 'uit'. Bij goedkeuren scant de ouder een QR-code met de
  eigen telefoon, of tikt op Goedkeuren in de app (Wacht op jou).
Wie keurt goed: de ouders die bij het kind horen (tabel toezicht); heeft een kind er geen, dan elke beheerder.

Regels:
- 5 keer fout = de code gaat op slot tot een ouder hem weer openmaakt (en dat staat in het activiteitenlog).
- Elk half jaar een nieuwe code (CODE_DAGEN); de ouder bevestigt zonder de code te zien.
- Een sessie met plaatjes geldt één dag (rechten.laad_gebruiker): elke nieuwe dag opnieuw.
- Dit apparaat onthoudt wie hier met plaatjes inlogde (cookie met een willekeurig kenmerk; in de database alleen de
  hash), zodat een kind niet elke dag zijn naam hoeft te typen.

De plaatjes zelf staan in templates/_plaatjes.html; een app vervangt dat bestand door een eigen set (12 namen).
"""
import hashlib
import secrets

from werkzeug.security import check_password_hash, generate_password_hash

from . import tijd
from .db import db
from .meldingen import Fout

AANTAL = 4                 # plaatjes in een code
MAX_FOUT = 5               # daarna op slot
CODE_DAGEN = 182           # elk half jaar een nieuwe code
VERZOEK_MINUTEN = 15       # zo lang wacht een verzoek op een ouder
APPARAAT_COOKIE = "apparaat"
INLOGSOORTEN = (("wachtwoord", "Wachtwoord"), ("plaatjes", "Plaatjescode"))
GOEDKEUREN = (("elke_dag", "Elke dag"), ("nieuw_apparaat", "Nieuw apparaat"), ("uit", "Uit"))


def _hash(t: str) -> str:
    return hashlib.sha256(t.encode()).hexdigest()


def _code_tekst(namen: list[str]) -> str:
    return "|".join(namen)


def geldige_namen(namen: list[str], set_namen: list[str]) -> bool:
    return len(namen) == AANTAL and all(n in set_namen for n in namen)


# --- De code -----------------------------------------------------------------------------------

def zet_code(gid: int, namen: list[str]) -> None:
    db().execute("UPDATE gebruikers SET plaatjes_hash = ?, plaatjes_sinds = ?, plaatjes_fout = 0, plaatjes_slot = NULL "
                 "WHERE id = ?", (generate_password_hash(_code_tekst(namen)), tijd.vandaag(), gid))


def code_klopt(gebruiker, namen: list[str]) -> bool:
    return bool(gebruiker["plaatjes_hash"]) and check_password_hash(gebruiker["plaatjes_hash"], _code_tekst(namen))


def code_verlopen(gebruiker) -> bool:
    sinds = gebruiker["plaatjes_sinds"]
    return not sinds or sinds <= tijd.over(dagen=-CODE_DAGEN)[:10]


def vernieuwen_vanaf(gebruiker) -> str | None:
    from datetime import date, timedelta
    if not gebruiker["plaatjes_sinds"]:
        return None
    return (date.fromisoformat(gebruiker["plaatjes_sinds"]) + timedelta(days=CODE_DAGEN)).isoformat()


def probeer(gebruiker, namen: list[str], adres: str) -> bool:
    """Controleert de code. Fout = teller omhoog; bij MAX_FOUT op slot. Gooit Fout als hij al op slot zit."""
    if gebruiker["plaatjes_slot"]:
        raise Fout("Je plaatjescode is op slot. Vraag papa of mama om hem weer open te maken.")
    if code_klopt(gebruiker, namen):
        db().execute("UPDATE gebruikers SET plaatjes_fout = 0 WHERE id = ?", (gebruiker["id"],))
        return True
    fout = (gebruiker["plaatjes_fout"] or 0) + 1
    slot = tijd.nu_tekst() if fout >= MAX_FOUT else None
    db().execute("UPDATE gebruikers SET plaatjes_fout = ?, plaatjes_slot = ? WHERE id = ?", (fout, slot, gebruiker["id"]))
    db().execute("INSERT INTO inlogpogingen (inlognaam, adres, wanneer) VALUES (?, ?, ?)",
                 (gebruiker["inlognaam"], adres, tijd.nu_tekst()))
    return False


def openmaken(gid: int) -> None:
    db().execute("UPDATE gebruikers SET plaatjes_fout = 0, plaatjes_slot = NULL WHERE id = ?", (gid,))


def laat_vernieuwen(gid: int) -> None:
    """Bij de volgende keer inloggen moet het kind een nieuwe code kiezen."""
    db().execute("UPDATE gebruikers SET plaatjes_sinds = '2000-01-01' WHERE id = ? AND plaatjes_hash IS NOT NULL", (gid,))


def zet_instellingen(gid: int, inlogsoort: str, goedkeuren: str, ouders: list[int]) -> None:
    if inlogsoort not in dict(INLOGSOORTEN) or goedkeuren not in dict(GOEDKEUREN):
        raise Fout("Kies hoe deze persoon inlogt en hoe vaak een ouder goedkeurt.")
    db().execute("UPDATE gebruikers SET inlogsoort = ?, goedkeuren = ? WHERE id = ?", (inlogsoort, goedkeuren, gid))
    db().execute("DELETE FROM toezicht WHERE kind_id = ?", (gid,))
    for oid in ouders:
        if oid != gid:
            db().execute("INSERT OR IGNORE INTO toezicht (kind_id, ouder_id) VALUES (?, ?)", (gid, oid))


def ouders_van(gid: int) -> list[int]:
    return [r[0] for r in db().execute("SELECT ouder_id FROM toezicht WHERE kind_id = ?", (gid,))]


def mag_goedkeuren(ouder, kind_id: int) -> bool:
    from .gebruikers import heeft_rol
    if not heeft_rol(ouder, "beheerder") or ouder["id"] == kind_id:
        return False
    eigen = ouders_van(kind_id)
    return not eigen or ouder["id"] in eigen


# --- Dit apparaat ------------------------------------------------------------------------------

def nieuw_kenmerk() -> str:
    return secrets.token_urlsafe(24)


def onthouden(kenmerk: str | None):
    """Wie logde op dit apparaat het laatst met plaatjes in? (gebruiker of None)"""
    if not kenmerk:
        return None
    return db().execute("SELECT g.* FROM apparaten a JOIN gebruikers g ON g.id = a.gebruiker_id "
                        "WHERE a.kenmerk_hash = ? AND a.onthouden = 1 AND g.actief = 1 AND g.inlogsoort = 'plaatjes' "
                        "ORDER BY a.laatst DESC LIMIT 1", (_hash(kenmerk),)).fetchone()


def vergeet(kenmerk: str | None) -> None:
    if kenmerk:
        db().execute("UPDATE apparaten SET onthouden = 0 WHERE kenmerk_hash = ?", (_hash(kenmerk),))


def _apparaat(gid: int, kenmerk: str):
    return db().execute("SELECT * FROM apparaten WHERE gebruiker_id = ? AND kenmerk_hash = ?",
                        (gid, _hash(kenmerk))).fetchone()


def onthoud(gid: int, kenmerk: str, naam: str) -> None:
    if _apparaat(gid, kenmerk):
        db().execute("UPDATE apparaten SET laatst = ?, naam = ?, onthouden = 1 WHERE gebruiker_id = ? AND kenmerk_hash = ?",
                     (tijd.nu_tekst(), naam[:80], gid, _hash(kenmerk)))
    else:
        db().execute("INSERT INTO apparaten (gebruiker_id, kenmerk_hash, naam, eerst, laatst) VALUES (?, ?, ?, ?, ?)",
                     (gid, _hash(kenmerk), naam[:80], tijd.nu_tekst(), tijd.nu_tekst()))


def goedkeuring_nodig(gebruiker, kenmerk: str) -> bool:
    stand = gebruiker["goedkeuren"] or "elke_dag"
    if stand == "uit":
        return False
    a = _apparaat(gebruiker["id"], kenmerk)
    if not a or not a["goedgekeurd_op"]:
        return True
    return stand == "elke_dag" and a["goedgekeurd_op"][:10] != tijd.vandaag()


def bekend_apparaat(gid: int, kenmerk: str) -> bool:
    a = _apparaat(gid, kenmerk)
    return bool(a and a["goedgekeurd_op"])


# --- Verzoeken aan een ouder -------------------------------------------------------------------

def maak_verzoek(gebruiker, kenmerk: str, apparaat_naam: str, adres: str, nieuwe_code: list[str] | None = None) -> tuple[int, str]:
    """Nieuw verzoek; een oud open verzoek van hetzelfde kind op hetzelfde apparaat vervalt. Geeft (id, token)."""
    db().execute("UPDATE inlogverzoeken SET status = 'verlopen' WHERE gebruiker_id = ? AND kenmerk_hash = ? AND status = 'wacht'",
                 (gebruiker["id"], _hash(kenmerk)))
    bekend = bekend_apparaat(gebruiker["id"], kenmerk)
    onthoud(gebruiker["id"], kenmerk, apparaat_naam)          # zodat goedkeuren dit apparaat kan vastleggen
    token = secrets.token_urlsafe(24)
    nieuwe_hash = generate_password_hash(_code_tekst(nieuwe_code)) if nieuwe_code else None
    cur = db().execute(
        "INSERT INTO inlogverzoeken (gebruiker_id, token_hash, kenmerk_hash, apparaat_naam, adres, bekend, nieuwe_hash, "
        "status, aangemaakt) VALUES (?, ?, ?, ?, ?, ?, ?, 'wacht', ?)",
        (gebruiker["id"], _hash(token), _hash(kenmerk), apparaat_naam[:80], adres[:60],
         1 if bekend else 0, nieuwe_hash, tijd.nu_tekst()))
    return cur.lastrowid, token


def _verval_oude() -> None:
    db().execute("UPDATE inlogverzoeken SET status = 'verlopen' WHERE status = 'wacht' AND aangemaakt < ?",
                 (tijd.over(minuten=-VERZOEK_MINUTEN),))


def verzoek(vid: int):
    _verval_oude()
    return db().execute("SELECT v.*, g.naam AS kind_naam FROM inlogverzoeken v JOIN gebruikers g ON g.id = v.gebruiker_id "
                        "WHERE v.id = ?", (vid,)).fetchone()


def verzoek_bij_token(token: str):
    _verval_oude()
    r = db().execute("SELECT id FROM inlogverzoeken WHERE token_hash = ?", (_hash(token),)).fetchone()
    return verzoek(r["id"]) if r else None


def open_voor(ouder) -> list:
    """Open verzoeken die deze ouder mag beslissen (nieuwste eerst)."""
    from .gebruikers import heeft_rol
    if not ouder or not heeft_rol(ouder, "beheerder"):
        return []
    _verval_oude()
    rijen = db().execute("SELECT v.*, g.naam AS kind_naam FROM inlogverzoeken v JOIN gebruikers g ON g.id = v.gebruiker_id "
                         "WHERE v.status = 'wacht' ORDER BY v.aangemaakt DESC").fetchall()
    return [r for r in rijen if mag_goedkeuren(ouder, r["gebruiker_id"])]


def beslis(v, ouder, ja: bool) -> None:
    if v is None or v["status"] != "wacht":
        raise Fout("Dit verzoek is al afgehandeld of verlopen.")
    if not mag_goedkeuren(ouder, v["gebruiker_id"]):
        raise Fout("Dit verzoek kun jij niet goedkeuren.")
    db().execute("UPDATE inlogverzoeken SET status = ?, beslist_op = ?, beslist_door = ? WHERE id = ?",
                 ("goed" if ja else "nee", tijd.nu_tekst(), ouder["id"], v["id"]))
    if ja:
        if v["nieuwe_hash"]:
            db().execute("UPDATE gebruikers SET plaatjes_hash = ?, plaatjes_sinds = ?, plaatjes_fout = 0 WHERE id = ?",
                         (v["nieuwe_hash"], tijd.vandaag(), v["gebruiker_id"]))
        db().execute("UPDATE apparaten SET goedgekeurd_op = ? WHERE gebruiker_id = ? AND kenmerk_hash = ?",
                     (tijd.nu_tekst(), v["gebruiker_id"], v["kenmerk_hash"]))


def apparaat_naam(user_agent: str) -> str:
    """Korte naam voor mensen: 'Linux, Firefox'."""
    ua = user_agent or ""
    systeem = next((n for k, n in (("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"), ("Windows", "Windows"),
                                   ("Mac OS", "Mac"), ("CrOS", "Chromebook"), ("Linux", "Linux")) if k in ua), "Onbekend")
    browser = next((n for k, n in (("Firefox", "Firefox"), ("Edg/", "Edge"), ("Chrome", "Chrome"), ("Safari", "Safari"))
                    if k in ua), "browser")
    return f"{systeem}, {browser}"
