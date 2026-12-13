"""Instellingen van de app. De naam staat hier op één plek (besluit N1); alles leest hem hieruit.

Per app pas je alleen dit blok aan. Wat per omgeving verschilt (paden, sleutels) komt uit .env.
"""
import os

# --- Naam (drie vormen) -----------------------------------------------------
APP_NAAM = os.environ.get("APP_NAAM", "Boomhut")          # volle naam: kop, <title>, Over
KORTE_NAAM = os.environ.get("KORTE_NAAM", "Boomhut")           # beginscherm, max. 12 tekens
TECHNISCHE_NAAM = os.environ.get("TECHNISCHE_NAAM", "boomhut")  # map, container, database, subdomein
ONDERTITEL = os.environ.get("ONDERTITEL", "")

# --- Versie (besluit 18) -------------------------------------------------------
# VERSIE is de versie van deze app: begint bij /nieuw project op 0.1.0, wordt 1.0.0 zodra de app bij de gebruikers
# live staat, en gaat bij elke oplevering omhoog (laatste cijfer: kleine fix, middelste: iets nieuws).
# BASIS_VERSIE is de versie van Henk Basis waarop de app gebouwd is; alleen ophogen als je iets uit de basis overneemt
# (zie CHANGELOG.md van henk-basis). In henk-basis zelf zijn ze gelijk.
BASIS_VERSIE = "0.39.0"
VERSIE = "0.2.0"

# --- Weergave ----------------------------------------------------------------
STANDAARD_THEMA = os.environ.get("STANDAARD_THEMA", "auto")   # auto | licht | donker (K4)
TEKSTGROOTTES = [("normaal", "Normaal"), ("groot", "Groot"), ("extra", "Extra groot")]  # K5
THEMAS = [("auto", "Auto"), ("licht", "Licht"), ("donker", "Donker")]

# --- Vinkjes bij een nieuw project ---------------------------------------------
# Aan of uit per app. Standaard staat hier wat bij /nieuw project is gekozen; .env kan het overschrijven.
def _aan(naam: str, standaard: bool) -> bool:
    return os.environ.get(naam, "1" if standaard else "0") == "1"


VINKJES = {
    "toevoegen": _aan("TOEVOEGEN", False),             # K8: + in de onderbalk en rechtsboven
    "gedeelde_login": _aan("GEDEELDE_LOGIN", False),  # G1: één gezamenlijk wachtwoord i.p.v. accounts
    "versies": _aan("VERSIES", False),                # D3: versiegeschiedenis van teksten
    "offline": _aan("OFFLINE", False),                # W1: service worker, laatst bekeken pagina's offline
    "plaatjescode": _aan("PLAATJESCODE", True),        # inloggen met plaatjes + ouderbevestiging (0.39.0)
}

# --- Kleuren voor manifest en browserbalk ------------------------------------------------------------
# Houd deze gelijk aan --achtergrond en --accent (licht) in stijl.css. Per app pas je in stijl.css alleen
# --accent en --accent-tekst (licht en donker) aan; hover, zacht, gelukt en focus worden daaruit afgeleid.
KLEUR_ACHTERGROND = "#F7F6F3"
KLEUR_ACCENT = "#6E4824"

# --- Backup (B1) -------------------------------------------------------------------
BACKUP_DAGEN = int(os.environ.get("BACKUP_DAGEN", "30"))   # zo lang bewaart de app zijn dagkopieën

# --- Paden ------------------------------------------------------------------------
DATA = os.environ.get("DATA", "/data")
