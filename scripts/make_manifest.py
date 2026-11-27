#!/usr/bin/env python3
"""生成 MANIFEST.sha256：列出交付文件（不含 MANIFEST 自身、evidence 日志、reports 输出、.venv 与缓存）。"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", "evidence", "reports"}
SKIP_FILES = {"MANIFEST.sha256"}


def main() -> int:
    entries = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if rel.name in SKIP_FILES:
            continue
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        entries.append("%s  %s" % (digest, rel.as_posix()))
    (ROOT / "MANIFEST.sha256").write_text("\n".join(entries) + "\n", encoding="utf-8")
    print("MANIFEST.sha256: %d 个文件" % len(entries))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
