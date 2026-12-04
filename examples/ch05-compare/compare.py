import argparse
import json
import os
import sys
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener


CASES = (
    ("/api/orders/42", 200, {"id": 42, "status": "paid"}),
    ("/api/orders/999", 404, {"error": "order_not_found"}),
)


class KeepRedirectResponse(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def capture(opener, url):
    request = Request(url, headers={"Accept": "application/json"})
    try:
        response = opener.open(request, timeout=5)
    except HTTPError as error:
        response = error

    with response:
        return response.code, response.headers.get_content_type(), response.read()


def check_case(opener, label, base_url, path, expected_status, expected_body):
    url = base_url.rstrip("/") + path
    try:
        status, media_type, raw_body = capture(opener, url)
        if status != expected_status:
            raise ValueError(f"expected HTTP {expected_status}, got {status}")
        if media_type != "application/json":
            raise ValueError(f"expected application/json, got {media_type}")
        body = json.loads(raw_body)
        if body != expected_body:
            raise ValueError(f"expected JSON {expected_body!r}, got {body!r}")
        for key, value in expected_body.items():
            if type(body[key]) is not type(value):
                raise ValueError(f"unexpected type for JSON field {key!r}")
    except (HTTPException, OSError, ValueError) as error:
        print(f"FAIL {label} {path} {error}", file=sys.stderr)
        return False

    print(f"PASS {label} {path} HTTP {status}")
    return True


def main():
    parser = argparse.ArgumentParser(description="Compare the order API contract.")
    source_port = os.environ.get("SOURCE_PORT") or "18081"
    target_port = os.environ.get("TARGET_PORT") or "18082"
    parser.add_argument("--source", default=f"http://127.0.0.1:{source_port}")
    parser.add_argument("--target", default=f"http://127.0.0.1:{target_port}")
    args = parser.parse_args()
    opener = build_opener(KeepRedirectResponse())

    results = [
        check_case(opener, label, base_url, *case)
        for label, base_url in (("PHP", args.source), ("Go", args.target))
        for case in CASES
    ]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
