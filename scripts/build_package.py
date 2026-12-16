"""Build clean install and source archives, excluding local test environments."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parents[1]
dist = root / "dist"
dist.mkdir(exist_ok=True)
version = "0.1.0"

with ZipFile(dist / f"mobidata-{version}-install.zip", "w", ZIP_DEFLATED) as archive:
    for path in sorted((root / "custom_components" / "mobidata").rglob("*")):
        if path.is_file() and path.suffix in {".py", ".json", ".png"} and "__pycache__" not in path.parts:
            archive.write(path, path.relative_to(root).as_posix())
    for name in ("README.md", "LICENSE", "VALIDATION.md"):
        archive.write(root / name, name)

allowed_roots = {"custom_components", "tests", "scripts", ".github"}
with ZipFile(dist / f"mobidata-{version}-source.zip", "w", ZIP_DEFLATED) as archive:
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if any(part in {"__pycache__", ".venv", "dist", ".pytest_cache", ".ruff_cache"} for part in relative.parts):
            continue
        if len(relative.parts) == 1 or relative.parts[0] in allowed_roots:
            archive.write(path, relative.as_posix())

for path in sorted(dist.glob("*.zip")):
    print(f"{path.name}: {path.stat().st_size} bytes")
