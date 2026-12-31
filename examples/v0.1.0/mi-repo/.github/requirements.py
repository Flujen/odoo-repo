"""Writes requirements.txt from the Python external dependencies of the manifests."""

import ast
import sys
from pathlib import Path

HEADER = "# Generated from the manifests. Do not edit: change external_dependencies.\n"


def main() -> str | None:
    root = Path(__file__).resolve().parent.parent
    found: set[str] = set()
    for manifest in root.glob("*/__manifest__.py"):
        data = ast.literal_eval(manifest.read_text(encoding="utf-8"))
        if data.get("installable", True):
            found.update(data.get("external_dependencies", {}).get("python", []))
    path = root / "requirements.txt"
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    new = HEADER + "".join(f"{item}\n" for item in sorted(found))
    if found and new != old:
        path.write_text(new, encoding="utf-8")
    elif not found and old.startswith(HEADER):
        path.unlink()
    else:
        return None
    # pre-commit does not see a new file: fail so that the change is reviewed
    return "requirements.txt changed: add it and commit again."


if __name__ == "__main__":
    sys.exit(main())
