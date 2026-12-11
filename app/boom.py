"""De boom: seizoen, blaadjes en bewoners (Boomhut).

- Het seizoen volgt de kalender (meteorologisch): maart–mei lente, juni–augustus zomer, september–november herfst,
  december–februari winter. Met ?seizoen=… kun je een ander seizoen bekijken.
- Elke bewoner is een blaadje: een kleur en (voorlopig) de eerste letter van de gebruikersnaam. Een foto of tekening
  komt later, als het fotoblok in de basis staat.
"""
import random
import re

from . import gebruikers, tijd
from .db import db
from .meldingen import Fout

SEIZOENEN = ("lente", "zomer", "herfst", "winter")
SEIZOEN_NAAM = {"lente": "Lente", "zomer": "Zomer", "herfst": "Herfst", "winter": "Winter"}

# Kleuren uit de schets. Sleutel -> (naam voor mensen, kleur). De kleur hoort bij het plaatje, niet bij het thema.
BLAADJES = {
    "roest": ("Roest", "#c9643a"),
    "goud": ("Goud", "#e0a82e"),
    "olijf": ("Olijf", "#8a9a3b"),
    "baksteen": ("Baksteen", "#b8462e"),
    "oranje": ("Oranje", "#d9772b"),
    "hazelnoot": ("Hazelnoot", "#a7834b"),
    "mos": ("Mos", "#6f9c40"),
    "karamel": ("Karamel", "#c98a4b"),
}
DRAAIEN = 5           # varianten .bewoner--d1 … d5 in stijl.css (schuin hangende blaadjes)
GEBRUIKERSNAAM = re.compile(r"^[a-z0-9_]{3,20}$")


def seizoen(gevraagd: str | None = None) -> str:
    if gevraagd in SEIZOENEN:
        return gevraagd
    maand = int(tijd.vandaag()[5:7])
    return {12: "winter", 1: "winter", 2: "winter", 3: "lente", 4: "lente", 5: "lente",
            6: "zomer", 7: "zomer", 8: "zomer"}.get(maand, "herfst")


def blaadje_van(gebruiker) -> str:
    """Gekozen blaadje, of een vast blaadje op basis van het id zolang iemand nog niets koos."""
    if gebruiker["blaadje"] in BLAADJES:
        return gebruiker["blaadje"]
    return list(BLAADJES)[gebruiker["id"] % len(BLAADJES)]


def naam_van(gebruiker) -> str:
    """Wat anderen zien: de gebruikersnaam, of de voornaam zolang er nog geen is."""
    return gebruiker["gebruikersnaam"] or (gebruiker["naam"] or "?").split()[0]


def bewoners(husselen: bool = True) -> list[dict]:
    """Iedereen die in de boomhut woont (actieve accounts), elke keer in een andere volgorde."""
    rijen = db().execute("SELECT * FROM gebruikers WHERE actief = 1 AND inlognaam != ? ORDER BY id",
                         (gebruikers.GEDEELD,)).fetchall()
    uit = []
    for r in rijen:
        naam = naam_van(r)
        uit.append({"id": r["id"], "naam": naam, "letter": naam[:1].upper(), "blaadje": blaadje_van(r)})
    if husselen:
        random.shuffle(uit)
    for i, b in enumerate(uit):
        b["draai"] = random.randint(1, DRAAIEN) if husselen else 1 + i % DRAAIEN
    return uit


def zet_profiel(gid: int, gebruikersnaam: str, blaadje: str) -> None:
    gebruikersnaam = gebruikersnaam.strip().lower()
    if not GEBRUIKERSNAAM.match(gebruikersnaam):
        raise Fout("Een gebruikersnaam heeft 3 tot 20 tekens: kleine letters, cijfers of een _ (zoals gijs_klimaap).")
    if blaadje not in BLAADJES:
        raise Fout("Kies een blaadje.")
    bezet = db().execute("SELECT 1 FROM gebruikers WHERE gebruikersnaam = ? COLLATE NOCASE AND id != ?",
                         (gebruikersnaam, gid)).fetchone()
    if bezet:
        raise Fout("Die gebruikersnaam heeft iemand anders al. Bedenk een andere.")
    db().execute("UPDATE gebruikers SET gebruikersnaam = ?, blaadje = ? WHERE id = ?", (gebruikersnaam, blaadje, gid))
