import argparse
import base64
import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


HERE = Path(__file__).resolve().parent
RESULTS = HERE / ".results"
ROLES = {
    "editor": ("editor@example.test", "EditorLab-2026!"),
    "reader": ("reader@example.test", "ReaderLab-2026!"),
}
TITLE = {"common": "Common Runbook", "restricted": "Restricted Runbook"}
BOOK_SLUG = "migration-lab"
ATTACHMENT_NAME = "shift-note.txt"
ATTACHMENT_BODY = b"Synthetic fixture: check the lab status before handover.\n"
COMMON_MARKDOWN = "# Common instructions\n\nCheck **service health** & record the result."


def require(condition, problem):
    if not condition:
        raise SystemExit(problem)


def call(base, role, path, *, method="GET", body=None, content_type="application/json", expected=200):
    token = (RESULTS / f"{role}.token").read_text(encoding="utf-8").strip()
    headers = {"Authorization": f"Token {token}", "Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = content_type
        if isinstance(body, dict):
            body = json.dumps(body).encode()
    try:
        response = urlopen(Request(base + path, headers=headers, data=body, method=method), timeout=20)
    except HTTPError as error:
        response = error
    with response:
        payload = response.read()
        require(response.status == expected, f"{role} {method} {path}: expected {expected}, got {response.status}")
        return json.loads(payload) if payload else None


def write(base, path, body, method="POST"):
    return call(base, "admin", path, method=method, body=body)


def upload_attachment(base, page_id):
    boundary = "----BookStackMigrationLabFixture"
    prefix = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="name"\r\n\r\n{ATTACHMENT_NAME}\r\n'
        f'--{boundary}\r\nContent-Disposition: form-data; name="uploaded_to"\r\n\r\n{page_id}\r\n'
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{ATTACHMENT_NAME}"\r\n'
        "Content-Type: text/plain\r\n\r\n"
    ).encode()
    payload = prefix + ATTACHMENT_BODY + f"\r\n--{boundary}--\r\n".encode()
    return call(base, "admin", "/api/attachments", method="POST", body=payload,
                content_type=f"multipart/form-data; boundary={boundary}")


def seed(base):
    books = call(base, "admin", "/api/books")["data"]
    roles = call(base, "admin", "/api/roles")["data"]
    names = {f"Lab {role}" for role in ROLES}
    require(all(book["slug"] != BOOK_SLUG for book in books) and not names.intersection(role["display_name"] for role in roles),
            "The local BookStack fixture or part of it already exists")
    permissions = ["access-api", "bookshelf-view-all", "book-view-all", "chapter-view-all", "page-view-all", "revision-view-all"]
    role_ids = {}
    for role, (email, password) in ROLES.items():
        new_role = write(base, "/api/roles", {"display_name": f"Lab {role}", "permissions": permissions})
        role_ids[role] = new_role["id"]
        write(base, "/api/users", {"name": f"Lab {role}", "email": email, "password": password, "roles": [new_role["id"]]})

    book = write(base, "/api/books", {"name": "Migration Lab"})
    shelf = write(base, "/api/shelves", {"name": "Lab Shelf", "books": [book["id"]]})
    chapter = write(base, "/api/chapters", {"book_id": book["id"], "name": "Operating Procedures"})
    common = write(base, "/api/pages", {
        "chapter_id": chapter["id"], "name": "Common Runbook Draft", "markdown": "# Common instructions\n\nInitial checks.",
    })
    common = write(base, f"/api/pages/{common['id']}", {
        "name": TITLE["common"], "markdown": COMMON_MARKDOWN,
        "changelog": "Review checklist and rename page",
    }, method="PUT")
    private = write(base, "/api/pages", {
        "chapter_id": chapter["id"], "name": TITLE["restricted"], "html": "<p>Confirm the synthetic access checklist.</p>",
    })
    rule = {"create": False, "update": False, "delete": False}
    write(base, f"/api/content-permissions/page/{private['id']}", {
        "role_permissions": [{"role_id": role_ids["editor"], "view": True, **rule}],
        "fallback_permissions": {"inheriting": False, "view": False, **rule},
    }, method="PUT")
    attachment = upload_attachment(base, private["id"])
    provision = {
        "book_id": book["id"], "shelf_id": shelf["id"], "chapter_id": chapter["id"],
        "common_id": common["id"], "restricted_id": private["id"], "attachment_id": attachment["id"],
    }
    (RESULTS / "source.json").write_text(json.dumps(provision, indent=2) + "\n", encoding="utf-8")
    print("Seeded shelf, book, chapter, two roles, two pages, a revision and an attachment")


def source_contract(base, ids):
    allowed = {"editor": {ids["common_id"], ids["restricted_id"]}, "reader": {ids["common_id"]}}
    observed = {}
    for role, expected in allowed.items():
        listing = call(base, role, "/api/pages")["data"]
        observed[role] = {row["id"] for row in listing}
        require(observed[role] == expected, f"{role}: unexpected visible pages")
        print(f"PHP {role}: list {sorted(observed[role])}")
        for query, expected_ids in (("Runbook", expected), ("Restricted", expected & {ids["restricted_id"]})):
            search = call(base, role, "/api/search?" + urlencode({"query": query}))["data"]
            found = {row["id"] for row in search if row["type"] == "page"}
            require(found == expected_ids, f"{role}: unexpected search results for {query}")
            print(f"PHP {role}: search {query} {sorted(found)}")
        for page_id in (ids["common_id"], ids["restricted_id"]):
            status = 200 if page_id in expected else 404
            call(base, role, f"/api/pages/{page_id}", expected=status)
            if page_id == ids["restricted_id"]:
                print(f"PHP {role}: restricted id={page_id} direct HTTP {status}")
    attachment = call(base, "editor", f"/api/attachments/{ids['attachment_id']}")
    require(base64.b64decode(attachment["content"]) == ATTACHMENT_BODY, "Attachment download bytes differ")
    call(base, "reader", f"/api/attachments/{ids['attachment_id']}", expected=404)
    return observed


