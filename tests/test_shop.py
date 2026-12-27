import json
import threading
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import httpx
import pytest
from oushodh import APIConnectionError, OushodhError

from oushodh_shop.client import make_client
from oushodh_shop.db import create, find_product
from oushodh_shop.pages import money
from oushodh_shop.routes import dispatch
from oushodh_shop.web import serve

NAPA = "01a1ba6f-f4d6-7143-ac84-9376f520eef8"
ACE = "01a1ba6f-f258-7524-8967-572db5b736fc"
NO_PRICES = {"currency": "BDT", "unit": None, "sizes": [], "strip": None, "packs": []}
MEDICINE = {
    "uuid": NAPA,
    "product_name": "Napa 500 mg <b>Tablet</b>",
    "generic_name": "Paracetamol",
    "strength": "500 mg",
    "dosage_form": "Tablet",
    "manufacturer": {"id": 1, "name": "Beximco"},
    "size": None,
    "unit": None,
    "product_image": "http://api.test/v1/images/abc.jpg",
    "prices": {
        **NO_PRICES,
        "unit": {"amount": 1.2, "source": "dgda"},
        "strip": {"amount": 12, "units": 10, "source": "other"},
    },
}


class FakeClient:
    def __init__(self, fail=False, **changes):
        self.fail, self.medicine, self.calls = fail, {**MEDICINE, **changes}, []

    def answer(self, value, *call):
        self.calls.append(call)
        if self.fail:
            raise APIConnectionError("down")
        return value

    def search(self, q, *, limit):
        return self.answer({"items": [self.medicine], "total": 1}, "search", q, limit)

    def get_medicine(self, ref):
        return self.answer(self.medicine, "get", ref)

    def get_image(self, file):
        return self.answer(b"jpg", "image", file)


@pytest.fixture
def db(tmp_path):
    return create(str(tmp_path / "shop.db"))


def get(db, client, path):
    status, _, body = dispatch(db, client, "GET", path, {})
    return status, body.decode()


def test_list_comes_from_own_table(db):
    client = FakeClient()
    status, html = get(db, client, "/")
    assert status == 200 and "Napa 500 mg, strip" in html and "Out of stock" in html
    assert "25 in stock, prescription needed" in html
    assert client.calls == []


def test_product_page_shows_live_details_and_escapes(db):
    client = FakeClient()
    status, html = get(db, client, "/products/NAPA-500")
    assert status == 200 and client.calls == [("get", NAPA)]
    assert "Napa 500 mg &lt;b&gt;Tablet&lt;/b&gt;" in html and "<b>" not in html
    assert "<dt>Manufacturer</dt><dd>Beximco</dd>" in html and "12.00 BDT" in html
    assert '<span>One unit</span><span>1.20 BDT</span><span class="quiet">Source: DGDA price list</span>' in html
    assert '<span>Strip of 10</span><span>12.00 BDT</span><span class="quiet">Source: another source</span>' in html
    assert 'src="/images/abc.jpg"' in html and "api.test" not in html


def test_null_fields_are_left_out(db):
    client = FakeClient(generic_name=None, manufacturer=None, product_image=None, prices=NO_PRICES)
    _, html = get(db, client, "/products/NAPA-500")
    for left_out in ("Generic name", "Manufacturer", "Pack", "<img", "MRP", "None", "0.00"):
        assert left_out not in html.replace("12.00", "")


def test_api_error_falls_back_to_own_fields(db):
    status, html = get(db, FakeClient(fail=True), "/products/NAPA-500")
    assert status == 200 and "12.00 BDT" in html and "Medicine details are not available right now." in html


def test_without_a_key_the_pages_say_what_to_do(db):
    status, html = get(db, None, "/products/NAPA-500")
    assert status == 200 and "12.00 BDT" in html
    assert "Set <code>OUSHODH_API_KEY</code> in <code>.env</code>, then start again" in html
    assert get(db, None, "/search?q=napa")[0] == 503


def test_merged_medicine_saves_the_returned_uuid(db):
    get(db, FakeClient(uuid=ACE), "/products/SECLO-20")
    assert find_product(db, "SECLO-20")["oushodh_uuid"] == ACE


