"""Kalenderperiodes als ding (0.12.0, uit Scrobble Road epic 2): jaar, seizoen, maand, week, dag, met een sleutel
voor in de url. Samen met de macro bladeren (0.11.0) heb je ← naam → met "Vandaag".

Sleutels:
    2024            jaar
    2024-lente      seizoen (meteorologisch, hele maanden: lente mrt–mei, zomer jun–aug, herfst sep–nov,
    2025-winter       winter = december + januari/februari erna, "winter 2025–2026")
    2024-03         maand
    2024-W11        ISO-week (maandag t/m zondag; week 1 = de week met de eerste donderdag)
    2024-03-12      dag (middernacht tot middernacht, Europe/Amsterdam; 23 of 25 uur bij de zomertijdwissel)

    p = kalender.uit_sleutel(request.args.get("periode", ""))   # None als het geen geldige periode is
    p.naam, p.bereik, p.begin, p.eind (exclusief), p.begin_ts, p.eind_ts, p.vorige(), p.volgende(), p.delen(),
    p.lopend(), p.toekomst()
    kalender.rond("week", tijd.nu())                             # de week van nu ("Deze week")

Een app zet EERSTE_JAAR op het eerste jaar met gegevens; uit_sleutel weigert alles daarvoor en alles in de toekomst.
"""
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from . import tijd

SOORTEN = ("jaar", "seizoen", "maand", "week", "dag")
SEIZOENEN = {"lente": 3, "zomer": 6, "herfst": 9, "winter": 12}       # naam → eerste maand
EERSTE_JAAR = 2000          # app: het eerste jaar met gegevens

_JAAR = re.compile(r"^(\d{4})$")
_SEIZOEN = re.compile(r"^(\d{4})-(lente|zomer|herfst|winter)$")
_MAAND = re.compile(r"^(\d{4})-(\d{2})$")
_WEEK = re.compile(r"^(\d{4})-W(\d{2})$")
_DAG = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")


def _middernacht(d: date) -> datetime:
    return datetime(d.year, d.month, d.day, tzinfo=tijd.ZONE)


