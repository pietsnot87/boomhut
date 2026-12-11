"""url_met (0.5.0): de huidige url met een paar parameters anders. Voor filters en sorteren (alles staat in de url).

Lege waarden (None of "") vallen weg; parameters die vaker voorkomen (?tag=a&tag=b) blijven allemaal staan.
Een ander filter of een andere sortering begint weer op pagina 1 ('pagina' valt weg, tenzij je hem meegeeft).
In templates: {{ url_met(sorteer='naam', richting=None) }}. Naar een andere pagina met dezelfde parameters (0.24.0):
{{ url_met('lijst.overzicht', pagina=None) }}.

url_velden (0.6.0): de huidige parameters als (naam, waarde) voor verborgen velden in een GET-formulier, zonder de
parameters die het formulier zelf invult (een GET-formulier vervangt de hele query).
"""
from flask import request, url_for


def url_met(_endpoint: str | None = None, **wijzig) -> str:
    """_endpoint (0.24.0): naar een andere pagina, met dezelfde parameters (zonder de padstukken van deze pagina)."""
    args = {}
    for k, waarden in request.args.lists():
        waarden = [v for v in waarden if v]
        if waarden and k != "pagina":
            args[k] = waarden if len(waarden) > 1 else waarden[0]
    for k, v in wijzig.items():
        if v in (None, ""):
            args.pop(k, None)
        else:
            args[k] = v
    if str(args.get("pagina", "")) == "1":
        args.pop("pagina")
    if _endpoint:
        return url_for(_endpoint, **args)
    return url_for(request.endpoint, **(request.view_args or {}), **args)


def url_velden(*zonder) -> list[tuple[str, str]]:
    return [(k, v) for k, waarden in request.args.lists() if k not in zonder and k != "pagina"
            for v in waarden if v]


NIEMAND = "-"   # wie-rij (0.36.0): ?naam=- betekent niemand gekozen


def wie_keuze(naam: str, alle=None) -> list | None:
    """Wie-rij (0.36.0): de keuze uit de url. None = iedereen, [] = niemand (toon "Kies wie je wilt zien"), anders
    de gekozen waarden. alle: de bekende waarden; onbekende vallen weg."""
    waarden = [v for v in request.args.getlist(naam) if v]
    if NIEMAND in waarden:
        return []
    if alle is not None:
        waarden = [v for v in waarden if v in alle]
    return waarden or None
