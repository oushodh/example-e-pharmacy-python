"""The HTML. Every value goes through esc(). A None is left out, never shown as 0."""

from html import escape
from urllib.parse import quote

from .web import picture_type

NO_KEY = (
    '<p class="notice">Set <code>OUSHODH_API_KEY</code> in <code>.env</code>, then start again. Get a free key: '
    '<a href="https://app.oushodh.dev/keys">https://app.oushodh.dev/keys</a></p>'
)


def esc(value):
    return escape(str(value), quote=True)


def page(title, content, has_key):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{esc(title)}</title>
<link rel="stylesheet" href="/style.css">
<script type="module" src="/medicine-search.js"></script>
</head>
<body>
<header class="top"><a href="/">Shop</a><a href="/add">Add a product</a></header>
<main>
{"" if has_key else NO_KEY}
<h1>{esc(title)}</h1>
{content}
</main>
<footer>Not medical advice: the data describes medicines.</footer>
</body>
</html>"""


def money(amount, currency="BDT"):
    """Two decimals, and up to four when the price has them."""
    text = f"{amount:,.4f}"
    return f"{text[:-2]}{text[-2:].rstrip('0')} {currency}"


def stock_text(product):
    return f"{product['stock']} in stock" if product["stock"] > 0 else "Out of stock"


def list_page(products):
    rows = "".join(
        f'<li><a href="/products/{quote(p["sku"], safe="")}">{esc(p["title"])}</a><span>{money(p["price"])}</span>'
        f'<span class="quiet">{stock_text(p)}{", prescription needed" if p["needs_prescription"] else ""}</span></li>'
        for p in products
    )
    return f'<ul class="rows">{rows}</ul>'


def fact(name, value):
    return f"<div><dt>{esc(name)}</dt><dd>{esc(value)}</dd></div>" if value else ""


def price_rows(prices):
    """One row for each price that the API states, with its source."""

    def row(label, price):
        source = "DGDA price list" if price["source"] == "dgda" else "another source"
        amount = money(price["amount"], prices["currency"])
        return (
            f'<li><span>{esc(label)}</span><span>{esc(amount)}</span><span class="quiet">Source: {source}</span></li>'
        )

    rows = [row("One unit", prices["unit"])] if prices["unit"] else []
    rows += [row(f"One unit, {p['size']}" if p["size"] else "One unit", p) for p in prices["sizes"]]
    if strip := prices["strip"]:
        rows.append(row(f"Strip of {strip['units']:g}" if strip["units"] else "Strip", strip))
    rows += [row(p["label"], p) for p in prices["packs"]]
    return "".join(rows)


def picture(medicine):
    """The picture through this server's own route, or nothing when it is not a copy that Oushodh holds."""
    before, _, name = (medicine["product_image"] or "").rpartition("/")
    if not before.endswith("/v1/images") or not picture_type(name):
        return ""
    return f'<img class="picture" src="/images/{esc(name)}" alt="{esc(medicine["product_name"])}">'


def product_page(product, medicine):
    own = (
        '<dl class="facts">'
        + fact("Our price", money(product["price"]))
        + fact("Stock", stock_text(product))
        + fact("SKU", product["sku"])
        + (
            fact("Prescription", "Needed. This is our own rule for this product.")
            if product["needs_prescription"]
            else ""
        )
        + "</dl><h2>Medicine details</h2>"
    )
    if medicine is None:
        return f'{own}<p class="notice">Medicine details are not available right now.</p>'

    prices = price_rows(medicine["prices"])
    return (
        own
        + picture(medicine)
        + '<dl class="facts">'
        + fact("Medicine", medicine["product_name"])
        + fact("Generic name", medicine["generic_name"])
        + fact("Strength", medicine["strength"])
        + fact("Dosage form", medicine["dosage_form"])
        + fact("Manufacturer", (medicine["manufacturer"] or {}).get("name"))
        + fact("Pack", ", ".join(x for x in (medicine["size"], medicine["unit"]) if x))
        + "</dl>"
        + (f'<h2>MRP</h2><ul class="rows">{prices}</ul>' if prices else "")
    )


def add_page(values, errors):
    def wrong(name):
        return f' aria-invalid="true" aria-describedby="{name}-error"' if name in errors else ""

    def message(name):
        return f'<p class="error" id="{name}-error">{esc(errors[name])}</p>' if name in errors else ""

    def value(name):
        return esc(values.get(name, ""))

    def field(name, label, more):
        return (
            f'<div class="field"><label for="{name}">{label}</label>'
            f'<input id="{name}" name="{name}" value="{value(name)}" autocomplete="off" {more}{wrong(name)}>'
            f"{message(name)}</div>"
        )

    checked = " checked" if value("needs_prescription") else ""
    alert = '<p class="error" role="alert">The product is not saved. Check the marked fields.</p>' if errors else ""
    return f"""<form method="post" action="/products" novalidate>
{alert}
<div class="field" data-medicine-search>
<label for="medicine">Medicine</label>
<input id="medicine" name="medicine" value="{value("medicine")}" role="combobox" aria-expanded="false"
 aria-controls="medicine-list" aria-autocomplete="list" autocomplete="off" spellcheck="false" maxlength="100"
 {wrong("medicine")}>
<input type="hidden" name="uuid" value="{value("uuid")}">
<ul class="options" id="medicine-list" role="listbox" aria-label="Medicines" hidden></ul>
<p class="quiet" role="status"></p>
{message("medicine")}
</div>
{field("title", "Your name for the product", 'maxlength="120"')}
{field("sku", "SKU", 'maxlength="40"')}
{field("price", "Your price in BDT", 'inputmode="decimal"')}
{field("stock", "Stock", 'inputmode="numeric"')}
<label class="check"><input type="checkbox" name="needs_prescription" value="1"{checked}>
Needs a prescription (your own rule)</label>
<button type="submit">Save product</button>
</form>"""
