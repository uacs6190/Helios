"""Packs the rules and playbooks into one file, so that Claude can load the whole project from the store in one step."""
import hashlib
import json
from pathlib import Path

home = Path(__file__).parents[1]
files = sorted([*home.glob("helios/*.py"), *home.glob("playbooks/*.md"), home / "page/index.html"])
out = home / "build" / "project.json"
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps({f.relative_to(home).as_posix(): f.read_text(encoding="utf-8") for f in files}, ensure_ascii=False, indent=0), encoding="utf-8")
print(f"{len(files)} files packed. Publish to the store: {out.relative_to(home)} as project.json, page/index.html as index.html")
print("SHA-256 of project.json:", hashlib.sha256(out.read_bytes()).hexdigest())
