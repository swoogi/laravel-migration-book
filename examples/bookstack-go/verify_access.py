import argparse
import copy
import json
import os
from html.parser import HTMLParser
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class FormAndPage(HTMLParser):
    csrf = None
    page_id = None
    revision = None

    def __init__(self):
        super().__init__()
        self.article = False
        self.paragraph = False
        self.text = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "input" and attrs.get("name") == "_token":
            self.csrf = attrs.get("value")
        if tag == "article":
            self.page_id = attrs.get("data-page-id")
            self.revision = attrs.get("data-page-revision")
            self.article = True
        if tag == "p" and self.article:
            self.paragraph = True

    def handle_endtag(self, tag):
        if tag == "p" and self.article:
            self.paragraph = False
        if tag == "article":
            self.article = False

    def handle_data(self, data):
        if self.paragraph:
            self.text.append(data)


def client(*, copy_cookies_from=()):
    cookies = CookieJar()
    for cookie in copy_cookies_from:
        cookies.set_cookie(copy.copy(cookie))
    return build_opener(HTTPCookieProcessor(cookies), NoRedirect()), cookies


def request(opener, base, path, fields=None):
    data = None if fields is None else urlencode(fields).encode()
    try:
        response = opener.open(Request(base + path, data=data), timeout=15)
    except HTTPError as error:
        response = error
    with response:
        return response.status, response.headers, response.read().decode()


def extract(html):
    parsed = FormAndPage()
    parsed.feed(html)
    return parsed


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def verify_account(base, data, role, password):
    opener, cookies = client()
    require(request(opener, base, "/api/pages")[0] == 401, "Anonymous API access did not return 401")
    status, _, body = request(opener, base, "/login")
    csrf = extract(body).csrf
    require(status == 200 and csrf, "Login form did not contain a CSRF token")
    fields = {"email": role + "@example.test", "password": password}
    require(request(opener, base, "/login", fields)[0] == 419, "Login accepted a missing CSRF token")
    status, headers, _ = request(opener, base, "/login", {"_token": csrf, **fields})
    require(status == 303 and headers.get("Location") == "/", f"{role}: login failed")

    pages = data["pages"]
    visible = {p["id"] for p in pages if role in p["read_roles"]}
    restricted = {p["id"] for p in pages if p["slug"] == "restricted-runbook"}
    checks = [
        ("/api/pages", "/", visible),
        ("/api/search?q=Runbook", "/search?q=Runbook", visible),
        ("/api/search?q=Restricted", "/search?q=Restricted", visible & restricted),
    ]
    for api_path, web_path, expected_ids in checks:
        status, _, result = request(opener, base, api_path)
        require(status == 200, f"{role} {api_path}: HTTP {status}")
        found = {p["id"] for p in json.loads(result)["pages"]}
        require(found == expected_ids, f"{role} {api_path}: expected {sorted(expected_ids)}, got {sorted(found)}")
        print(f"Go {role}: {api_path} {sorted(found)}")
        status, _, body = request(opener, base, web_path)
        require(status == 200, f"{role} {web_path}: HTTP {status}")
        for page in pages:
            markup = f'data-page-id="{page["id"]}"'
            require((markup in body) == (page["id"] in expected_ids), f"{role} {web_path}: incorrect HTML result")

    for page in pages:
        path = f"/books/{data['book_slug']}/page/{page['slug']}"
        status, _, body = request(opener, base, path)
        if page["id"] not in visible:
            require(status == 404 and page["title"] not in body, f"{role}: denied page leaked")
            query_status, _, _ = request(opener, base, path + "?role=editor")
            require(query_status == 404, f"{role}: query changed the session's role")
        else:
            tags = extract(body)
            require(status == 200 and tags.page_id == str(page["id"]), f"{role}: direct page ID did not match")
            require(tags.revision == str(page["revision"]), f"{role}: direct page revision did not match")
            require("".join(tags.text) == page["text"], f"{role}: escaped page text did not match")
        if page["id"] in restricted:
            print(f"Go {role}: restricted id={page['id']} direct HTTP {status}")

    copied, _ = client(copy_cookies_from=cookies)
    status, _, body = request(opener, base, "/")
    require(status == 200 and extract(body).csrf, "Expected an authenticated logout form")
    result, _, _ = request(opener, base, "/logout", {"_token": extract(body).csrf})
    require(result == 303, f"{role}: logout failed")
    require(request(copied, base, "/api/pages")[0] == 401, f"{role}: old session survived logout")
    print(f"PASS {role}: {len(visible)} visible document(s), direct page IDs and revisions, logout revoked")


def main():
    parser = argparse.ArgumentParser(description="Verify the isolated BookStack reading projection.")
    port = os.getenv("BOOKSTACK_GO_PORT") or "18102"
    parser.add_argument("--url", default=f"http://127.0.0.1:{port}")
    parser.add_argument("--fixture", type=Path, default=Path(__file__).with_name("pages.json"))
    args = parser.parse_args()
    data = json.loads(args.fixture.read_text(encoding="utf-8"))
    verify_account(args.url.rstrip("/"), data, "editor", "EditorLab-2026!")
    verify_account(args.url.rstrip("/"), data, "reader", "ReaderLab-2026!")


if __name__ == "__main__":
    main()
