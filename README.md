# Oushodh starter: e-pharmacy product catalogue (Python)

A small shop in plain Python, without a web framework, that keeps your own price and stock and reads the medicine details
from the Oushodh API when a product page opens.

## Start in 3 steps

You need [uv](https://docs.astral.sh/uv/). It finds Python 3.10 or newer, or downloads it.

1. Get the code and make your `.env` file.

   ```sh
   git clone https://github.com/oushodh/example-e-pharmacy-python.git
   cd example-e-pharmacy-python
   cp .env.example .env
   ```

2. Get a free key at https://app.oushodh.dev/keys and put it in `.env`, after `OUSHODH_API_KEY=`.

3. Start the shop, then open http://127.0.0.1:8080. The first start also installs the packages.

   ```sh
   uv run --env-file .env shop serve
   ```

The first start adds four products. Without a key the shop still starts, and its pages say what to do.

## What you get

| Route | What it does |
|---|---|
| `GET /` | Your products, from your own table. |
| `GET /add` | A form with a search box that picks the medicine. |
| `POST /products` | Saves the medicine `uuid` with your SKU, name, price, stock and prescription rule. |
| `GET /products/NAPA-500` | Your price and stock, then the medicine details, read again each time the page opens. |
| `GET /search?q=napa` | Search for the box: 3 letters or more, 10 rows at most. |
| `GET /images/{file}` | Passes a medicine picture on to the browser. |

There is no cart, no payment and no sign-in.

## How it works

- **The SDK makes the calls.** The app uses `oushodh` (https://oushodh.dev/docs/sdks), with one client in `client.py`.
- **The key stays on the server**, in `OUSHODH_API_KEY`. The browser talks to this server only, for pictures too.
- **IDs are saved, answers are not.** The `products` table holds `oushodh_uuid` beside your own data. When two records
  were merged, the API answers with another `uuid`, and the shop saves that one. `needs_prescription` is your own rule:
  the API has no such field.
- **Details are read live.** A field that is `null` is left out. Each MRP has its source beside it.
- **Errors.** When the API cannot answer, the page shows your own fields. The log has the status, the error code and the
  `X-Request-Id`.
- **A page does not wait long.** By default the SDK tries again after a `5xx`, a network error or a `429 rate_limited`,
  and waits the whole `Retry-After`, which can be a minute. A person is waiting for the page, so this app sets
  `timeout=8.0` and `max_retries=0`: one try, then your own fields. A command that nobody waits for should keep the
  retries on.
- **Every value is escaped** before it goes into HTML, and a form that another site sends is refused.

## Where to change things

The files are in `src/oushodh_shop/`.

| I want to… | File |
|---|---|
| Change the timeout, the retries or the log | `client.py` |
| Add a route, or change what a search row holds | `routes.py` |
| Add a column, or use another database | `db.py` |
| Change what the form checks | `form.py` |
| Change a page | `pages.py` |
| Change the search box | `static/medicine-search.js` |
| Change the colours and the layout | `static/style.css` |

## Tests

```sh
uv run pytest                  # no network and no key: a fake stands in for the API
uvx ruff@0.17.4 check          # style, and common mistakes
```

## Put it online

Set these variables on the server:

| Variable | Meaning |
|---|---|
| `OUSHODH_API_KEY` | Required. Use the key of a production app for live traffic. |
| `SHOP_DB` | The SQLite file, on a disk that is kept when the app restarts. Default `shop.db` in this folder. |
| `PORT` | Optional. Default `8080`. |
| `HOST` | Optional. Default `127.0.0.1`, for a proxy on the same machine. Use `0.0.0.0` when the proxy is on another one. |
| `OUSHODH_BASE_URL` | Optional. Default `https://api.oushodh.dev`. |

Then run:

```sh
uv run --frozen --no-dev shop serve
```

Three things to do first:

- This starter has no sign-in. Put your own in front of `/add` and `POST /products`, or anyone can add a product.
- `/search` spends your requests. Limit how often one visitor can call it.
- It uses Python's own `http.server`, which Python does not recommend for production. Keep it behind an HTTPS proxy that
  passes the `Host` header on (the form check compares it with `Origin`), or call `dispatch()` in `routes.py` from the
  web framework you use.

## Limits

- How many requests a plan has: https://oushodh.dev/docs/rate-limits
- What you may store: https://oushodh.dev/docs/what-you-may-store

## Links

- This example: https://oushodh.dev/docs/integration/e-pharmacy
- Integration guide: https://oushodh.dev/docs/integration
- The SDK: https://oushodh.dev/docs/sdks
- Error codes: https://oushodh.dev/docs/errors
- Terms of use: https://oushodh.dev/terms-of-use

Not medical advice: the data describes medicines.
