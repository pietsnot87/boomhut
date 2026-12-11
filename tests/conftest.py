import pytest

from app import create_app, gebruikers

WACHTWOORD = "geheim-genoeg"


@pytest.fixture()
def app(tmp_path):
    return create_app({"DATA": str(tmp_path), "TESTING": True, "SESSION_COOKIE_SECURE": False,
                       "WTF_CSRF_ENABLED": False})


@pytest.fixture()
def maak(app):
    """maak('Naam', 'inlognaam', 'lid') -> gebruikers-id, met wachtwoord WACHTWOORD."""
    def _maak(naam, inlognaam, rol="lid"):
        with app.test_request_context():
            gid, token = gebruikers.maak(naam, inlognaam, rol)
            gebruikers.zet_wachtwoord_via_link(token, WACHTWOORD, WACHTWOORD)
            return gid
    return _maak


def inloggen(client, inlognaam, wachtwoord=WACHTWOORD):
    return client.post("/inloggen", data={"inlognaam": inlognaam, "wachtwoord": wachtwoord})


@pytest.fixture()
def anoniem(app):
    return app.test_client()


@pytest.fixture()
def client(app, maak):
    """Ingelogd als beheerder."""
    maak("Henk Haan", "henk.haan", "beheerder")
    c = app.test_client()
    assert inloggen(c, "henk.haan").status_code == 302
    return c


@pytest.fixture()
def lid(app, maak):
    maak("Laura Lid", "laura", "lid")
    c = app.test_client()
    assert inloggen(c, "laura").status_code == 302
    return c
