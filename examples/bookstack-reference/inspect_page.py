import argparse
import json
from pathlib import Path


parser = argparse.ArgumentParser(description="Read one page from the restored snapshot and Go fixture.")
parser.add_argument("slug", help="Page slug, for example common-runbook or restricted-runbook")
slug = parser.parse_args().slug
results = Path(__file__).resolve().parent / ".results"

for name, fields in (
    ("snapshot.json", ("id", "chapter_id", "revision_count")),
    ("pages.json", ("id", "slug", "revision", "read_roles")),
):
    pages = json.loads((results / name).read_text(encoding="utf-8"))["pages"]
    page = next((item for item in pages if item["slug"] == slug), None)
    if page is None:
        raise SystemExit(f"{name}: no page with slug {slug}")
    for field in fields:
        print(name, field, page[field])
