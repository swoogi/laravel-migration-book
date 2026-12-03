import argparse
import tempfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from generate_fixture import write_tone


def fetch(url, method, byte_range):
    headers = {"Range": byte_range} if byte_range else {}
    request = Request(url, method=method, headers=headers)
    try:
        response = urlopen(request, timeout=5)
    except HTTPError as error:
        response = error

    with response:
        return response.status, response.headers, response.read()


def check(url, method, byte_range, expected_status, expected_headers, expected_body):
    status, headers, body = fetch(url, method, byte_range)
    label = f"{method} {byte_range or 'without Range'}"
    if status != expected_status:
        raise SystemExit(f"FAIL {label}: expected {expected_status}, got {status}")
    for key, expected_value in expected_headers.items():
        actual = headers.get(key)
        if actual != expected_value:
            raise SystemExit(f"FAIL {label}: expected {key}={expected_value!r}, got {actual!r}")
    if body != expected_body:
        raise SystemExit(f"FAIL {label}: response bytes differ")
    print(f"PASS {label} HTTP {status} ({len(body)} body bytes)")


def check_stream(url, fixture):
    size = len(fixture)
    full_headers = {
        "Accept-Ranges": "bytes",
        "Content-Type": "audio/wav",
        "Content-Length": str(size),
        "Content-Range": None,
    }
    check(url, "GET", None, 200, full_headers, fixture)
    check(url, "HEAD", None, 200, full_headers, b"")

    ranges = (
        ("bytes=0-1023", 0, 1024),
        (f"bytes={size - 1024}-", size - 1024, size),
        ("bytes=-512", size - 512, size),
    )
    for byte_range, start, stop in ranges:
        partial_headers = full_headers | {
            "Content-Length": str(stop - start),
            "Content-Range": f"bytes {start}-{stop - 1}/{size}",
        }
        check(url, "GET", byte_range, 206, partial_headers, fixture[start:stop])

    status, headers, _ = fetch(url, "GET", f"bytes={size}-")
    if status != 416 or headers.get("Content-Range") != f"bytes */{size}":
        raise SystemExit("FAIL out-of-bounds range: incorrect status or Content-Range")
    print(f"PASS GET bytes={size}- HTTP {status}")


def main():
    parser = argparse.ArgumentParser(description="Verify the Laravel Rust audio fixture.")
    parser.add_argument("url", nargs="?", default="http://127.0.0.1:18090/play")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        fixture = Path(directory) / "tone.wav"
        write_tone(fixture)
        check_stream(args.url, fixture.read_bytes())


if __name__ == "__main__":
    main()