def rehearse_revocation(base, restore_only):
    ids = json.loads((RESULTS / "source.json").read_text())
    page_id = ids["restricted_id"]
    document = call(base, "admin", f"/api/pages/{page_id}")
    require(document["slug"] == "restricted-runbook" and document["book_id"] == ids["book_id"],
            "Use the restricted page of the seeded lab book")
    path = f"/api/content-permissions/page/{page_id}"
    policy = call(base, "admin", path)
    rules = policy["role_permissions"]
    deny = dict.fromkeys(("view", "create", "update", "delete"), False)
    require(len(rules) == 1 and rules[0]["role"]["display_name"] == "Lab editor"
            and all(rules[0][action] is False for action in ("create", "update", "delete"))
            and policy["fallback_permissions"] == {"inheriting": False, **deny},
            "Page permissions differ from the seeded lab policy")

    def set_view(allowed):
        rule = {**deny, "role_id": rules[0]["role_id"], "view": allowed}
        write(base, path, {"role_permissions": [rule]}, method="PUT")

    def observe(label, status):
        call(base, "editor", f"/api/pages/{page_id}", expected=status)
        call(base, "editor", f"/api/pages/{ids['common_id']}")
        print(f"{label}: PHP editor restricted HTTP {status}, common HTTP 200")

    if restore_only:
        set_view(True)
        observe("restored", 200)
        return
    data = json.loads((RESULTS / "pages.json").read_text())
    page = next((p for p in data["pages"] if p["id"] == page_id), None)
    require(page and page["slug"] == document["slug"] and page["read_roles"] == ["editor"],
            "Export the baseline pages.json before this exercise")
    require(rules[0]["view"] is True, "Restore the lab grant before starting")
    observe("before", 200)
    try:
        set_view(False)
        observe("revoked", 404)
        print(f"saved Go input: page {page_id}, read_roles {page['read_roles']}")
    finally:
        set_view(True)
        observe("restored", 200)


def project(base, snapshot_path, output_path):
    ids = json.loads((RESULTS / "source.json").read_text(encoding="utf-8"))
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    allowed = source_contract(base, ids)
    expected_pages = {ids["common_id"], ids["restricted_id"]}
    require({row["id"] for row in snapshot["pages"]} == expected_pages, "Restored page IDs differ")
    require(snapshot["shelf_books"] == [[ids["shelf_id"], ids["book_id"]]], "Restored shelf links differ")
    require(any(row["id"] == ids["attachment_id"] and row["page_id"] == ids["restricted_id"]
                for row in snapshot["attachments"]), "Restored attachment link is missing")
    require(any(row["page_id"] == ids["common_id"] and row["type"] == "version"
                and row["number"] == 2 and row["summary"] == "Review checklist and rename page"
                for row in snapshot["revisions"]), "Restored published revision is missing")
    require(all(row["book_id"] == ids["book_id"] and row["chapter_id"] == ids["chapter_id"]
                for row in snapshot["pages"]), "Restored book or chapter links differ")

    pages = []
    for row in sorted(snapshot["pages"], key=lambda page: page["id"]):
        original = call(base, "editor", f"/api/pages/{row['id']}")
        for key in ("name", "slug", "revision_count", "editor", "markdown"):
            require(original[key] == row[key], f"Live and restored page differ at {key}")
        require(original["raw_html"] == row["html"], "Stored HTML differs from the restored copy")
        if row["id"] == ids["common_id"]:
            require(row["markdown"] == COMMON_MARKDOWN and "<strong>service health</strong>" in original["html"],
                    "Original Markdown or rendered formatting changed")
        pages.append({
            "id": row["id"], "slug": row["slug"], "title": row["name"], "revision": row["revision_count"],
            "text": row["text"], "read_roles": [role for role, visible in allowed.items() if row["id"] in visible],
        })
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps({"book_slug": BOOK_SLUG, "pages": pages}, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {len(pages)} restored pages and observed permissions to {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Seed and project the local BookStack migration fixture.")
    parser.add_argument("action", choices=["seed", "observe", "project", "rehearse-revocation", "restore-lab-grant"])
    parser.add_argument("--snapshot", type=Path, default=RESULTS / "snapshot.json")
    parser.add_argument("--output", type=Path, default=RESULTS / "pages.json")
    args = parser.parse_args()
    port = os.getenv("BOOKSTACK_PHP_PORT") or "18101"
    base = os.getenv("BOOKSTACK_SOURCE_URL", f"http://127.0.0.1:{port}").rstrip("/")
    origin = urlsplit(base)
    require(origin.scheme == "http" and origin.hostname == "127.0.0.1" and not origin.path,
            "Use a local 127.0.0.1 BookStack fixture URL")
    if args.action == "seed":
        seed(base)
    elif args.action == "observe":
        source_contract(base, json.loads((RESULTS / "source.json").read_text(encoding="utf-8")))
    elif args.action == "project":
        project(base, args.snapshot, args.output)
    else:
        rehearse_revocation(base, args.action == "restore-lab-grant")


if __name__ == "__main__":
    main()
