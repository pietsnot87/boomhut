"""Eén tijdhelper voor de hele app. Altijd Europe/Amsterdam; gebruik nooit datetime.now() los.
(Overgenomen uit Heerd.)"""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from markupsafe import Markup, escape

ZONE = ZoneInfo("Europe/Amsterdam")

MAANDEN = ["januari", "februari", "maart", "april", "mei", "juni", "juli",
           "augustus", "september", "oktober", "november", "december"]
WEEKDAGEN = ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"]


def nu() -> datetime:
    return datetime.now(ZONE)


def nu_tekst() -> str:
    """Tijdstempel zoals het in de database komt (ISO, seconden)."""
    return nu().isoformat(timespec="seconds")


def vandaag() -> str:
    """Datum als JJJJ-MM-DD."""
    return nu().date().isoformat()


def over(dagen: int = 0, uren: int = 0, minuten: int = 0) -> str:
    return (nu() + timedelta(days=dagen, hours=uren, minutes=minuten)).isoformat(timespec="seconds")


def lees(tekst: str | None) -> datetime | None:
    if not tekst:
        return None
    d = datetime.fromisoformat(tekst)
    return d if d.tzinfo else d.replace(tzinfo=ZONE)


def mooi(tekst: str | None, met_tijd: bool = False) -> str:
    """'2026-10-12T19:05:00+02:00' -> '12 oktober 2026' (of met tijd)."""
    d = lees(tekst)
    if not d:
        return ""
    s = f"{d.day} {MAANDEN[d.month - 1]} {d.year}"
    if met_tijd:
        s += f", {d:%H:%M}"
    return s


def kort(waarde: "str | datetime | date | None", met_tijd: bool = True) -> str:
    """Datum voor lijsten en metaregels (besluit 20): 'vandaag 10:15', 'gisteren 22:10', anders '2026-11-18 10:15'.
    Neemt ISO-tekst, datetime of date (een date heeft geen tijd). Altijd Amsterdamse tijd."""
    if waarde is None or waarde == "":
        return ""
    if isinstance(waarde, str):
        waarde = lees(waarde)
    if isinstance(waarde, datetime):
        d = waarde.astimezone(ZONE) if waarde.tzinfo else waarde.replace(tzinfo=ZONE)
        dag, tijd_ = d.date(), f" {d:%H:%M}" if met_tijd else ""
    else:
        dag, tijd_ = waarde, ""
    verschil = (nu().date() - dag).days
    naam = {0: "vandaag", 1: "gisteren"}.get(verschil, dag.isoformat())
    return naam + tijd_


def moment(waarde, met_tijd: bool = True) -> Markup:
    """Filter |moment: kort(...) in <span class="datum">, dat nooit afbreekt. Leeg blijft leeg."""
    t = kort(waarde, met_tijd)
    return Markup(f'<span class="datum">{escape(t)}</span>') if t else Markup("")
