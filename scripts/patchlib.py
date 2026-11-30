"""Small helpers so every rebrand step is idempotent and fails loudly when upstream code changes."""
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRAND = json.loads((ROOT / "brand.json").read_text())
GEN = ROOT / "assets" / "generated"

_errors = []


_seen = set()


def log(msg):
    if msg in _seen:
        return
    _seen.add(msg)
    print(f"  - {msg}")


def replace(path: Path, old: str, new: str, count: int = 1, regex: bool = False):
    """Replace `old` with `new` in file. Already-applied patches are skipped; a missing anchor is an error."""
    path = Path(path)
    if not path.exists():
        _errors.append(f"missing file: {path}")
        return
    text = path.read_text(encoding="utf-8")
    if regex:
        # regex patches target a whole line/field, so re-applying them is harmless
        new_text, n = re.subn(old, new, text, count=0 if count == 0 else count, flags=re.M)
        if n == 0:
            _errors.append(f"pattern not found in {path}: {old!r}")
            return
    else:
        if new and new in text:
            return  # already patched
        if old not in text:
            _errors.append(f"anchor not found in {path}: {old[:80]!r}")
            return
        new_text = text.replace(old, new) if count == 0 else text.replace(old, new, count)
    if new_text == text:
        return
    path.write_text(new_text, encoding="utf-8")
    log(f"patched {path.name}")


def remove(path: Path, snippet: str):
    """Delete a snippet if present (no error when it is already gone)."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    if snippet in text:
        path.write_text(text.replace(snippet, "", 1), encoding="utf-8")
        log(f"patched {path.name}")


def write(path: Path, content: str):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    log(f"wrote {path}")


def copy(src: Path, dst: Path):
    dst = Path(dst)
    if not Path(src).exists():
        _errors.append(f"missing asset {src} (run scripts/make_assets.py)")
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src, dst)


def finish(name: str):
    if _errors:
        print(f"\n{name}: {len(_errors)} problem(s). Upstream code probably changed; update the anchors in the script:")
        for e in _errors:
            print("   !", e)
        sys.exit(1)
    print(f"\n{name}: done.")


def argb(hex6: str) -> str:
    """'#13A8F0' -> '0xFF13A8F0' for Compose Color()."""
    return "0xFF" + hex6.lstrip("#").upper()
