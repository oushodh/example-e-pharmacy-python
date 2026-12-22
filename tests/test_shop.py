import pytest
from oushodh import APIConnectionError

from oushodh_shop.cli import render
from oushodh_shop.db import connect

MEDICINE = {
    "product_name": "Napa 500 mg <b>Tablet</b>", "generic_name": "Paracetamol", "strength": "500 mg",
    "dosage_form": "Tablet", "manufacturer": {"id": 1, "name": "Beximco"}, "size": None, "unit": None,
    "product_image": "http://img.test/a.jpg",
    "prices": {"currency": "BDT", "unit": {"amount": 1.2, "source": "dgda"}, "sizes": [], "strip": None, "packs": []},
}


class FakeClient:
    def __init__(self, fail=False, medicine=MEDICINE):
        self.fail, self.medicine = fail, medicine

    def get_medicine(self, ref):
        if self.fail:
            raise APIConnectionError("down")
        return self.medicine


@pytest.fixture
def db(tmp_path):
    return connect(str(tmp_path / "shop.db"))


def test_list_comes_from_own_table(db):
    status, html = render(db, None, "/")  # no client: the list never calls the API
    assert status == 200 and "Napa 500 mg, strip" in html and "prescription needed" in html
    assert "Out of stock" in html


def test_product_page_shows_live_details_and_escapes(db):
    status, html = render(db, FakeClient(), "/products/NAPA-500")
    assert status == 200
    assert "Napa 500 mg &lt;b&gt;Tablet&lt;/b&gt;" in html and "<b>" not in html
    assert "<th>Maker</th><td>Beximco</td>" in html
    assert "Unit: 1.2 BDT (dgda)" in html and "12.00 BDT" in html
    assert "<img src='http://img.test/a.jpg'" in html


def test_null_fields_are_left_out(db):
    status, html = render(db, FakeClient(medicine={**MEDICINE, "generic_name": None, "manufacturer": None, "product_image": None, "prices": {"currency": "BDT", "unit": None, "sizes": [], "strip": None, "packs": []}}), "/products/NAPA-500")
    assert "Generic" not in html and "Maker" not in html and "<img" not in html and "Reference prices" not in html and ">0<" not in html


def test_api_error_falls_back_to_own_fields(db):
    status, html = render(db, FakeClient(fail=True), "/products/NAPA-500")
    assert status == 200 and "Napa 500 mg, strip" in html and "not available right now" in html


def test_unknown_sku_is_404(db):
    assert render(db, FakeClient(), "/products/nope")[0] == 404
