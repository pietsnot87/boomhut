"""Twee kolommen (0.28.0): onder elkaar op de telefoon, naast elkaar vanaf 900 px."""


def test_tweekolom_css_en_stijlgids(client):
    css = open("app/static/stijl.css", encoding="utf-8").read()
    assert ".tweekolom { display: grid;" in css and ".tweekolom--gelijk" in css
    breed = css.split("@media (min-width: 900px) {\n  .tweekolom {")[1].split("}")[0]
    assert "grid-template-columns" in breed
    html = client.get("/beheer/stijlgids").get_data(as_text=True)
    assert 'id="tweekolom"' in html and 'class="tweekolom"' in html
