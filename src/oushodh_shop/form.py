"""Checks what the browser sent with the "Add a product" form."""

import re
from urllib.parse import parse_qs

FIELDS = ("uuid", "medicine", "title", "sku", "price", "stock", "needs_prescription")
UUID = r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}"


def read_form(body):
    """Returns (values, errors, product). The product is None when a field has an error."""
    sent = parse_qs(body.decode(errors="replace"))
    values = {name: sent.get(name, [""])[0].strip() for name in FIELDS}
    errors = {}

    if not re.fullmatch(UUID, values["uuid"]):
        errors["medicine"] = "Pick a medicine from the list."
    if not 1 <= len(values["title"]) <= 120:
        errors["title"] = "Write a name of 1 to 120 characters."
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,39}", values["sku"]):
        errors["sku"] = "Use 1 to 40 letters, numbers, dots, dashes or underscores. Start with a letter or a number."
    if not re.fullmatch(r"\d{1,7}(\.\d{1,2})?", values["price"]):
        errors["price"] = "Write a price such as 12 or 12.50."
    if not re.fullmatch(r"\d{1,7}", values["stock"]):
        errors["stock"] = "Write a whole number, 0 or more."

    if errors:
        return values, errors, None
    product = {
        **values,
        "price": float(values["price"]),
        "stock": int(values["stock"]),
        "needs_prescription": int(bool(values["needs_prescription"])),
    }
    return values, errors, product
