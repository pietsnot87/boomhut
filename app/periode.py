"""Periodekeuze (0.6.0): vaste periodes, een kalenderjaar of een eigen bereik, veilig uit de url gelezen.

De app geeft haar vaste periodes op (sleutel → (label, aantal dagen of None voor alles)), de standaard en het
eerste jaar met data. In de url staat:
    ?periode=30                                  een vaste periode (de laatste 30 dagen tot nu)
    ?periode=2024                                een kalenderjaar (1 januari t/m 31 december)
    ?periode=eigen&van=2024-03-01&tot=2024-06-30 een eigen bereik; de tot-datum telt mee (hele dag)

    VAST = {"7": ("7 dagen", 7), "30": ("30 dagen", 30), "alles": ("Alles", None)}
    p = periode_uit(request.args, VAST, "30", eerste_jaar=2005)
    if p.begin_ts is not None: waar.append("tijd >= ?") ...   # eind_ts is exclusief

0.37.0 (besluit 28): ook de kalendersleutels uit kalender.py (?periode=2026-11, 2026-W48, 2026-11-30, 2026-lente;
een jaar was er al) en "Ga naar" (?periode=naar&naar_jaar=2024&naar_maand=03). De standaard mag een kalendersoort zijn
("maand" = deze maand, "dag" = vandaag). p.kalender is dan de KalenderPeriode; p.balk() geeft de periodebalk, p.url()
de url-parameters om de periode mee te nemen naar een andere pagina.

Onbekend = standaard. Een onmogelijk bereik (datum bestaat niet, van na tot) geeft de standaard met p.fout als tekst
voor op de pagina. Van leeg = vanaf het begin, tot leeg = t/m vandaag.
"""
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from . import kalender as kal, tijd


@dataclass(frozen=True)
class Periode:
    sleutel: str                       # "30", "alles", "2024", "2026-11", "2026-W48", "2026-11-30" of "eigen"
    soort: str                         # "vast", "eigen" of een kalendersoort: "jaar", "seizoen", "maand", "week", "dag"
    label: str                         # voor op de pagina: "30 dagen", "2024", "november 2026", "2024-03-01 t/m …"
    begin: datetime | None = None      # None = vanaf het begin
    eind: datetime | None = None       # exclusief; None = tot nu
    van: str = ""                      # zoals ingevuld (eigen bereik), voor in het formulier
    tot: str = ""
    fout: str | None = None
    vaste: dict = field(default_factory=dict)
    jaren: tuple = ()                  # nieuwste eerst, voor de keuzelijst
    kalender: object = None            # 0.37.0: de KalenderPeriode bij een kalendersleutel (ook een jaar), anders None

    @property
    def is_vast(self) -> bool:
        return self.soort == "vast"

    @property
    def begin_ts(self) -> int | None:
        return None if self.begin is None else int(self.begin.timestamp())

    @property
    def eind_ts(self) -> int | None:
        return None if self.eind is None else int(self.eind.timestamp())

    @property
    def is_alles(self) -> bool:
        return self.begin is None and self.eind is None

    @property
    def is_kalender(self) -> bool:
        return self.kalender is not None

    @property
    def omschrijving(self) -> str:
        """Voor in een zin of de filterkop: "laatste 30 dagen", "november 2026", "2024-03-01 t/m 2024-06-30", "alles"."""
        if self.kalender is not None:
            return self.kalender.naam
        if self.is_vast:
            return f"laatste {self.label}" if self.vaste.get(self.sleutel, (None, None))[1] else self.label.lower()
        return self.label

    @staticmethod
    def naar(sleutel: str) -> dict:
        """url-args voor url_met(...) om naar een andere periode te gaan; ruimt van/tot en Ga naar op."""
        return {"periode": sleutel, "van": None, "tot": None, "naar_jaar": None, "naar_maand": None, "pagina": None}

    def url(self) -> dict:
        """0.37.0: de url-parameters van deze periode, om mee te nemen naar een andere pagina (url_for(..., **p.url()))."""
        eigen = self.soort == "eigen"
        return {"periode": self.sleutel, "van": (self.van or None) if eigen else None,
                "tot": (self.tot or None) if eigen else None}

    def balk(self) -> dict:
        """0.37.0: de keuzes van de periodebalk (kalender.balk): Dag · Week · Maand · Jaar · Alles met ← →."""
        return kal.balk(self.kalender, anker=self.eind, alles=self.is_alles,
                        eerste_jaar=self.jaren[-1] if self.jaren else None)

    def keuzes(self) -> list[tuple[str, str, dict, bool]]:
        """De vaste periodes als (sleutel, label, url-args, gekozen); args zijn voor url_met(...)."""
        return [(k, v[0], {"periode": k, "van": None, "tot": None, "pagina": None}, k == self.sleutel)
                for k, v in self.vaste.items()]


def _dag(tekst: str) -> datetime:
    d = date.fromisoformat(tekst)
    return datetime(d.year, d.month, d.day, tzinfo=tijd.ZONE)


def periode_uit(args, vaste: dict, standaard: str, eerste_jaar: int) -> Periode:
    """Periode uit de url (een MultiDict of dict)."""
    nu = tijd.nu()
    jaren = tuple(range(nu.year, eerste_jaar - 1, -1))
    algemeen = {"vaste": vaste, "jaren": jaren}

    def vast(sleutel, fout=None, van="", tot=""):
        label, dagen = vaste[sleutel][:2]
        begin = None if dagen is None else nu - timedelta(days=dagen)
        return Periode(sleutel, "vast", label, begin, None, van[:10], tot[:10], fout, **algemeen)   # van/tot: terug in het formulier

    def uit_kalender(k, fout=None, van="", tot=""):
        return Periode(k.sleutel, k.soort, k.naam, k.begin, k.eind, van[:10], tot[:10], fout, kalender=k, **algemeen)

    def std(fout=None, van="", tot=""):
        """De standaard: een vaste periode of een kalendersoort ("maand" = deze maand)."""
        if standaard in kal.SOORTEN:
            return uit_kalender(kal.rond(standaard, nu), fout, van, tot)
        return vast(standaard, fout, van, tot)

    p = (args.get("periode") or "").strip()
    if p in vaste:
        return vast(p)
    if p == "naar":                                    # 0.37.0: Ga naar jaar (en maand) uit het filterpaneel
        jaar, maand = (args.get("naar_jaar") or "").strip(), (args.get("naar_maand") or "").strip()
        p = f"{jaar}-{maand}" if jaar and maand else jaar
        if not kal.uit_sleutel(p, eerste_jaar, nu):
            return std("Kies een jaar (en eventueel een maand) tot nu.")
    if k := kal.uit_sleutel(p, eerste_jaar, nu):
        return uit_kalender(k)
    if p == "eigen":
        van, tot = (args.get("van") or "").strip(), (args.get("tot") or "").strip()
        try:
            begin = _dag(van) if van else None
            eind = _dag(tot) + timedelta(days=1) if tot else None
        except ValueError:
            return std("Die datum bestaat niet. Schrijf hem als JJJJ-MM-DD, bijvoorbeeld 2024-03-01.", van, tot)
        if not van and not tot:
            return std("Vul een begin- of einddatum in.")
        if begin and eind and begin >= eind:
            return std("De begindatum ligt na de einddatum.", van, tot)
        label = f"{van} t/m {tot}" if van and tot else (f"vanaf {van}" if van else f"t/m {tot}")
        return Periode("eigen", "eigen", label, begin, eind, van, tot, **algemeen)
    return std()
