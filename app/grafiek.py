"""Grafiek (0.10.0): staaf- en lijngrafiek als SVG, gemaakt op de server, zonder JavaScript (besluit 19).

Deze module rekent alleen; de macro `grafiek` in _onderdelen.html tekent. Opzet:
- Het tekenvlak is een SVG met viewBox 0 0 100 100 die de hele breedte vult (preserveAspectRatio="none"). Daarin
  alleen vlakken en lijnen; lijnen houden hun dikte (vector-effect).
- Tekst staat in gewone HTML eromheen: de y-as als kolom met even ver uit elkaar liggende waarden (mooie stappen
  van 1, 2 of 5 × 10ⁿ, dus altijd gelijke afstanden) en de x-as als rij met gelijke vakken. Zo blijft tekst op elke
  breedte scherp en even groot, en is er geen `style=""` nodig.
- Te veel x-labels: alleen elke k-de krijgt tekst; op de telefoon nog de helft daarvan.
- Toegankelijk: de SVG heeft een samenvatting als aria-label, elk vak een <title> (muis), en dezelfde cijfers staan
  onder "Als tabel" (toetsenbord en schermlezer).

Gebruik in een route:
    g = grafiek.staven([("2026-01", 120), ("2026-02", 98), ...], titel="Scrobbles per maand")
    g = grafiek.lijnen(["2024", "2025"], [{"naam": "Henk", "waarden": [10, 12]}, ...], titel="…")
en in de template: {{ grafiek(g) }}. Een reeks of een hele grafiek kan een eigen css-klasse krijgen (klasse=...),
bijvoorbeeld om hem in de kleur van een persoon te tekenen.
Lijnen aan/uit (0.10.1): een reeks met "url" wordt in de legenda een link (bijvoorbeeld naar dezelfde pagina met die
lijn aan of uit in de url); "uit": True tekent hem niet en laat hem buiten de schaal en de tabel, maar houdt hem in de
legenda, doorgestreept.
"""
import math

MAX_LABELS_BREED = 12
MAX_LABELS_SMAL = 6
# Hoeveel labels passen, naar de lengte van het langste label: ± 7 px per teken + 10 px ruimte, op een vlak van
# ± 260 px (telefoon) of ± 800 px (breed). Eén label minder dan wat precies past: het eerste en laatste label staan
# tegen de rand (0.10.2) en schuiven dus een half label naar binnen.
BREEDTE_SMAL, BREEDTE_BREED, PX_PER_TEKEN = 260, 800, 7
REEKS_KLEUREN = 8              # .grafiek__reeks--1 … --8 in stijl.css (--grafiek-1 … -8, 0.12.4); daarna opnieuw


def getal(n) -> str:
    """1563 → '1.563'; 2.5 → '2,5'."""
    if isinstance(n, float) and not n.is_integer():
        return f"{n:,.1f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return f"{int(n):,}".replace(",", ".")


def schaal(hoogste: float, stappen: int = 4) -> list:
    """Mooie y-waarden van 0 tot net boven het hoogste: 0, stap, 2·stap, …; stap = 1, 2 of 5 × 10ⁿ, hooguit
    `stappen` stappen. Niets of 0: [0, 1]."""
    if not hoogste or hoogste <= 0:
        return [0, 1]
    ruw = hoogste / stappen
    macht = 10 ** math.floor(math.log10(ruw))
    stap = next(m * macht for m in (1, 2, 5, 10) if m * macht >= ruw)
    if stap >= 1:
        stap = int(stap)
    aantal = math.ceil(hoogste / stap)
    return [stap * i for i in range(aantal + 1)]


