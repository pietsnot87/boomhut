"""Zet de schets van het startscherm (Design-canvas "Boomhut schets") om naar templates en CSS.

Bron: scripts/boom_bron/breed.dc.html (1100×760) en smal.dc.html (390×1170), zoals ze uit het canvas komen.
Uit:  app/templates/_boom_<breed|smal>_<seizoen>.html (8 stuks) en een blok in app/static/stijl.css tussen
      de regels "/* >>> boom" en "/* <<< boom".

Waarom zo: de schets is één groot plaatje met vaste maten en losse opmaak per element. De basis staat geen
style="" in templates toe, dus elke unieke opmaak wordt een klasse (.bs12) in stijl.css. De seizoenen worden hier
al uitgerekend; alleen wat per bezoek verschilt (links, post, nieuw-tellers) blijft Jinja.

Opnieuw draaien na een wijziging in de schets:  python scripts/maak_boom.py
"""
import os
import re

HIER = os.path.dirname(os.path.abspath(__file__))
WORTEL = os.path.dirname(HIER)
SEIZOENEN = ("lente", "zomer", "herfst", "winter")
LAYOUTS = {"breed": (1100, 760), "smal": (390, 1170)}
BLOBS = {
    "c3e56e1b178dd8d8a996426b95062305": "boom/schors.webp",
    "4fe68aa60bcae3fdbc1a3beb92150e13": "boom/beukenblad.webp",
    "21a16bddba9a104ea0bbee2e12f8c577": "boom/maagdenpalm.webp",
    "8907b29ebcf0f690213ed22323ff5342": "boom/sneeuw.webp",
}
PLEKKEN = ("prikbord", "gesprekjes", "spelen", "opdracht")


def waarden(seizoen: str) -> dict:
    """Python-versie van renderVals() uit de schets (zonder de popup; post wordt Jinja)."""
    kleuren = {"lente": ["#cfe59a", "#b6d97a", "#9fcb68", "#8cbd5a"], "zomer": ["#a9cc66", "#88b44e", "#6f9c40", "#5b8a36"],
               "herfst": ["#e7b55e", "#dc8f42", "#d07a3c", "#c9643a"], "winter": ["#e7b55e", "#dc8f42", "#d07a3c", "#c9643a"]}
    k = kleuren[seizoen]
    koud = seizoen in ("herfst", "winter")
    warm = not koud
    return {
        "k1": k[0], "k2": k[1], "k3": k[2], "k4": k[3],
        "bladKlasse": {"winter": "blad-winter", "lente": "blad-lente", "zomer": "blad-zomer"}.get(seizoen, "blad"),
        "winter": seizoen == "winter", "lente": seizoen == "lente", "zomer": seizoen == "zomer", "herfst": seizoen == "herfst",
        "vuur": koud, "houtToon": "block" if seizoen == "winter" else "none", "rookToon": "inline" if koud else "none",
        "schommelKlasse": "schommel" if warm else "schommel-stil",
        "sneeuwToon": "inline" if seizoen == "winter" else "none",
        "vogelhuis": warm, "voerplank": koud,
        "lucht": {"lente": "#eaf3ee", "zomer": "#e3eff6", "herfst": "#f1e7d8", "winter": "#e6edf1"}[seizoen],
        "zon": warm, "zonTel": seizoen == "zomer", "wolk": seizoen != "zomer", "wolk2": seizoen == "herfst",
        "wolkKleur": {"lente": "#ffffff", "herfst": "#d9d4cb", "winter": "#dfe5ea"}.get(seizoen, "#ffffff"),
        "grond": {"lente": "#a3c86a", "zomer": "#86b24c", "herfst": "#b08a52", "winter": "#f3f6f8"}[seizoen],
        "grondKlasse": {"winter": "grond-winter", "herfst": "grond-herfst"}.get(seizoen, ""),
        "vuurSchaduw": "inline" if koud else "none",
        # Jinja: post komt pas met de gesprekjes.
        "metPost": "{% if post %}inline{% else %}none{% endif %}",
        "zonderPost": "{% if post %}none{% else %}inline{% endif %}",
    }


# --- HTML ------------------------------------------------------------------------------------------------------

