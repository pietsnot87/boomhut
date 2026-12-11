"""Sorteren op kolom (0.5.0): de sortering veilig uit de url lezen.

Een pagina geeft haar kolommen op, met per kolom de richting waarmee hij begint en de labels voor beide richtingen.
In de url staat `?sorteer=<kolom>&richting=op|neer`; wat de standaard is, blijft weg (kortere links). Onbekende
kolommen of richtingen worden genegeerd. De app vertaalt de kolomnaam zelf naar SQL, nooit de url-tekst.

    KOLOMMEN = {"aantal": Kolom("Aantal", "neer", "minste eerst", "meeste eerst"),
                "naam": Kolom("Naam", "op", "A–Z", "Z–A")}
    s = sortering_uit(request.args, KOLOMMEN, "aantal")
    ORDER = {"aantal": "n", "naam": "naam COLLATE NOCASE"}[s.kolom] + (" DESC" if s.neer else "")

Vast (H4a): getallen beginnen hoog → laag, namen A → Z, datums nieuwste eerst; nog een keer op dezelfde kolom
draait de richting om.
"""
from dataclasses import dataclass

RICHTINGEN = ("op", "neer")     # op = oplopend (A–Z, laag → hoog, oud → nieuw), neer = aflopend


@dataclass(frozen=True)
class Kolom:
    label: str
    eerst: str = "neer"          # richting bij de eerste klik
    op: str = "oplopend"         # label voor richting op, bijv. "A–Z" of "minste eerst"
    neer: str = "aflopend"       # label voor richting neer, bijv. "Z–A" of "meeste eerst"

    def richting_label(self, richting: str) -> str:
        return self.op if richting == "op" else self.neer


@dataclass(frozen=True)
class Sortering:
    kolom: str
    richting: str
    kolommen: dict
    standaard: str

    @property
    def neer(self) -> bool:
        return self.richting == "neer"

    @property
    def is_standaard(self) -> bool:
        return self.kolom == self.standaard and self.richting == self.kolommen[self.standaard].eerst

    @property
    def label(self) -> str:
        """Bijv. 'Aantal, meeste eerst'."""
        k = self.kolommen[self.kolom]
        return f"{k.label}, {k.richting_label(self.richting)}"

    def volgende(self, kolom: str) -> str:
        """Richting na een klik op deze kolom: dezelfde kolom draait om, een andere begint bij zijn 'eerst'."""
        if kolom == self.kolom:
            return "op" if self.neer else "neer"
        return self.kolommen[kolom].eerst

    def args(self, kolom: str, richting: str | None = None) -> dict:
        """Url-parameters voor een link naar deze sortering. None = weglaten (standaard), zodat een helper als
        url_met(...) ze uit de url haalt. Een andere sortering begint weer op pagina 1."""
        richting = richting or self.volgende(kolom)
        k = self.kolommen[kolom]
        return {"sorteer": None if kolom == self.standaard else kolom,
                "richting": None if richting == k.eerst else richting, "pagina": None}

    def keuzes(self) -> list[tuple[str, str, str, bool]]:
        """Alle combinaties voor de keuzelijst op de telefoon: (kolom, richting, label, gekozen)."""
        uit = []
        for naam, k in self.kolommen.items():
            for r in (k.eerst, "op" if k.eerst == "neer" else "neer"):
                uit.append((naam, r, f"{k.label}, {k.richting_label(r)}", naam == self.kolom and r == self.richting))
        return uit


def sortering_uit(args, kolommen: dict, standaard: str) -> Sortering:
    """Sortering uit de url (een MultiDict of dict). Onbekend = standaard."""
    kolom = args.get("sorteer")
    if kolom not in kolommen:
        kolom = standaard
    richting = args.get("richting")
    if richting not in RICHTINGEN:
        richting = kolommen[kolom].eerst
    return Sortering(kolom, richting, kolommen, standaard)
