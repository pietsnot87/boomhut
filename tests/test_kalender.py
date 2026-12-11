"""Kalender (0.12.0, uit Scrobble Road). Randen: jaargrens, ISO-week 53, zomertijd, 29 februari."""
from datetime import date, datetime

from app import kalender, tijd
from app.kalender import uit_sleutel

NU = datetime(2026, 11, 18, 12, 0, tzinfo=tijd.ZONE)


def k(tekst):
    return uit_sleutel(tekst, nu=NU)


def test_sleutels_heen_en_terug():
    for s in ("2024", "2024-lente", "2025-winter", "2024-03", "2024-W11", "2024-03-12", "2020-W53"):
        assert k(s).sleutel == s
    assert k("2024-03").naam == "maart 2024" and k("2024-W11").naam == "week 11 van 2024"
    assert k("2024-03-12").naam == "dinsdag 12 maart 2024" and k("2025-winter").naam == "winter 2025–2026"
    assert k("2024-lente").naam == "lente 2024" and k("2024-W11").bereik == "2024-03-11 t/m 2024-03-17"


def test_ongeldig_of_buiten_bereik():
    for s in ("", "2024-13", "2023-02-29", "2025-W53", "2024-W00", "2024-voorjaar", "24-03", "1999", "2027",
              "2026-12", "2026-11-19", "2026-W48", "maart-2024", "2024-3"):
        assert k(s) is None, s
    assert k("2026-11-18").lopend(NU) and k("2026-W47").lopend(NU) and not k("2026-10").lopend(NU)


def test_schrikkeldag():
    assert k("2024-02-29").volgende().sleutel == "2024-03-01"
    assert k("2024-02").dagen == 29 and k("2023-02").dagen == 28
    assert k("2023-winter").dagen == 31 + 31 + 29                                    # dec 2023 + jan/feb 2024


def test_jaargrens_en_iso_weken():
    assert k("2024-12-31").volgende().sleutel == "2025-01-01" and k("2025-01").vorige().sleutel == "2024-12"
    assert k("2024-W52").volgende().sleutel == "2025-W01"                           # 2024 heeft 52 weken
    assert k("2025-W01").eerste == date(2024, 12, 30)                               # week 1 begint in december
    assert k("2020-W53").volgende().sleutel == "2021-W01" and k("2021-W01").vorige().sleutel == "2020-W53"
    assert kalender.rond("week", datetime(2021, 1, 3, tzinfo=tijd.ZONE)).sleutel == "2020-W53"   # zondag


def test_seizoenen_en_winter_over_de_jaargrens():
    assert kalender.rond("seizoen", datetime(2026, 1, 15, tzinfo=tijd.ZONE)).sleutel == "2025-winter"
    assert kalender.rond("seizoen", datetime(2025, 12, 1, tzinfo=tijd.ZONE)).sleutel == "2025-winter"
    assert k("2025-winter").volgende().sleutel == "2026-lente" and k("2024-lente").vorige().sleutel == "2023-winter"
    assert [m.sleutel for m in k("2025-winter").delen()] == ["2025-12", "2026-01", "2026-02"]
    assert [s.sleutel for s in k("2024").seizoenen()] == ["2024-lente", "2024-zomer", "2024-herfst", "2024-winter"]


def test_delen():
    assert len(k("2024").delen()) == 12 and k("2024").delen()[0].sleutel == "2024-01"
    assert [d.sleutel for d in k("2024-W11").delen()][::6] == ["2024-03-11", "2024-03-17"]
    assert len(k("2024-02").delen()) == 29 and k("2024-03-12").delen() == []


def test_zomertijd():
    # 2024-03-31: klok van 02:00 naar 03:00 (23 uur); 2024-10-27: van 03:00 naar 02:00 (25 uur)
    assert k("2024-03-31").eind_ts - k("2024-03-31").begin_ts == 23 * 3600
    assert k("2024-10-27").eind_ts - k("2024-10-27").begin_ts == 25 * 3600
    assert k("2024-03-31").begin.utcoffset().seconds == 3600 and k("2024-04-01").begin.utcoffset().seconds == 7200


def test_eerste_jaar_instelbaar():
    assert k("2003") is not None and uit_sleutel("2003", eerste_jaar=2005, nu=NU) is None


def test_stijlgids_bladert(client):
    h = client.get("/beheer/stijlgids?sg_kalender=2024-03").get_data(as_text=True)
    assert "maart 2024" in h and "sg_kalender=2024-02" in h and "sg_kalender=2024-04" in h
    assert "sg_kalender=2024-W13" in h and "sg_kalender=2024-lente" in h            # wisselen: laatste dag van maart
    h = client.get("/beheer/stijlgids").get_data(as_text=True)                      # standaard: deze maand
    assert kalender.rond("maand", tijd.nu()).naam in h and 'bladeren__pijl--uit' in h