def test_search_asks_for_10_rows_and_refuses_short_text(db):
    client = FakeClient(manufacturer=None)
    status, body = get(db, client, "/search?q=nap")
    assert status == 200 and client.calls == [("search", "nap", 10)]
    row = {"uuid": NAPA, "product_name": MEDICINE["product_name"], "generic_name": "Paracetamol", "manufacturer": None}
    assert json.loads(body) == {"items": [row]}
    assert get(db, client, "/search?q=na")[0] == 400 and len(client.calls) == 1
    assert get(db, FakeClient(fail=True), "/search?q=nap")[0] == 502


def test_pictures_pass_through_and_a_bad_name_is_refused(db):
    client = FakeClient()
    assert dispatch(db, client, "GET", "/images/abc.jpg", {}) == (200, {"Content-Type": "image/jpeg"}, b"jpg")
    client.calls = []
    for bad in ("a%2Fb.jpg", "..%2Fa.jpg", "a%20b.jpg", "a.jpg%0A", "a.svg", ""):
        assert get(db, client, f"/images/{bad}")[0] == 404, bad
    assert client.calls == []


def test_form_saves_a_product_and_refuses_bad_ones(db):
    good = {"uuid": NAPA, "medicine": "Napa", "sku": "new-1", "title": "New <i>one</i>", "price": "5.50", "stock": "3"}

    def post(values, origin="http://shop.test"):
        headers = {"Origin": origin, "Host": "shop.test"}
        status, answer, body = dispatch(db, None, "POST", "/products", headers, urlencode(values).encode())
        return status, answer.get("Location"), body.decode()

    status, _, html = post({**good, "uuid": "x", "price": "free"})
    assert status == 422 and "Pick a medicine from the list." in html and "New &lt;i&gt;one&lt;/i&gt;" in html
    assert post(good, "https://elsewhere.test")[0] == 403 and post(good, "null")[0] == 403
    assert find_product(db, "new-1") is None

    assert post(good)[:2] == (303, "/products/new-1")
    assert tuple(find_product(db, "new-1")) == ("new-1", "New <i>one</i>", NAPA, 5.5, 3, 0)
    assert "Another product has this SKU." in post(good)[2]


def test_unknown_pages_are_404(db):
    assert get(db, FakeClient(), "/products/nope")[0] == 404
    assert get(db, FakeClient(), "/static/../cli.py")[0] == 404


def test_money_keeps_small_amounts():
    assert [money(x) for x in (1.2, 1200, 0.375)] == ["1.20 BDT", "1,200.00 BDT", "0.375 BDT"]


def test_without_a_key_there_is_no_client(monkeypatch):
    monkeypatch.setenv("OUSHODH_API_KEY", "")
    assert make_client() is None


@pytest.mark.parametrize(("status", "code"), [(500, "internal"), (429, "rate_limited"), (429, "quota_exceeded")])
def test_a_page_never_waits_for_a_retry_and_the_log_has_no_key(monkeypatch, caplog, status, code):
    monkeypatch.setenv("OUSHODH_API_KEY", "test-key")
    calls = []

    def api(request):
        calls.append(request)
        headers = {"Retry-After": "40", "X-Request-Id": "req-1"}
        return httpx.Response(status, json={"error": {"code": code, "message": "no"}}, headers=headers)

    with pytest.raises(OushodhError):
        make_client(httpx.MockTransport(api)).get_medicine(NAPA)
    assert len(calls) == 1
    assert f"{status} {code} request req-1" in caplog.text and "test-key" not in caplog.text


def test_server_sends_the_files_limits_the_body_and_hides_a_crash():
    def app(method, target, headers, body):
        if target == "/crash":
            raise RuntimeError("secret")
        return dispatch(None, None, method, target, headers, body)

    server = serve("127.0.0.1", 0, app)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        for file in ("/style.css", "/medicine-search.js"):
            with urlopen(base + file) as res:
                assert res.status == 200 and res.headers["X-Content-Type-Options"] == "nosniff"
        with pytest.raises(HTTPError) as error:
            urlopen(base + "/crash")
        assert error.value.code == 500 and b"secret" not in error.value.read()
        with pytest.raises(HTTPError) as error:
            urlopen(Request(base + "/products", headers={"Content-Length": "70000"}, method="POST"))
        assert error.value.code == 413
    finally:
        server.shutdown()
        server.server_close()
