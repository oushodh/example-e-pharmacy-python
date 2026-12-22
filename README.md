# Oushodh example: e-pharmacy catalogue

This example is a small online pharmacy catalogue. The store keeps its own products in SQLite: SKU, own price,
stock and its own prescription rule, with the medicine `uuid` as the link to Oushodh. The server renders HTML. A
product page reads the medicine from Oushodh when the page is opened and shows its name, generic, strength, form,
maker, size, reference prices with their source, and picture.

This is an example, not production software. It has no cart, login or payment. The data describes medicines. It is
not medical advice.

## Rules it shows

- The key stays on the server. It is read from `OUSHODH_API_KEY`. The browser gets HTML from this server only.
- Store IDs, not answers. `products` holds the `uuid`, your own title, price, stock and `needs_prescription`. No
  generic, MRP, strength or brand from the API is saved anywhere.
- `needs_prescription` is the store's own rule. The API has no such field.
- Read details live. `GET /products/:sku` calls Get a medicine each time the page opens.
- A null field is left out of the page. It is never shown as 0.
- Errors. If the API fails or times out, the page shows your own fields and says the details are not available,
  and the error is logged. The SDK waits and retries on `429 rate_limited` by itself (`max_retries`, default 2).
  A used-up daily or monthly limit is not retried.
- All output is escaped.

## Setup

You need [uv](https://docs.astral.sh/uv/) and Python 3.10 or newer. `uv run` installs the pinned packages the first time.

```sh
export OUSHODH_API_KEY=oush_...    # a free test key from https://app.oushodh.dev/sign-up
# optional: export OUSHODH_BASE_URL=http://localhost:8789
```

| Variable | Meaning |
|---|---|
| `OUSHODH_API_KEY` | Your key. Required. Keep it on the server. |
| `OUSHODH_BASE_URL` | Optional. Default `https://api.oushodh.dev`. |
| `SHOP_DB` | Optional. SQLite file. Default `shop.db`. |
| `PORT` | Optional. Default `8080`. |

`.env.example` lists them. The program does not read `.env` files: export the variables in your shell.
The database is created and seeded on first use with four products (uuids taken from the migration example's result).

## Run

```sh
uv run shop serve
```

Open http://127.0.0.1:8080/. `GET /` lists the products from your table. `GET /products/NAPA-500` shows one product.

## Tests

```sh
uv run pytest
```

The tests use a fake client in place of the SDK. They need no network and no key.

## Links

- Integration guide: https://oushodh.dev/docs/integration
- E-pharmacy: https://oushodh.dev/docs/integration/e-pharmacy
- Terms of use: https://oushodh.dev/terms-of-use
- The SDK: https://github.com/oushodh/oushodh-python

## Licence

MIT. See [LICENSE](LICENSE).
