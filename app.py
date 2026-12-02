# Digital Library Management System - website
# Run:  python app.py     then open  http://localhost:5000
# Needs only Python 3.8+. database/library.db is created automatically on first run.
import os
import sqlite3
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlsplit

import db as dbm
from actions import act
from pages import PAGES

# Online hosts (Render etc.) give the port in the PORT variable; on your laptop it stays 5000
PORT = int(os.environ.get("PORT", 5000))
HOST = "0.0.0.0" if "PORT" in os.environ else "127.0.0.1"


class App(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/static/style.css":
            return self.send_css()
        if url.path not in PAGES:
            return self.send_error(404)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        title, page = PAGES[url.path]
        conn = dbm.connect()
        try:
            content = page(conn, q)
        finally:
            conn.close()
        nav = "".join(f"<a href='{p}' class='{'on' if p == url.path else ''}'>{t}</a>"
                      for p, (t, _) in PAGES.items())
        note = ""
        for key, css in (("ok", "msg"), ("error", "msg err")):
            if key in q:
                note = f"<div class='{css}'>{escape(q[key])}</div>"
        html = (f"<!doctype html><meta charset='utf-8'>"
                f"<meta name='viewport' content='width=device-width'><title>{title} - Library</title>"
                f"<link rel='stylesheet' href='/static/style.css'><header><h1>Digital Library Management System</h1><nav>{nav}</nav></header>"
                f"<main>{note}<h2>{title}</h2>{content}</main>").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html)))
        self.end_headers()
        self.wfile.write(html)

    def send_css(self):
        with open(os.path.join(dbm.BASE, "static", "style.css"), "rb") as f:
            css = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "text/css; charset=utf-8")
        self.send_header("Content-Length", str(len(css)))
        self.end_headers()
        self.wfile.write(css)

    def do_POST(self):
        # Reject forms submitted from other websites
        origin = self.headers.get("Origin")
        if origin and urlsplit(origin).netloc != self.headers.get("Host"):
            return self.send_error(403)
        size = int(self.headers.get("Content-Length", 0))
        f = {k: v[0].strip() for k, v in parse_qs(self.rfile.read(size).decode()).items()}
        path = urlsplit(self.path).path
        back = {"/return": "/issue", "/pay": "/fines", "/reserve": "/reservations",
                "/cancel": "/reservations", "/toggle": "/members",
                "/add_member": "/members", "/add_book": "/books"}.get(path, "/issue")
        conn = dbm.connect()
        try:
            with conn:  # commit on success, rollback on error
                page, message = act(conn, path, f)
            target = f"{page}?ok={quote(message)}"
        except KeyError:
            target = f"{back}?error={quote('Please fill all fields')}"
        except (sqlite3.Error, ValueError) as e:
            target = f"{back}?error={quote(str(e))}"
        finally:
            conn.close()
        self.send_response(303)
        self.send_header("Location", target)
        self.end_headers()


if __name__ == "__main__":
    dbm.setup()
    print(f"Website running on port {PORT}   (laptop: http://localhost:{PORT}, press Ctrl+C to stop)", flush=True)
    ThreadingHTTPServer((HOST, PORT), App).serve_forever()