def _knip_blok(html: str, begin: str, tag: str) -> str:
    """Haal het element dat met `begin` start weg, met alles erin (geneste tags van dezelfde soort tellen mee)."""
    i = html.find(begin)
    if i < 0:
        raise SystemExit(f"niet gevonden: {begin[:40]}")
    diepte, j = 0, i
    patroon = re.compile(rf"<(/?){tag}\b[^>]*>")
    for m in patroon.finditer(html, i):
        diepte += -1 if m.group(1) else 1
        if diepte == 0:
            j = m.end()
            break
    return html[:i] + html[j:]


def _sc_if(html: str, w: dict) -> str:
    """Los <sc-if value="{{x}}"> … </sc-if> op met de waarden van dit seizoen."""
    uit, stapel, pos = [], [], 0
    for m in re.finditer(r'<sc-if value="\{\{(\w+)\}\}"[^>]*>|</sc-if>', html):
        if all(stapel):
            uit.append(html[pos:m.start()])
        if m.group(0).startswith("</"):
            stapel.pop()
        else:
            stapel.append(bool(w[m.group(1)]))
        pos = m.end()
    uit.append(html[pos:])
    return "".join(uit)


def omzetten(layout: str, seizoen: str, stijlen: dict) -> str:
    bron = open(os.path.join(HIER, "boom_bron", f"{layout}.dc.html"), encoding="utf-8").read()
    lijf = bron[bron.index("</helmet>") + len("</helmet>"):bron.index("</x-dc>")]
    lijf = _knip_blok(lijf, '<nav aria-label="Hoofdmenu"', "nav")       # de basis heeft al een menu
    lijf = _knip_blok(lijf, '<sc-if value="{{open}}"', "sc-if")         # Wie woont er? is een eigen dialoog
    w = waarden(seizoen)
    lijf = _sc_if(lijf, w)
    lijf = re.sub(r"\{\{(\w+)\}\}", lambda m: str(w[m.group(1)]) if m.group(1) in w else m.group(0), lijf)

    # Plekken: echte links, nieuw-tellers als Jinja.
    for plek in PLEKKEN:
        lijf = lijf.replace(f'href="#{plek}"', f'href="{{{{ url_for(\'hut.plek\', naam=\'{plek}\') }}}}" data-plek="{plek}"')
    lijf = re.sub(r'aria-label="([^"]*?), \d+ nieuw"', r'aria-label="\1"', lijf)
    lijf = re.sub(r'(<a href="\{\{ url_for\(\'hut\.plek\', naam=\'(\w+)\'\) \}\}"[^>]*>\s*)<span (style="[^"]*#d6332a[^"]*")>(\d+)</span>',
                  lambda m: f'{m.group(1)}{{% if nieuw.{m.group(2)} %}}<span {m.group(3)} aria-hidden="true">{{{{ nieuw.{m.group(2)} }}}}</span>{{% endif %}}',
                  lijf)
    # De uil: een link naar Wie woont er? (zonder script een gewone pagina; met script de dialoog).
    lijf = re.sub(r'<button class="uil" onClick="\{\{openLeden\}\}"', '<a class="uil" href="{{ url_for(\'hut.bewoners\') }}" data-bewoners-open', lijf)
    i = lijf.index('class="uil"')
    j = lijf.index("</button>", i)
    lijf = lijf[:j] + "</a>" + lijf[j + len("</button>"):]
    if "<button" in lijf or "onClick" in lijf or "{{" in lijf.replace("{{ url_for", "").replace("{{ nieuw.", ""):
        raise SystemExit("er staat nog iets uit de schets dat niet is omgezet")
    # De titel komt uit de config.
    lijf = re.sub(r"(<h1[^>]*>)Boomhut</h1>", r"\1{{ APP_NAAM }}</h1>", lijf)

    # Id's per layout uniek (beide staan op dezelfde pagina).
    for naam in set(re.findall(r'\bid="([\w-]+)"', lijf)):
        lijf = re.sub(rf'\bid="{naam}"', f'id="{layout}-{naam}"', lijf)
        lijf = lijf.replace(f"url(#{naam})", f"url(#{layout}-{naam})").replace(f'href="#{naam}"', f'href="#{layout}-{naam}"')

    # Losse opmaak → klassen.
    def tag(m):
        t = m.group(0)
        s = re.search(r'\sstyle="([^"]*)"', t)
        if not s:
            return t
        decl = s.group(1).strip().rstrip(";")
        for blob, pad in BLOBS.items():
            decl = decl.replace(f"/_blob/{blob}", pad)
        klasse = stijlen.setdefault(decl, f"bs{len(stijlen) + 1}")
        t = t[:s.start()] + t[s.end():]
        k = re.search(r'\sclass="([^"]*)"', t)
        if k:
            return t[:k.start()] + f' class="{k.group(1)} {klasse}"' + t[k.end():]
        return re.sub(r"^<([\w-]+)", rf'<\1 class="{klasse}"', t)

    lijf = re.sub(r"<[a-zA-Z][\w-]*\b[^>]*>", tag, lijf)
    lijf = re.sub(r"\n\s*\n", "\n", lijf).strip()
    kop = ("{#- Gemaakt door scripts/maak_boom.py uit de schets; niet met de hand aanpassen. "
           f"Layout {layout}, seizoen {seizoen}. -#}}\n")
    return kop + lijf + "\n"


