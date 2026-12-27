"""The routes. client is None when there is no key."""

from urllib.parse import parse_qs, unquote, urlsplit

from oushodh import OushodhError

from . import pages
from .db import add_product, find_product, list_products, save_uuid
from .form import read_form
from .web import log, picture_type, redirect, same_site, send, send_html, send_json, static_file

# ValueError: an answer that is not JSON, or a key with letters that a header cannot hold.
API_ERRORS = (OushodhError, ValueError)


def search(client, q):
    if not 3 <= len(q) <= 100:
        return send_json(400, {"error": "Type 3 to 100 letters."})
    if client is None:
        error = "Search needs an API key. Set OUSHODH_API_KEY in .env, then start again."
        return send_json(503, {"error": error})
    try:
        answer = client.search(q, limit=10)
    except API_ERRORS as error:
        log.warning("search failed: %s", error)
        return send_json(502, {"error": "Search is not available right now. Try again in a minute."})
    items = [
        {
            "uuid": m["uuid"],
            "product_name": m["product_name"],
            "generic_name": m["generic_name"],
            "manufacturer": (m["manufacturer"] or {}).get("name"),
        }
        for m in answer["items"]
    ]
    return send_json(200, {"items": items})


def read_details(db, client, product):
    """Reads the medicine again each time. None when the API cannot answer: the page then shows our own fields."""
    if client is None:
        return None
    try:
        medicine = client.get_medicine(product["oushodh_uuid"])
    except API_ERRORS as error:
        log.warning("details for %s unavailable: %s", product["sku"], error)
        return None
    # Two records were merged: the old uuid still works, but the returned one is the one to keep.
    if medicine["uuid"] != product["oushodh_uuid"]:
        save_uuid(db, product["sku"], medicine["uuid"])
    return medicine


def dispatch(db, client, method, target, headers, body=b""):
    url = urlsplit(target)
    path = unquote(url.path)

    def show(status, title, content=""):
        return send_html(status, pages.page(title, content, client is not None))

    if method == "POST":
        if path != "/products":
            return show(404, "Page not found")
        if not same_site(headers):
            return show(403, "This form came from another site")
        values, errors, product = read_form(body)
        if product and not add_product(db, product):
            errors["sku"] = "Another product has this SKU."
        if errors:
            return show(422, "Add a product", pages.add_page(values, errors))
        return redirect(f"/products/{product['sku']}")

    if path == "/":
        return show(200, "Shop", pages.list_page(list_products(db)))
    if path == "/add":
        return show(200, "Add a product", pages.add_page({}, {}))
    if path == "/search":
        return search(client, parse_qs(url.query).get("q", [""])[0].strip())
    if path.startswith("/images/"):
        name = path.removeprefix("/images/")
        kind = picture_type(name)
        if kind and client:
            try:
                return send(200, kind, client.get_image(name))
            except API_ERRORS as error:
                log.warning("picture %s unavailable: %s", name, error)
        return show(404, "No picture")
    if path.startswith("/products/"):
        product = find_product(db, path.removeprefix("/products/"))
        if product:
            return show(200, product["title"], pages.product_page(product, read_details(db, client, product)))
    return static_file(path) or show(404, "Page not found")
