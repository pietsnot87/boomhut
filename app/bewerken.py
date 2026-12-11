"""Bewerken zonder herladen (0.34.0): één route die antwoordt in twee vormen.

Het veld met potlood (`bewerkveld` in `_onderdelen.html`) post zijn formulier. Met JavaScript gebeurt dat via fetch
met de kop `X-Snel: 1`; de route antwoordt dan JSON. Zonder JavaScript is het een gewoon formulier en volgt een
redirect terug naar de pagina, met het anker van het veld.

    @bp.post("/film/<int:fid>/titel")
    def titel(fid):
        nieuw = request.form.get("waarde", "").strip()
        if not nieuw:
            raise Fout("Een titel mag niet leeg zijn.")     # met X-Snel: {"ok": false, "melding": "…"}
        bewaar(fid, nieuw)
        return bewerkt(macro_html("bewerkveld", "f-titel", "Titel", nieuw, url_for(...)),
                       anker="f-titel", bijwerken={"#kop-titel": macro_html("…")})

JSON bij succes: {"ok": true, "html": "<nieuw veld>", "bijwerken": {"#id": "<html>", …}}; het script vervangt het
veld en elk element uit `bijwerken` (afhankelijke stukken, bijvoorbeeld de kop).
"""
from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from flask import jsonify, redirect, render_template_string, request

from .rechten import veilig_doel

KOP = "X-Snel"


def snel() -> bool:
    """Komt dit verzoek van het script (fetch met X-Snel: 1)?"""
    return request.headers.get(KOP) == "1"


def macro_html(macro: str, *args, sjabloon: str = "_onderdelen.html", **kwargs) -> str:
    """Rendert één macro (met de gewone context: csrf, request, ik …), bijvoorbeeld het veld na opslaan."""
    return render_template_string(
        '{% from sjabloon import ' + macro + ' with context %}{{ ' + macro + '(*a, **k) }}',
        sjabloon=sjabloon, a=args, k=kwargs)


def terug_naar(anker: str | None = None, doel: str | None = None) -> str:
    """De pagina waar het formulier vandaan kwam, zonder ?bewerk=…, met het anker van het veld."""
    doel = doel or request.form.get("terug") or request.referrer or ""
    delen = urlsplit(doel)
    pad = veilig_doel(delen.path or None) if not delen.netloc or delen.netloc == request.host else veilig_doel(None)
    vraag = urlencode([(k, v) for k, v in parse_qsl(delen.query, keep_blank_values=True) if k != "bewerk"])
    return urlunsplit(("", "", pad, vraag, anker or ""))


def pagina_url() -> str:
    """De pagina waar het veld op staat: bij een GET deze url, bij een POST (opslaan) waar het formulier vandaan kwam."""
    if request.method == "GET":
        return request.full_path.rstrip("?")
    return terug_naar()


def bewerk_url(veld_id: str | None) -> str:
    """Url van de pagina met ?bewerk=<veld_id> (het potlood zonder script), of zonder (annuleren); met het anker."""
    delen = urlsplit(pagina_url())
    vraag = [(k, v) for k, v in parse_qsl(delen.query, keep_blank_values=True) if k != "bewerk"]
    if veld_id:
        vraag.append(("bewerk", veld_id))
    return urlunsplit(("", "", delen.path, urlencode(vraag), ""))


def bewerkt(html: str = "", anker: str | None = None, bijwerken: dict | None = None):
    """Antwoord na een geslaagde bewerking: JSON voor het script, anders een redirect terug (met anker)."""
    if snel():
        return jsonify(ok=True, html=html, bijwerken=bijwerken or {})
    return redirect(terug_naar(anker))