def _plus_maanden(d: date, n: int) -> date:
    m = d.month - 1 + n
    return date(d.year + m // 12, m % 12 + 1, 1)


@dataclass(frozen=True)
class KalenderPeriode:
    soort: str
    eerste: date          # eerste dag
    laatste: date         # laatste dag (telt mee)

    # --- tijd ---
    @property
    def begin(self) -> datetime:
        return _middernacht(self.eerste)

    @property
    def eind(self) -> datetime:
        """Exclusief: middernacht na de laatste dag (een dag is 23 of 25 uur bij de zomertijdwissel)."""
        return _middernacht(self.laatste + timedelta(days=1))

    @property
    def begin_ts(self) -> int:
        return int(self.begin.timestamp())

    @property
    def eind_ts(self) -> int:
        return int(self.eind.timestamp())

    @property
    def dagen(self) -> int:
        return (self.laatste - self.eerste).days + 1

    def lopend(self, nu: datetime | None = None) -> bool:
        nu = nu or tijd.nu()
        return self.begin <= nu < self.eind

    def toekomst(self, nu: datetime | None = None) -> bool:
        return self.begin > (nu or tijd.nu())

    # --- namen ---
    @property
    def sleutel(self) -> str:
        e = self.eerste
        if self.soort == "jaar":
            return f"{e.year}"
        if self.soort == "seizoen":
            return f"{e.year}-{self.seizoen}"
        if self.soort == "maand":
            return f"{e.year}-{e.month:02d}"
        if self.soort == "week":
            j, w, _ = e.isocalendar()
            return f"{j}-W{w:02d}"
        return e.isoformat()

    @property
    def seizoen(self) -> str | None:
        if self.soort != "seizoen":
            return None
        return next(n for n, m in SEIZOENEN.items() if m == self.eerste.month)

    @property
    def naam(self) -> str:
        e = self.eerste
        if self.soort == "jaar":
            return str(e.year)
        if self.soort == "seizoen":
            return f"winter {e.year}–{e.year + 1}" if self.seizoen == "winter" else f"{self.seizoen} {e.year}"
        if self.soort == "maand":
            return f"{tijd.MAANDEN[e.month - 1]} {e.year}"
        if self.soort == "week":
            j, w, _ = e.isocalendar()
            return f"week {w} van {j}"
        return f"{tijd.WEEKDAGEN[e.weekday()]} {e.day} {tijd.MAANDEN[e.month - 1]} {e.year}"

    @property
    def bereik(self) -> str:
        """Onderregel: de dagen die erbij horen (JJJJ-MM-DD)."""
        return self.eerste.isoformat() if self.dagen == 1 else f"{self.eerste.isoformat()} t/m {self.laatste.isoformat()}"

    # --- buren en delen ---
    def volgende(self) -> "KalenderPeriode":
        return rond(self.soort, _middernacht(self.laatste + timedelta(days=1)))

    def vorige(self) -> "KalenderPeriode":
        return rond(self.soort, _middernacht(self.eerste - timedelta(days=1)))

    def delen(self) -> list["KalenderPeriode"]:
        """Onderliggende periodes voor de verdeling: jaar/seizoen → maanden, maand/week → dagen, dag → geen."""
        if self.soort in ("jaar", "seizoen"):
            uit, d = [], self.eerste
            while d <= self.laatste:
                uit.append(rond("maand", _middernacht(d)))
                d = _plus_maanden(d, 1)
            return uit
        if self.soort in ("maand", "week"):
            return [KalenderPeriode("dag", self.eerste + timedelta(days=i), self.eerste + timedelta(days=i))
                    for i in range(self.dagen)]
        return []

    def seizoenen(self) -> list["KalenderPeriode"]:
        """Jaar → de seizoenen die in dat jaar beginnen (lente, zomer, herfst, winter tot in het volgende jaar)."""
        if self.soort != "jaar":
            return []
        return [rond("seizoen", _middernacht(date(self.eerste.year, m, 1))) for m in SEIZOENEN.values()]


def rond(soort: str, moment: datetime) -> KalenderPeriode:
    """De periode van deze soort waar dit moment in valt."""
    d = moment.astimezone(tijd.ZONE).date()
    if soort == "jaar":
        return KalenderPeriode("jaar", date(d.year, 1, 1), date(d.year, 12, 31))
    if soort == "seizoen":
        begin_maand = 12 if d.month in (12, 1, 2) else (d.month - 3) // 3 * 3 + 3
        jaar = d.year - 1 if d.month in (1, 2) else d.year
        eerste = date(jaar, begin_maand, 1)
        return KalenderPeriode("seizoen", eerste, _plus_maanden(eerste, 3) - timedelta(days=1))
    if soort == "maand":
        eerste = date(d.year, d.month, 1)
        return KalenderPeriode("maand", eerste, _plus_maanden(eerste, 1) - timedelta(days=1))
    if soort == "week":
        eerste = d - timedelta(days=d.weekday())
        return KalenderPeriode("week", eerste, eerste + timedelta(days=6))
    if soort == "dag":
        return KalenderPeriode("dag", d, d)
    raise ValueError(soort)


def uit_sleutel(tekst: str, eerste_jaar: int | None = None, nu: datetime | None = None) -> KalenderPeriode | None:
    """Periode uit de url. None als de tekst geen geldige periode is, of buiten eerste_jaar (standaard EERSTE_JAAR)
    t/m nu valt."""
    tekst = (tekst or "").strip()
    eerste_jaar = EERSTE_JAAR if eerste_jaar is None else eerste_jaar
    try:
        if m := _JAAR.match(tekst):
            p = KalenderPeriode("jaar", date(int(m[1]), 1, 1), date(int(m[1]), 12, 31))
        elif m := _SEIZOEN.match(tekst):
            p = rond("seizoen", _middernacht(date(int(m[1]), SEIZOENEN[m[2]], 1)))
        elif m := _MAAND.match(tekst):
            p = rond("maand", _middernacht(date(int(m[1]), int(m[2]), 1)))
        elif m := _WEEK.match(tekst):
            p = rond("week", _middernacht(date.fromisocalendar(int(m[1]), int(m[2]), 1)))
        elif m := _DAG.match(tekst):
            p = rond("dag", _middernacht(date(int(m[1]), int(m[2]), int(m[3]))))
        else:
            return None
    except ValueError:                    # 2024-02-30, 2025-W53, maand 13 …
        return None
    if p.laatste.year < eerste_jaar or p.toekomst(nu):
        return None
    return p


# --- Periodebalk (0.37.0, besluit 28) ----------------------------------------------------------------------------------
# Dag · Week · Maand · Jaar · Alles met ← → en "terug naar nu". De macro periodebalk tekent hem; periode.Periode.balk()
# roept dit aan. Seizoenen staan niet in de balk (wel te bladeren als de url er een kiest).

BALK = {"dag": "Dag", "week": "Week", "maand": "Maand", "jaar": "Jaar"}
NU_LABEL = {"jaar": "Dit jaar", "seizoen": "Dit seizoen", "maand": "Deze maand", "week": "Deze week", "dag": "Vandaag"}
ALLES = "alles"


def vorige_volgende(p: KalenderPeriode, eerste_jaar: int | None = None, nu: datetime | None = None) -> tuple:
    """Buren voor ← →: geen vorige vóór het eerste jaar, geen volgende in de toekomst."""
    eerste_jaar = EERSTE_JAAR if eerste_jaar is None else eerste_jaar
    v, w = p.vorige(), p.volgende()
    return (v if v.laatste.year >= eerste_jaar else None), (None if w.toekomst(nu) else w)


def balk(p: KalenderPeriode | None, anker: datetime | None = None, alles: bool = False,
         eerste_jaar: int | None = None, nu: datetime | None = None) -> dict:
    """De keuzes van de periodebalk.
    p: de gekozen kalenderperiode, of None (Alles, een vast stuk of een eigen bereik): dan is in de balk niets gekozen
    (behalve Alles als alles=True) en zijn er geen pijlen. anker: waar een wissel van soort bij blijft als p None is
    (het einde van een eigen bereik; standaard nu). Wisselen van soort blijft bij de laatste dag van wat je ziet, of
    bij vandaag als dat nog loopt: dag → week = de week van die dag.
    Geeft {"keuzes": [(sleutel, tekst, gekozen)], "vorige", "volgende": KalenderPeriode of None,
           "nu": (KalenderPeriode, "Deze maand") of None als je er al bent}."""
    nu = nu or tijd.nu()
    eind = p.eind if p else anker
    a = min(eind, nu) - timedelta(seconds=1) if eind else nu
    keuzes = [(rond(s, a).sleutel, t, bool(p and p.soort == s)) for s, t in BALK.items()]
    keuzes.append((ALLES, "Alles", bool(alles and p is None)))
    if p is None:
        return {"keuzes": keuzes, "vorige": None, "volgende": None, "nu": None}
    vorige, volgende = vorige_volgende(p, eerste_jaar, nu)
    huidig = rond(p.soort, nu)
    return {"keuzes": keuzes, "vorige": vorige, "volgende": volgende,
            "nu": None if huidig == p else (huidig, NU_LABEL[p.soort])}
