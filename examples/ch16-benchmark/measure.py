import argparse
import http.client
import json
import math
import sys
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from dataclasses import dataclass, replace
from pathlib import Path
from threading import Barrier
from time import perf_counter
from urllib.parse import urlsplit


EXAMPLES = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class RequestSpec:
    label: str
    url: str
    headers: dict
    status: int
    check_body: Callable[[bytes, http.client.HTTPMessage], bool]


def require(condition, error):
    if not condition:
        raise SystemExit(error)


def koel_specs(source, target, scratch):
    sys.path.insert(0, str(EXAMPLES / "koel-reference"))
    import check

    fixture = (scratch / ".media/tone.wav").read_bytes()
    with redirect_stdout(sys.stderr):
        _, _, play = check.prepare_playlist(source, len(fixture))
    headers = {"Range": "bytes=1000-1999"}
    expected = fixture[1000:2000]

    def verify(body, response_headers):
        return body == expected and response_headers.get("Content-Range") == f"bytes 1000-1999/{len(fixture)}"

    return [RequestSpec("php", play, headers, 206, verify),
            RequestSpec("rust", target + "/play", headers, 206, verify)]


def session_header(base, verifier):
    opener, cookies = verifier.client()
    status, _, body = verifier.request(opener, base, "/login")
    csrf = verifier.extract(body).csrf
    require(status == 200 and csrf, "Login form did not contain a CSRF token")
    status, _, _ = verifier.request(opener, base, "/login", {
        "_token": csrf, "email": "editor@example.test", "password": "EditorLab-2026!",
    })
    require(status in {302, 303}, f"Expected login redirect, got HTTP {status}")
    return {"Cookie": "; ".join(f"{cookie.name}={cookie.value}" for cookie in cookies)}


def bookstack_specs(source, target, scratch):
    sys.path.insert(0, str(EXAMPLES / "bookstack-go"))
    import verify_access as verifier

    manifest = json.loads((scratch / ".results/pages.json").read_text(encoding="utf-8"))
    page = next(p for p in manifest["pages"] if p["title"] == "Common Runbook")
    path = f"/books/{manifest['book_slug']}/page/{page['slug']}"

    def check_php(body, headers):
        return headers.get_content_type() == "text/html" and b"Common Runbook" in body and b"service health" in body

    def check_go(body, headers):
        return (headers.get_content_type() == "text/html" and b"service health" in body
                and f'data-page-id="{page["id"]}"'.encode() in body)

    return [RequestSpec("php", source + path, session_header(source, verifier), 200, check_php),
            RequestSpec("go", target + path, session_header(target, verifier), 200, check_go)]


def execute(connection, path, spec):
    start = perf_counter()
    try:
        connection.request("GET", path, headers=spec.headers)
        response = connection.getresponse()
        body = response.read()
        elapsed = (perf_counter() - start) * 1000
        if response.status != spec.status:
            return None, f"http_{response.status}", 0
        if not spec.check_body(body, response.headers):
            return None, "unexpected_body_or_header", 0
        return elapsed, "ok", len(body)
    except (OSError, http.client.HTTPException) as exc:
        connection.close()
        return None, type(exc).__name__, 0


def batch(spec, concurrency, count):
    url = urlsplit(spec.url)
    path = url.path + (f"?{url.query}" if url.query else "")
    barrier = Barrier(concurrency + 1)

    def worker(index):
        connection = http.client.HTTPConnection(url.hostname, url.port, timeout=10)
        try:
            barrier.wait()
            return [execute(connection, path, spec) for _ in range(index, count, concurrency)]
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        tasks = [pool.submit(worker, index) for index in range(concurrency)]
        start = perf_counter()
        barrier.wait()
        records = [record for task in tasks for record in task.result()]
        wall = perf_counter() - start

    durations = sorted(duration for duration, _, _ in records if duration is not None)
    statuses = Counter(status for _, status, _ in records)
    sizes = [size for _, status, size in records if status == "ok"]

    def percentile(fraction):
        return round(durations[math.ceil(fraction * len(durations)) - 1], 3) if durations else None

    return {
        "requests": count, "concurrency": concurrency,
        "successes": len(durations), "errors": {k: v for k, v in statuses.items() if k != "ok"},
        "wall_s": round(wall, 4), "goodput_per_s": round(len(durations) / wall, 2),
        "p50_ms": percentile(0.50), "p95_ms": percentile(0.95), "p99_ms": percentile(0.99),
        "body_bytes_min": min(sizes, default=None), "body_bytes_max": max(sizes, default=None),
    }


def main():
    parser = argparse.ArgumentParser(description="Measure the chapter 16 local read paths.")
    parser.add_argument("workload", choices=("koel", "bookstack"))
    parser.add_argument("source_url")
    parser.add_argument("target_url")
    parser.add_argument("scratch", type=Path)
    parser.add_argument("--requests", type=int, default=800)
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--warmup", type=int, default=40)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--connection-close", action="store_true", help="Ask the server to close after each response")
    args = parser.parse_args()
    require(args.rounds > 0 and 1 <= args.concurrency <= min(args.requests, args.warmup),
            "Provide positive rounds and at least one request and warmup per worker")
    for base in (args.source_url, args.target_url):
        parsed = urlsplit(base)
        require(parsed.scheme == "http" and parsed.hostname == "127.0.0.1" and not parsed.path,
                "Use the isolated fixture on a local 127.0.0.1 port")

    specs = (koel_specs if args.workload == "koel" else bookstack_specs)(args.source_url, args.target_url, args.scratch)
    if args.connection_close:
        specs = [replace(spec, headers={**spec.headers, "Connection": "close"}) for spec in specs]
    failed = False
    for number in range(1, args.rounds + 1):
        order = specs if number % 2 else reversed(specs)
        for spec in order:
            warm = batch(spec, args.concurrency, args.warmup)
            require(not warm["errors"], f"{spec.label} warmup failed: {warm['errors']}")
            result = batch(spec, args.concurrency, args.requests)
            print(json.dumps({"workload": args.workload, "round": number, "target": spec.label,
                              "connection": "close" if args.connection_close else "reuse",
                              "warmup": args.warmup, **result}), flush=True)
            failed = failed or bool(result["errors"])
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
