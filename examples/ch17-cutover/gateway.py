import argparse
import json
import re
import sqlite3
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


UPSTREAMS = {"php": "http://source-php:8080", "go": "http://target-go:8080"}
DB_PATH = "/state/cutover.sqlite3"


class GuardError(Exception):
    pass


@contextmanager
def database(*, write=False):
    connection = sqlite3.connect(DB_PATH, timeout=5)
    try:
        connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        with connection:
            yield connection
    finally:
        connection.close()


def initialize():
    with database(write=True) as db:
        db.execute("CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY, active TEXT, writable INTEGER)")
        db.execute("INSERT OR IGNORE INTO state VALUES (1, 'php', 1)")
        db.execute("""CREATE TABLE IF NOT EXISTS notes (
            backend TEXT, note_id TEXT, text TEXT, PRIMARY KEY (backend, note_id)
        )""")


def state(db):
    return db.execute("SELECT active, writable FROM state WHERE id = 1").fetchone()


def notes(db, backend):
    return dict(db.execute("SELECT note_id, text FROM notes WHERE backend = ? ORDER BY note_id", (backend,)))


def upstream_healthy(backend):
    try:
        with urlopen(UPSTREAMS[backend] + "/up", timeout=2) as response:
            return response.status == 200
    except (OSError, URLError):
        return False


def report():
    with database() as db:
        active, writable = state(db)
        ledger = {name: notes(db, name) for name in UPSTREAMS}
    return {
        "active": active,
        "writes": "open" if writable else "frozen",
        "healthy": {name: upstream_healthy(name) for name in UPSTREAMS},
        "note_ids": {name: list(values) for name, values in ledger.items()},
        "ledgers_match": ledger["php"] == ledger["go"],
    }


def route_operation(command, target):
    if command in ("switch", "resume") and not upstream_healthy(target):
        raise GuardError(f"{target} failed its /up check")

    with database(write=True) as db:
        active, writable = state(db)
        if command == "resume":
            if active != target:
                raise GuardError(f"{target} is not active; current route is {active}")
            db.execute("UPDATE state SET writable = 1 WHERE id = 1")
            return
        if writable:
            raise GuardError("freeze writes first")
        current = notes(db, active)
        candidate = notes(db, target)

        if command == "switch":
            if current != candidate:
                raise GuardError(f"{active} and {target} ledgers differ; reconcile before switching")
            db.execute("UPDATE state SET active = ? WHERE id = 1", (target,))
        else:
            if any(current.get(note_id) != value for note_id, value in candidate.items()):
                raise GuardError(f"{target} contains a conflicting or extra note; inspect before merging")
            additions = ((target, note_id, text) for note_id, text in current.items() if note_id not in candidate)
            db.executemany("INSERT INTO notes VALUES (?, ?, ?)", additions)


def add_note(note_id, text):
    if not isinstance(note_id, str) or not re.fullmatch(r"[a-z0-9-]{1,40}", note_id):
        return 400, {"error": "invalid_note_id"}, None
    if not isinstance(text, str) or not 1 <= len(text) <= 160:
        return 400, {"error": "invalid_text"}, None

    with database(write=True) as db:
        active, writable = state(db)
        if not writable:
            return 503, {"error": "writes_frozen"}, active
        prior = db.execute("SELECT text FROM notes WHERE backend = ? AND note_id = ?", (active, note_id)).fetchone()
        if prior is not None:
            if prior[0] != text:
                return 409, {"error": "note_id_in_use"}, active
            return 200, {"id": note_id, "text": text}, active
        db.execute("INSERT INTO notes VALUES (?, ?, ?)", (active, note_id, text))
        return 201, {"id": note_id, "text": text}, active


class Gateway(BaseHTTPRequestHandler):
    def respond(self, status, body, media_type="application/json", backend=None):
        payload = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", media_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        if backend:
            self.send_header("X-Lab-Backend", backend)
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == "/healthz":
            self.respond(200, {"status": "ready"})
            return
        if self.path == "/lab/notes":
            with database() as db:
                active, _ = state(db)
                entries = notes(db, active)
            self.respond(200, {"notes": entries}, backend=active)
            return
        if re.fullmatch(r"/api/orders/[0-9]+", self.path):
            self.order_request()
            return
        self.respond(404, {"error": "route_not_found"})

    def order_request(self):
        with database() as db:
            backend, _ = state(db)
        try:
            response = urlopen(UPSTREAMS[backend] + self.path, timeout=2)
        except HTTPError as error:
            response = error
        except (OSError, URLError):
            self.respond(502, {"error": "upstream_unavailable"}, backend=backend)
            return

        with response:
            self.respond(response.status, response.read(), response.headers.get("Content-Type", "application/json"), backend)

    def do_POST(self):
        if self.path != "/lab/notes":
            self.respond(404, {"error": "route_not_found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 2048:
                raise ValueError
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError
        except (UnicodeError, ValueError):
            self.respond(400, {"error": "invalid_body"})
            return
        status, body, backend = add_note(payload.get("id"), payload.get("text"))
        self.respond(status, body, backend=backend)


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("serve", "status", "freeze"):
        commands.add_parser(name)
    for name in ("switch", "reconcile", "resume"):
        commands.add_parser(name).add_argument("target", choices=UPSTREAMS)
    args = parser.parse_args()

    if args.command == "serve":
        initialize()
        with ThreadingHTTPServer(("0.0.0.0", 8080), Gateway) as server:
            server.serve_forever()
        return
    if args.command == "freeze":
        with database(write=True) as db:
            db.execute("UPDATE state SET writable = 0 WHERE id = 1")
    if args.command in ("switch", "reconcile", "resume"):
        try:
            route_operation(args.command, args.target)
        except GuardError as error:
            parser.exit(2, f"Blocked: {error}\n")
    print(json.dumps(report(), indent=2))


if __name__ == "__main__":
    main()