def _x_labels(labels: list[str]) -> list[dict]:
    n = len(labels)
    per_label = max((len(str(x)) for x in labels), default=1) * PX_PER_TEKEN + 10
    max_breed = max(2, min(MAX_LABELS_BREED, BREEDTE_BREED // per_label - 1))
    max_smal = max(2, min(MAX_LABELS_SMAL, BREEDTE_SMAL // per_label - 1))
    k_breed = max(1, math.ceil(n / max_breed))
    k_smal = max(1, math.ceil(n / max_smal))
    k_smal = math.ceil(k_smal / k_breed) * k_breed          # op de telefoon een deel van wat breed te zien is
    uit = []
    for i, tekst in enumerate(labels):
        van_achter = n - 1 - i                              # tel vanaf het laatste vak: dat staat er altijd bij
        uit.append({"tekst": str(tekst), "breed": van_achter % k_breed == 0, "smal": van_achter % k_smal == 0})
    return uit


def _y(waarde: float, top: float) -> float:
    return round(100 - waarde / top * 100, 3)


def _urls(urls: list | None, n: int) -> list:
    """Klikbare grafiek (0.31.0, besluit 24): per staaf of vak een url of None (niet klikbaar), even lang als de
    punten. De muis en een tik gaan via de SVG (<a> om het hele vak, ook boven een lage staaf); het toetsenbord en de
    schermlezer via "Als tabel", waar het label de link is. De SVG-links staan buiten de tabvolgorde, anders zijn het
    honderden tabstops."""
    if urls is None:
        return [None] * n
    if len(urls) != n:
        raise ValueError(f"urls: {len(urls)} stuks voor {n} punten")
    return list(urls)


def staven(punten: list, titel: str, eenheid: str = "", klasse: str = "", urls: list | None = None) -> dict:
    """Staafgrafiek. punten = [(label, waarde)] of [(label, waarde, title)]; title is de tekst bij de muis
    (standaard 'label: waarde eenheid'). urls (0.31.0): per punt een link of None; zie _urls."""
    n = len(punten)
    urls = _urls(urls, n)
    waarden = [p[1] or 0 for p in punten]
    y = schaal(max(waarden, default=0))
    top = y[-1]
    breedte = 100 / n if n else 100
    staven_ = []
    for i, p in enumerate(punten):
        label, waarde = p[0], p[1] or 0
        title = p[2] if len(p) > 2 else f"{label}: {getal(waarde)}{(' ' + eenheid) if eenheid else ''}"
        hoog = round(waarde / top * 100, 3)
        staven_.append({"x": round(i * breedte + breedte * 0.15, 3), "b": round(breedte * 0.7, 3),
                        "y": round(100 - hoog, 3), "h": hoog, "vak_x": round(i * breedte, 3), "vak_b": round(breedte, 3),
                        "title": title, "url": urls[i]})
    hoogste = max(range(n), key=lambda i: waarden[i]) if n else None
    samenvatting = f"{titel}: {n} {'waarde' if n == 1 else 'waarden'}"
    if hoogste is not None:
        samenvatting += f", hoogste {punten[hoogste][0]} met {getal(waarden[hoogste])}{(' ' + eenheid) if eenheid else ''}"
    return {"soort": "staven", "titel": titel, "eenheid": eenheid, "klasse": klasse, "samenvatting": samenvatting,
            "y": [{"tekst": getal(v), "y": _y(v, top)} for v in y], "x": _x_labels([p[0] for p in punten]),
            "staven": staven_, "kolommen": [eenheid or "Waarde"],
            "tabel": [(p[0], [getal(p[1] or 0)]) for p in punten], "tabel_urls": urls}


def lijnen(labels: list, reeksen: list[dict], titel: str, eenheid: str = "", klasse: str = "",
           urls: list | None = None) -> dict:
    """Lijngrafiek met een of meer reeksen: reeksen = [{"naam", "waarden", "klasse"?}], waarden even lang als
    labels (None = geen waarde: de lijn breekt daar). Punten staan midden in hun vak, net als de x-labels.
    urls (0.31.0): per label (vak) een link of None; zie _urls."""
    n = len(labels)
    urls = _urls(urls, n)
    alle_reeksen = reeksen
    reeksen = [r for r in reeksen if not r.get("uit")]
    alle = [w for r in reeksen for w in r["waarden"] if w is not None]
    y = schaal(max(alle, default=0))
    top = y[-1]
    breedte = 100 / n if n else 100
    uit, legenda = [], []
    for i, r in enumerate(alle_reeksen):
        klasse_r = r.get("klasse") or f"grafiek__reeks--{i % REEKS_KLEUREN + 1}"
        legenda.append({"naam": r["naam"], "klasse": klasse_r, "url": r.get("url"), "uit": bool(r.get("uit"))})
        if r.get("uit"):
            continue
        stukken, stuk = [], []
        for j, w in enumerate(r["waarden"]):
            if w is None:
                if stuk:
                    stukken.append(stuk)
                stuk = []
                continue
            stuk.append(f"{round(j * breedte + breedte / 2, 3)},{_y(w, top)}")
        if stuk:
            stukken.append(stuk)
        # een los punt (buren zonder waarde): twee keer hetzelfde punt met ronde lijnkop = een stip
        uit.append({"naam": r["naam"], "klasse": klasse_r,
                    "stukken": [" ".join(s * 2 if len(s) == 1 else s) for s in stukken]})
    vakken = []
    for j, label in enumerate(labels):
        delen = [f"{r['naam']} {getal(r['waarden'][j])}" for r in reeksen if r["waarden"][j] is not None]
        vakken.append({"x": round(j * breedte, 3), "b": round(breedte, 3), "title": f"{label}: " + ", ".join(delen),
                       "url": urls[j]})
    samenvatting = f"{titel}: {len(reeksen)} {'lijn' if len(reeksen) == 1 else 'lijnen'} over {n} {'punt' if n == 1 else 'punten'}"
    return {"soort": "lijnen", "titel": titel, "eenheid": eenheid, "klasse": klasse, "samenvatting": samenvatting,
            "y": [{"tekst": getal(v), "y": _y(v, top)} for v in y], "x": _x_labels(labels),
            "reeksen": uit, "legenda": legenda, "vakken": vakken, "kolommen": [r["naam"] for r in reeksen],
            "tabel": [(label, ["–" if r["waarden"][j] is None else getal(r["waarden"][j]) for r in reeksen])
                      for j, label in enumerate(labels)], "tabel_urls": urls}
