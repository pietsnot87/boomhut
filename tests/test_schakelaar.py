"""0.12.1: schakelaar die meteen opslaat."""


def test_stijlgids(client):
    h = client.get("/beheer/stijlgids").get_data(as_text=True)
    assert 'class="schakelaar-direct"' in h and "data-auto-verstuur" in h and 'name="sg_direct" value="1" checked' in h
    h = client.get("/beheer/stijlgids?sg_direct_veld=1").get_data(as_text=True)
    assert 'name="sg_direct" value="1">' in h                                  # uit: niet aangevinkt


def test_script_kent_schakelaar():
    js = open("app/static/app.js", encoding="utf-8").read()
    assert 'e.target.closest(".schakelaar")' in js


def test_script_blijft_op_plek():
    """0.12.2: dezelfde pagina met andere keuze = zelfde hoogte; kop, onderbalk en #anker niet."""
    js = open("app/static/app.js", encoding="utf-8").read()
    assert "\"app-blijf\"" in js and "[data-blijf]" in js and '".kop, .onderbalk"' in js
