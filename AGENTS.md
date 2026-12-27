# Rules for AI tools

A Python starter shop for the Oushodh medicine API: uv, no web framework. Read `README.md` first.

- Call the API with the official SDK, `oushodh` (https://oushodh.dev/docs/sdks), through `client.py`. No own HTTP client and no own retries.
- `OUSHODH_API_KEY` stays on the server. Never send it to the browser, never log it.
- The browser calls this server only, for search and for pictures.
- Save `oushodh_uuid` and our own data. Never store or cache anything else from an answer.
- If an answer has another `uuid` than the one asked for, save the returned one.
- Leave out a `None`. Never show it as 0 or "N/A".
- Never show, compute or suggest a dose.
- An API price is an "MRP", with its source beside it.
- A page must open when the API is down. Keep `timeout=8.0` and `max_retries=0` for pages.
- Search: from 3 letters, 250 ms after the last one, 10 rows at most. Never page through the whole list: no `medicines()` or `manufacturers()`.
- Every value goes through `esc()` before it goes into HTML. A picture's file name is checked before it is asked for.
- Write "manufacturer". Fields are listed at https://oushodh.dev/docs/get-a-medicine: do not invent one.

Commands: `uv run --env-file .env shop serve`, `uv run pytest` (no network), `uvx ruff@0.17.4 check`.
