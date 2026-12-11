"""Wat is er nieuw, vanzelf bijgewerkt (basis 0.35.0, besluit 18).

Wie bouwt, schrijft bij elke oplevering een bericht in gewone taal in `app/nieuws.md`. Bij het opstarten zet de app
nieuwe berichten in de tabel `nieuws`; iedereen ziet dan het stipje bij ⓘ. Berichten die een beheerder zelf op
/nieuw schrijft, staan ertussen en worden nooit aangeraakt (die hebben geen sleutel).

Het bestand is leidend voor zijn eigen berichten: tekst aangepast = bijgewerkt, bericht weg uit het bestand = weg van
de pagina. De sleutel is datum + titel, dus een andere titel geldt als een nieuw bericht (met een nieuw stipje).

Vorm van het bestand (alles boven de eerste ##-kop, en <!-- opmerkingen -->, wordt overgeslagen):

    ## 2026-11-24 · Titel van het bericht
    Uitleg in gewone taal: wat merk je ervan, of waarom is het gedaan.

Een fout in het bestand laat de app nooit vastlopen: een kapotte kop wordt overgeslagen (met een regel in de log), een
bestand zonder één geldig bericht verandert niets.
"""
import logging
import os
import re
from datetime import date

from .db import verbind

logger = logging.getLogger(__name__)

KOP = re.compile(r"^##\s+(\d{4}-\d{2}-\d{2})\s*[·\-–—:]\s*(.+?)\s*$")


def lees(pad: str) -> list[dict]:
    """Berichten uit het bestand, in de volgorde van het bestand. Ontbreekt het bestand: lege lijst."""
    try:
        with open(pad, encoding="utf-8") as f:
            inhoud = f.read()
    except FileNotFoundError:
        return []
    inhoud = re.sub(r"<!--.*?-->", "", inhoud, flags=re.S)
    berichten, huidig = [], None
    for nr, regel in enumerate(inhoud.splitlines(), 1):
        if regel.startswith("## "):
            huidig = None
            m = KOP.match(regel)
            if not m or not _geldige_datum(m.group(1)):
                logger.warning("nieuws.md regel %s overgeslagen: verwacht '## JJJJ-MM-DD · Titel'", nr)
                continue
            huidig = {"datum": m.group(1), "titel": m.group(2)[:120], "regels": []}
            berichten.append(huidig)
        elif huidig is not None:
            huidig["regels"].append(regel.strip())
    uit, gezien = [], set()
    for b in berichten:
        b["sleutel"] = f"{b['datum']} {b['titel']}"
        if b["sleutel"] in gezien:
            logger.warning("nieuws.md: bericht '%s' staat er twee keer in; de eerste telt", b["sleutel"])
            continue
        gezien.add(b["sleutel"])
        b["tekst"] = _alineas(b.pop("regels"))
        uit.append(b)
    return uit


def bij_opstarten(db_pad: str, pad: str) -> int:
    """Zet het bestand over naar de tabel. Geeft het aantal nieuwe berichten terug. Veilig bij twee workers
    tegelijk (BEGIN IMMEDIATE, unieke sleutel). Gooit nooit een fout: nieuws mag de app niet tegenhouden."""
    try:
        berichten = lees(pad)
        if not berichten:
            return 0
        con = verbind(db_pad)
        try:
            con.execute("BEGIN IMMEDIATE")
            nieuw = 0
            # Oudste eerst invoegen, zodat het nieuwste bericht ook het hoogste id krijgt. Binnen één dag staat het
            # nieuwste bovenaan in het bestand: daarom eerst omkeren (sorted is stabiel).
            for b in sorted(reversed(berichten), key=lambda b: b["datum"]):
                rij = con.execute("SELECT id, datum, titel, tekst FROM nieuws WHERE sleutel = ?",
                                  (b["sleutel"],)).fetchone()
                if rij is None:
                    con.execute("INSERT INTO nieuws (datum, titel, tekst, sleutel) VALUES (?, ?, ?, ?)",
                                (b["datum"], b["titel"], b["tekst"], b["sleutel"]))
                    nieuw += 1
                elif rij["tekst"] != b["tekst"]:
                    con.execute("UPDATE nieuws SET tekst = ? WHERE id = ?", (b["tekst"], rij["id"]))
            sleutels = [b["sleutel"] for b in berichten]
            vraagtekens = ",".join("?" * len(sleutels))
            con.execute(f"DELETE FROM nieuws WHERE sleutel IS NOT NULL AND sleutel NOT IN ({vraagtekens})",
                        sleutels)
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise
        finally:
            con.close()
        if nieuw:
            logger.info("Wat is er nieuw: %s nieuw(e) bericht(en) uit nieuws.md", nieuw)
        return nieuw
    except Exception:  # noqa: BLE001 — bewust: nieuws mag de app nooit tegenhouden
        logger.exception("nieuws.md inlezen mislukt")
        return 0


def standaard_pad(app_map: str) -> str:
    return os.path.join(app_map, "nieuws.md")


def _geldige_datum(tekst: str) -> bool:
    try:
        date.fromisoformat(tekst)
        return True
    except ValueError:
        return False


def _alineas(regels: list[str]) -> str:
    """Regels binnen een alinea worden één regel; een lege regel scheidt alinea's."""
    alineas, huidig = [], []
    for r in regels + [""]:
        if r:
            huidig.append(r)
        elif huidig:
            alineas.append(" ".join(huidig))
            huidig = []
    return "\n\n".join(alineas)
