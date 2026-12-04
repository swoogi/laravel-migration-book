import argparse
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


parser = argparse.ArgumentParser(description="Check the Go page against an intentionally different revision.")
parser.add_argument("--url", help="Go service URL to pass to verify_access.py")
args = parser.parse_args()

here = Path(__file__).resolve().parent
data = json.loads((here / "pages.json").read_text(encoding="utf-8"))
common = next(page for page in data["pages"] if page["slug"] == "common-runbook")
common["revision"] += 1

with TemporaryDirectory() as folder:
    expected = Path(folder, "pages.json")
    expected.write_text(json.dumps(data), encoding="utf-8")
    command = [sys.executable, here / "verify_access.py", "--fixture", expected]
    if args.url:
        command.extend(["--url", args.url])
    result = subprocess.run(command)

print("Verifier exit code:", result.returncode)
sys.exit(result.returncode)
