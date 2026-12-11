"""Beheerscript: de noodingang via de terminal (vast besluit bij G).

Gebruik in de map van de app (`app` is de naam van de dienst in docker-compose.yml, niet de appnaam):
    docker compose exec app python -m app.beheer accounts
    docker compose exec app python -m app.beheer beheerder-maken "Henk Haan" henk.haan
    docker compose exec app python -m app.beheer account-maken "Gijs Haan" gijs kind   # Boomhut: kind, lid of beheerder
    docker compose exec app python -m app.beheer link henk.haan        # nieuwe uitnodigings-/herstellink
    docker compose exec app python -m app.beheer toelaten henk.haan     # geblokkeerd account weer toelaten
    docker compose exec app python -m app.beheer gedeelde-login         # vinkje gedeelde login: link voor het wachtwoord
    docker compose exec app python -m app.beheer backup                 # nu een kopie van de database maken

De link is 7 dagen geldig en werkt één keer. Zet BASIS_URL in .env, dan krijg je een volledige link.
"""
import sys

from . import backup, config, create_app, gebruikers
from .activiteit import log
from .meldingen import Fout


def _link(app, token: str) -> str:
    return (app.config.get("BASIS_URL") or "<adres van de app>") + f"/welkom/{token}"


def main(argv: list[str]) -> int:
    app = create_app()
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    opdracht, rest = argv[0], argv[1:]
    with app.test_request_context():
        try:
            if opdracht == "accounts":
                for gb in gebruikers.alle():
                    status = "actief" if gb["actief"] else "GEBLOKKEERD"
                    ww = "" if gb["wachtwoord_hash"] else "  (nog geen wachtwoord)"
                    print(f"{gb['id']:>4}  {gb['inlognaam']:<24} {gb['rol']:<12} {status}{ww}  {gb['naam']}")
            elif opdracht == "beheerder-maken" and len(rest) == 2:
                gid, token = gebruikers.maak(rest[0], rest[1], "beheerder")
                log("beheerder gemaakt via beheerscript", "gebruiker", gid, gebruiker_id=None)
                print(f"Beheerder {rest[1]} gemaakt. Laat diegene deze link openen:\n{_link(app, token)}")
            elif opdracht == "account-maken" and len(rest) == 3:
                gid, token = gebruikers.maak(rest[0], rest[1], rest[2])
                log("account gemaakt via beheerscript", "gebruiker", gid, gebruiker_id=None)
                rol = gebruikers.ROL_NAAM.get(rest[2], rest[2])
                print(f"{rol} {rest[1]} gemaakt. Open deze link en kies een wachtwoord:\n{_link(app, token)}")
            elif opdracht == "link" and len(rest) == 1:
                gb = gebruikers.op_inlognaam(rest[0])
                if gb is None:
                    raise Fout(f"Geen account met inlognaam {rest[0]}.")
                if not gb["actief"]:
                    raise Fout("Dit account is geblokkeerd. Laat het eerst weer toe.")
                token = gebruikers.nieuwe_link(gb["id"])
                log("link gemaakt via beheerscript", "gebruiker", gb["id"], gebruiker_id=None)
                print(f"Link voor {gb['naam']} (7 dagen, één keer):\n{_link(app, token)}")
            elif opdracht == "gedeelde-login":
                gb = gebruikers.op_inlognaam(gebruikers.GEDEELD)
                if gb is None:
                    gid, token = gebruikers.maak(config.APP_NAAM, gebruikers.GEDEELD, "beheerder")
                else:
                    gid, token = gb["id"], gebruikers.nieuwe_link(gb["id"])
                log("link voor gedeelde login via beheerscript", "gebruiker", gid, gebruiker_id=None)
                print(f"Open deze link en kies het gezamenlijke wachtwoord (7 dagen, één keer):\n{_link(app, token)}")
            elif opdracht == "backup":
                pad = backup.maak(app, forceer=True)
                print(f"Kopie gemaakt: {pad}")
            elif opdracht == "toelaten" and len(rest) == 1:
                gb = gebruikers.op_inlognaam(rest[0])
                if gb is None:
                    raise Fout(f"Geen account met inlognaam {rest[0]}.")
                gebruikers.zet_actief(gb["id"], True)
                log("weer toegelaten via beheerscript", "gebruiker", gb["id"], gebruiker_id=None)
                print(f"{gb['naam']} is weer toegelaten.")
            else:
                print(__doc__)
                return 2
        except Fout as e:
            print(f"Fout: {e}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
