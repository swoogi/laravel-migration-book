import argparse
import json
import shlex
import subprocess
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


HERE = Path(__file__).resolve().parent
ORDER = {"id": 42, "status": "paid"}
NOTE = {"id": "note-001", "text": "Delivery time confirmed"}


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def run(compose, *args, expected=0):
    result = subprocess.run([*compose, *args], cwd=HERE, text=True, capture_output=True)
    require(result.returncode == expected,
            f"{shlex.join(args)}: expected exit {expected}, got {result.returncode}\n{result.stderr}")
    return result.stdout if expected == 0 else result.stderr


def control(compose, *args, expected=0):
    output = run(compose, "exec", "-T", "gateway", "python", "/app/gateway.py", *args, expected=expected)
    return json.loads(output) if expected == 0 else output.strip()


def request(base, path, data=None):
    body = json.dumps(data).encode() if data is not None else None
    query = Request(base + path, data=body, headers={"Content-Type": "application/json"})
    try:
        response = urlopen(query, timeout=5)
    except HTTPError as error:
        response = error
    with response:
        return response.status, response.headers.get("X-Lab-Backend"), json.load(response)


def wait_for_gateway(base):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        try:
            if request(base, "/healthz")[0] == 200:
                return
        except (OSError, URLError):
            pass
        time.sleep(0.5)
    raise SystemExit("Gateway did not become ready")


def verify(compose, base):
    initial = control(compose, "status")
    require(initial["active"] == "php" and initial["writes"] == "open"
            and initial["note_ids"] == {"php": [], "go": []} and all(initial["healthy"].values()),
            "Use a new practice project with an empty state volume and two healthy upstreams")
    require(request(base, "/api/orders/42") == (200, "php", ORDER), "PHP baseline differs")
    print("PHP baseline returned the expected order; both upstreams are healthy")

    require("freeze writes" in control(compose, "switch", "go", expected=2), "Switch while writable was allowed")
    control(compose, "freeze")
    require(request(base, "/lab/notes", NOTE) == (503, "php", {"error": "writes_frozen"}),
            "Write accepted with the gate closed")
    require(control(compose, "switch", "go")["active"] == "go", "First switch did not select Go")
    require(request(base, "/api/orders/42") == (200, "go", ORDER), "Go order differs")
    require(request(base, "/api/orders/999") == (404, "go", {"error": "order_not_found"}), "Go 404 differs")
    require(control(compose, "switch", "php")["active"] == "php", "Immediate rollback failed")
    require(request(base, "/api/orders/42") == (200, "php", ORDER), "PHP differs after immediate rollback")
    print("Frozen writes returned 503; switch to Go and immediate return to PHP both worked")

    control(compose, "switch", "go")
    control(compose, "resume", "go")
    require(request(base, "/lab/notes", NOTE) == (201, "go", NOTE), "Go note was not accepted")
    require(request(base, "/lab/notes", NOTE) == (200, "go", NOTE), "Retry changed the logical note")
    require(request(base, "/lab/notes", {**NOTE, "text": "Conflicting text"})
            == (409, "go", {"error": "note_id_in_use"}), "Conflicting retry was accepted")

    control(compose, "freeze")
    run(compose, "restart", "gateway")
    wait_for_gateway(base)
    persisted = control(compose, "status")
    contents = {"notes": {NOTE["id"]: NOTE["text"]}}
    require(persisted["active"] == "go" and persisted["writes"] == "frozen"
            and persisted["note_ids"] == {"php": [], "go": [NOTE["id"]]}, "Restart lost the state or divergence")
    require(request(base, "/lab/notes") == (200, "go", contents), "Restart lost the write")
    require("ledgers differ" in control(compose, "switch", "php", expected=2), "Unsafe rollback was accepted")
    require("php is not active" in control(compose, "resume", "php", expected=2), "Writes reopened on Go")
    require(request(base, "/lab/notes", NOTE) == (503, "go", {"error": "writes_frozen"}),
            "Writes did not stay frozen after blocked rollback")
    require(request(base, "/api/orders/42") == (200, "go", ORDER), "Blocked rollback changed the route")
    print("Go accepted the note and idempotent retry; restart preserved it and rollback was refused")

    require(control(compose, "reconcile", "php")["ledgers_match"], "Ledger copies differ after reconciliation")
    restored = control(compose, "switch", "php")
    require(restored["active"] == "php" and restored["writes"] == "frozen" and restored["ledgers_match"],
            "Rollback did not select PHP with equal ledgers and frozen writes")
    require(request(base, "/lab/notes") == (200, "php", contents), "Reconciled note is missing after rollback")
    require(request(base, "/api/orders/42") == (200, "php", ORDER), "PHP order differs after rollback")
    require(control(compose, "resume", "php")["writes"] == "open", "Writes did not reopen on PHP")
    print("Reconciliation retained the note on PHP; route and writes were restored")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", help="Use the Compose project name supplied at startup")
    parser.add_argument("--url", default="http://127.0.0.1:18217")
    args = parser.parse_args()
    compose = ["docker", "compose"]
    if args.project:
        compose.extend(["-p", args.project])
    verify(compose, args.url.rstrip("/"))


if __name__ == "__main__":
    main()