# --- CSS -------------------------------------------------------------------------------------------------------

def _blokken(css: str):
    """Splits CSS in (kop, inhoud)-paren op het hoogste niveau."""
    i, uit = 0, []
    while i < len(css):
        a = css.find("{", i)
        if a < 0:
            break
        kop, diepte, j = css[i:a].strip(), 0, a
        while True:
            if css[j] == "{":
                diepte += 1
            elif css[j] == "}":
                diepte -= 1
                if diepte == 0:
                    break
            j += 1
        uit.append((kop, css[a + 1:j]))
        i = j + 1
    return uit


def _bereik(selector: str, voor: str) -> str:
    delen = []
    for s in selector.split(","):
        s = s.strip()
        delen.append(voor if s in ("*", "body") else f"{voor} {s}")
    return ",".join(delen)


def helmet_css(layout: str) -> str:
    bron = open(os.path.join(HIER, "boom_bron", f"{layout}.dc.html"), encoding="utf-8").read()
    css = re.search(r"<style>(.*?)</style>", bron, re.S).group(1)
    for blob, pad in BLOBS.items():
        css = css.replace(f"/_blob/{blob}", pad)
    voor = f".boom--{layout}"
    namen = re.findall(r"@keyframes\s+([\w-]+)", css)
    regels = []
    for kop, inhoud in _blokken(css):
        if kop.startswith("@keyframes"):
            naam = kop.split()[1]
            regels.append(f"@keyframes {layout}-{naam}{{{inhoud}}}")
        elif kop.startswith("@media"):
            binnen = "".join(f"{_bereik(k, voor)}{{{v}}}" for k, v in _blokken(inhoud))
            regels.append(f"{kop}{{{binnen}}}")
        elif kop.strip() == "body":
            continue
        else:
            regels.append(f"{_bereik(kop, voor)}{{{inhoud}}}")
    uit = "\n".join(regels)
    for naam in namen:
        uit = re.sub(rf"(animation(?:-name)?\s*:\s*){naam}\b", rf"\1{layout}-{naam}", uit)
    return uit


def main():
    stijlen: dict[str, str] = {}
    for layout in LAYOUTS:
        for seizoen in SEIZOENEN:
            pad = os.path.join(WORTEL, "app", "templates", f"_boom_{layout}_{seizoen}.html")
            with open(pad, "w", encoding="utf-8") as f:
                f.write(omzetten(layout, seizoen, stijlen))
    blok = ["/* >>> boom: gemaakt door scripts/maak_boom.py uit de schets; niet met de hand aanpassen. */",
            "/* Bewuste afwijking: het startscherm is een plaatje met vaste maten (zie docs/project.md). */"]
    for layout in LAYOUTS:
        blok.append(helmet_css(layout))
    # De klassen uit style="" komen ná de regels uit de schets: zo winnen ze, net als de losse opmaak deed.
    for decl, klasse in stijlen.items():
        blok.append(f".boom .{klasse}{{{decl}}}")
    blok.append("/* <<< boom */")
    pad = os.path.join(WORTEL, "app", "static", "stijl.css")
    css = open(pad, encoding="utf-8").read()
    nieuw = "\n".join(blok) + "\n"
    if "/* >>> boom" in css:
        css = re.sub(r"/\* >>> boom.*?/\* <<< boom \*/\n", lambda _m: nieuw, css, flags=re.S)
    else:
        css = css.rstrip("\n") + "\n\n" + nieuw
    open(pad, "w", encoding="utf-8").write(css)
    print(f"{len(stijlen)} klassen, 8 templates")


if __name__ == "__main__":
    main()
