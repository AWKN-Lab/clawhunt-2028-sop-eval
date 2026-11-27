#!/usr/bin/env python3
"""eval-pii-scan：扫描评测集与 SOP 上下文是否含真实个人信息；无命中打印 EVAL-PII-SCAN: PASS。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from sop_eval.pii import run_pii_scan

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    hits = run_pii_scan(ROOT)
    if hits:
        print("EVAL-PII-SCAN: FAIL (%d 项)" % len(hits))
        for hit in hits:
            print("  - %s" % hit)
        return 1
    print("EVAL-PII-SCAN: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
