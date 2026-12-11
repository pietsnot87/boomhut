"""Maakt alle iconen uit één bron: app/static/iconen/icoon.svg (besluit N2).

    python scripts/maak_iconen.py

Levert in app/static/iconen/:
  favicon-32.png            tabblad (naast icoon.svg)
  apple-touch-icon.png      180 px, iPhone/iPad-beginscherm, met achtergrond (iOS kent geen transparantie)
  icoon-192.png, -512.png   manifest
  icoon-maskable-512.png    manifest, met veilige marge: Android knipt er een rondje of druppel uit

Gebruikt Playwright (Chromium) om de SVG precies zo te tekenen als een browser. In Claudes cloudomgeving staat
dat klaar; op een Mac: pip install playwright && playwright install chromium.
Eisen aan icoon.svg: vierkant, herkenbaar op 16 px, één duidelijke vorm, geen emoji.
"""
import os
import pathlib
import sys

from playwright.sync_api import sync_playwright

MAP = pathlib.Path(__file__).resolve().parent.parent / "app" / "static" / "iconen"
sys.path.insert(0, str(MAP.parent.parent.parent))
from app import config  # noqa: E402

# (bestand, grootte, marge als deel van de grootte, achtergrond)
UITVOER = [
    ("favicon-32.png", 32, 0.0, None),
    ("apple-touch-icon.png", 180, 0.0, config.KLEUR_ACCENT),
    ("icoon-192.png", 192, 0.0, None),
    ("icoon-512.png", 512, 0.0, None),
    ("icoon-maskable-512.png", 512, 0.12, config.KLEUR_ACCENT),
]


def html(svg: str, grootte: int, marge: float, achtergrond: str | None) -> str:
    binnen = round(grootte * (1 - 2 * marge))
    return (f"<html><body style='margin:0'><div style='width:{grootte}px;height:{grootte}px;display:grid;"
            f"place-items:center;background:{achtergrond or 'transparent'}'>"
            f"<div style='width:{binnen}px;height:{binnen}px'>{svg}</div></div></body></html>")


def main() -> int:
    bron = MAP / "icoon.svg"
    svg = bron.read_text().replace("<svg ", "<svg width='100%' height='100%' ", 1)
    with sync_playwright() as p:
        browser = p.chromium.launch(**({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}))
        for naam, grootte, marge, achtergrond in UITVOER:
            pagina = browser.new_page(viewport={"width": grootte, "height": grootte})
            pagina.set_content(html(svg, grootte, marge, achtergrond))
            pagina.screenshot(path=str(MAP / naam), omit_background=achtergrond is None,
                              clip={"x": 0, "y": 0, "width": grootte, "height": grootte})
            pagina.close()
            print(f"{naam:<26} {grootte} px")
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
