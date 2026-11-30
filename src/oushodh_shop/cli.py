"""shop serve: a small HTML catalogue."""

import logging
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

from oushodh import Oushodh, OushodhError

from . import pages
from .db import connect

DEFAULT_BASE_URL = "https://api.oushodh.dev"
log = logging.getLogger("shop")


def make_client():
    """The key comes from OUSHODH_API_KEY and stays on the server. The browser never sees it."""
    return Oushodh(base_url=os.environ.get("OUSHODH_BASE_URL") or DEFAULT_BASE_URL, timeout=10.0)


def render(db, client, path):
    parts = [unquote(p) for p in urlparse(path).path.strip("/").split("/")]
    if parts == [""]:
        return 200, pages.list_page(db.execute("SELECT * FROM products ORDER BY title").fetchall())
    if len(parts) == 2 and parts[0] == "products":
        row = db.execute("SELECT * FROM products WHERE sku = ?", (parts[1],)).fetchone()
        if row is not None:
            try:
                medicine = client.get_medicine(row["oushodh_uuid"])  # read live each time, never saved
            except OushodhError as error:
                log.warning("get_medicine failed for %s (status %s, code %s): own fields only", row["sku"], error.status, error.code)
                medicine = None
            return 200, pages.product_page(row, medicine)
    return 404, pages.layout("Not found", "<h1>Not found</h1>")


def make_handler(db_path, client):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            db = connect(db_path)
            try:
                status, html = render(db, client, self.path)
            finally:
                db.close()
            data = html.encode()
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, fmt, *args):
            log.info(fmt, *args)

    return Handler


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] != ["serve"]:
        print("usage: shop serve", file=sys.stderr)
        return 2
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    port = int(os.environ.get("PORT") or 8080)
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(os.environ.get("SHOP_DB") or "shop.db", make_client()))
    print(f"Shop listening on http://127.0.0.1:{port}")
    server.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
