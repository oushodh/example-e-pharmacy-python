"""HTML for the two pages. Every value goes through esc(). A null field is left out, never shown as 0."""

from html import escape


def esc(value):
    return escape(str(value), quote=True)


def layout(title, body):
    return (
        "<!doctype html><html lang=en><head><meta charset=utf-8>"
        "<meta name=viewport content='width=device-width,initial-scale=1'>"
        f"<title>{esc(title)}</title></head><body><main>{body}</main></body></html>"
    )


def money(row):
    return f"{row['price']:.2f} BDT"


def stock_text(row):
    return f"{row['stock']} in stock" if row["stock"] > 0 else "Out of stock"


def list_page(rows):
    items = "".join(
        f"<li><a href='/products/{esc(r['sku'])}'>{esc(r['title'])}</a> "
        f"{esc(money(r))}, {esc(stock_text(r))}"
        f"{', prescription needed' if r['needs_prescription'] else ''}</li>"
        for r in rows
    )
    return layout("Catalogue", f"<h1>Catalogue</h1><ul>{items}</ul>")


def amount(a, currency):
    return f"{a['amount']:g} {currency}"


def price_lines(prices):
    """One line for each price the API gives, with its source. A missing price gives no line."""
    if not prices:
        return []
    cur = prices.get("currency") or ""
    out = []
    if prices.get("unit"):
        out.append(f"Unit: {amount(prices['unit'], cur)} ({prices['unit']['source']})")
    for s in prices.get("sizes") or []:
        out.append(f"{s['size'] + ': ' if s.get('size') else ''}{amount(s, cur)} ({s['source']})")
    if prices.get("strip"):
        units = f", {prices['strip']['units']:g} units" if prices["strip"].get("units") is not None else ""
        out.append(f"Strip: {amount(prices['strip'], cur)}{units} ({prices['strip']['source']})")
    for p in prices.get("packs") or []:
        out.append(f"{p['label']}: {amount(p, cur)} ({p['source']})")
    return out


def detail_rows(m):
    size = " ".join(str(x) for x in (m.get("size"), m.get("unit")) if x)
    pairs = [
        ("Generic", m.get("generic_name")), ("Strength", m.get("strength")), ("Form", m.get("dosage_form")),
        ("Maker", (m.get("manufacturer") or {}).get("name")), ("Size", size or None),
    ]
    return "".join(f"<tr><th>{k}</th><td>{esc(v)}</td></tr>" for k, v in pairs if v)


def product_page(row, medicine):
    own = (
        f"<p>Our price: {esc(money(row))}. {esc(stock_text(row))}.</p>"
        + ("<p>A prescription is needed for this product.</p>" if row["needs_prescription"] else "")
    )
    if medicine is None:
        body = f"<h1>{esc(row['title'])}</h1>{own}<p>Medicine details are not available right now.</p>"
        return layout(row["title"], body)

    image = medicine.get("product_image")
    img = f"<img src='{esc(image)}' alt='' width=160>" if image and image.startswith(("http://", "https://")) else ""
    prices = "".join(f"<li>{esc(line)}</li>" for line in price_lines(medicine.get("prices")))
    body = (
        f"<h1>{esc(medicine['product_name'])}</h1>{img}<table>{detail_rows(medicine)}</table>"
        + (f"<h2>Reference prices</h2><ul>{prices}</ul>" if prices else "")
        + f"<h2>{esc(row['title'])}</h2>{own}"
    )
    return layout(medicine["product_name"], body)
